"""
ocr.py - OCR処理モジュール

原本ファイル（PDF/画像）からテキストを抽出する。
pytesseract（Tesseract）を使用。
OCR結果はあくまで照合用テキストであり、正解ではない。
"""

import io
import sys
from typing import Any

# ─────────────────────────────
# ライブラリのインポート（存在確認付き）
# ─────────────────────────────

def _check_imports() -> dict[str, bool]:
    """必要ライブラリの存在確認"""
    status = {}
    try:
        import pytesseract  # noqa: F401
        status["pytesseract"] = True
    except ImportError:
        status["pytesseract"] = False

    try:
        from PIL import Image  # noqa: F401
        status["PIL"] = True
    except ImportError:
        status["PIL"] = False

    try:
        import pdf2image  # noqa: F401
        status["pdf2image"] = True
    except ImportError:
        status["pdf2image"] = False

    return status


def run_ocr(uploaded_file: Any) -> dict:
    """
    アップロードされたファイルにOCRを実行する。

    Args:
        uploaded_file: Streamlitのファイルオブジェクト

    Returns:
        dict:
            success (bool): 成功したか
            text (str): 抽出テキスト
            page_count (int): 処理ページ数
            warnings (list): 警告メッセージ
            error (str): エラーメッセージ（失敗時）
    """
    lib_status = _check_imports()
    warnings = []

    # ライブラリ不足チェック
    missing = [k for k, v in lib_status.items() if not v]
    if missing:
        return {
            "success": False,
            "text": "",
            "page_count": 0,
            "warnings": [],
            "error": (
                f"必要なライブラリが見つかりません: {', '.join(missing)}\n"
                "インストール方法: pip install pytesseract Pillow pdf2image\n"
                "また、Tesseract本体のインストールも必要です（README参照）"
            ),
        }

    import pytesseract
    from PIL import Image

    file_bytes = uploaded_file.read()
    filename = uploaded_file.name.lower()

    # ─────────────────────────────
    # PDFの場合：pdf2imageで画像化してからOCR
    # ─────────────────────────────
    if filename.endswith(".pdf"):
        try:
            import pdf2image
        except ImportError:
            return {
                "success": False,
                "text": "",
                "page_count": 0,
                "warnings": [],
                "error": "PDFを処理するには pdf2image が必要です。pip install pdf2image\nまた、popplerのインストールも必要です（README参照）",
            }

        try:
            images = pdf2image.convert_from_bytes(
                file_bytes,
                dpi=300,          # 300dpiで変換（OCR精度向上）
                fmt="PNG",
            )
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "page_count": 0,
                "warnings": [],
                "error": f"PDF変換エラー: {e}\npopplerがインストールされているか確認してください。",
            }

    # ─────────────────────────────
    # 画像ファイルの場合
    # ─────────────────────────────
    else:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            images = [img]
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "page_count": 0,
                "warnings": [],
                "error": f"画像読み込みエラー: {e}",
            }

    # ─────────────────────────────
    # 各ページにOCR実行
    # ─────────────────────────────
    all_texts = []
    page_count = len(images)

    for i, img in enumerate(images):
        try:
            # 前処理：グレースケール化（OCR精度向上）
            img_processed = _preprocess_image(img)

            # Tesseract OCR（日本語+英語）
            ocr_text = pytesseract.image_to_string(
                img_processed,
                lang="jpn+eng",
                config="--psm 6",  # psm6: 均一なテキストブロックとして処理
            )
            all_texts.append(ocr_text)

        except pytesseract.TesseractNotFoundError:
            return {
                "success": False,
                "text": "",
                "page_count": 0,
                "warnings": [],
                "error": (
                    "Tesseractが見つかりません。\n"
                    "インストール方法：\n"
                    "  Windows: https://github.com/UB-Mannheim/tesseract/wiki からインストール\n"
                    "  Mac: brew install tesseract tesseract-lang\n"
                    "  Linux: sudo apt install tesseract-ocr tesseract-ocr-jpn"
                ),
            }
        except Exception as e:
            warnings.append(f"ページ {i+1} のOCRでエラーが発生しました: {e}")
            all_texts.append(f"[ページ{i+1} OCRエラー]")

    # ページ間は改行2つで区切る
    combined_text = "\n\n".join(all_texts)

    # OCRノイズの後処理
    combined_text = _postprocess_ocr(combined_text)

    if page_count > 1:
        warnings.append(f"複数ページ（{page_count}ページ）を処理しました。ページ境界の前後は特に確認してください。")

    warnings.append("OCR結果は誤認識を含む場合があります。照合前に必ず目視確認してください。")

    return {
        "success": True,
        "text": combined_text,
        "page_count": page_count,
        "warnings": warnings,
        "error": "",
    }


def _preprocess_image(img):
    """
    OCR前の画像前処理。
    グレースケール化・コントラスト調整でOCR精度を高める。
    """
    from PIL import Image, ImageFilter, ImageOps

    # RGBAはRGBに変換
    if img.mode in ("RGBA", "LA"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1])
        img = background
    elif img.mode != "RGB":
        img = img.convert("RGB")

    # グレースケール化
    img = img.convert("L")

    return img


def _postprocess_ocr(text: str) -> str:
    """
    OCR結果の後処理。
    明らかなノイズ（制御文字など）を除去する。
    過度な整形はしない（元の改行・空白は原則保持）。
    """
    import re

    # NULL文字・制御文字（改行・タブ以外）を除去
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    # 3行以上連続する空行を2行に圧縮（ページ間余白対策）
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
