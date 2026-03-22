"""
diff.py - 差分比較モジュール

OCRテキストと入力済み本文を比較し、差分を分類して返す。
difflib.SequenceMatcherを使用した文字レベル比較。
"""

import difflib
import unicodedata
import re
from dataclasses import dataclass, field
from typing import Optional


# ─────────────────────────────
# 定数定義：文字種別セット
# ─────────────────────────────

# 日本語句読点
PUNCTUATION_JP = set("。、．，")
# 感嘆符・疑問符
PUNCTUATION_EX = set("！？!?")
# すべての句読点
PUNCTUATION_ALL = PUNCTUATION_JP | PUNCTUATION_EX

# 括弧・引用符
BRACKETS = set("「」『』【】〔〕（）〈〉《》〘〙〚〛()[]｢｣")
# 記号類
SYMBOLS = set("…――・〜～―‐──＊※◆◇●○■□▲△▼▽☆★♦♣♠♥♡♢◎")
# すべての記号
SPECIAL_CHARS = BRACKETS | SYMBOLS

# 全角←→半角の対応マップ（よくある変換）
ZENKAKU_MAP = str.maketrans(
    "　０１２３４５６７８９ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ"
    "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ"
    "！＂＃＄％＆＇（）＊＋，－．／：；＜＝＞？＠［＼］＾＿｀｛｜｝～",
    " 0123456789abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~',
)


# ─────────────────────────────
# データクラス
# ─────────────────────────────

@dataclass
class DiffOptions:
    """比較オプション"""
    ignore_newlines: bool = False      # 改行を無視する
    ignore_whitespace: bool = False    # 連続空白を無視する
    ignore_zenkaku: bool = False       # 全角半角差を無視する


@dataclass
class DiffItem:
    """差分1件を表すデータクラス"""
    index: int                          # 通し番号
    diff_type: str                      # 差分種別
    ocr_text: str                       # 原本側テキスト
    input_text: str                     # 入力側テキスト
    context_before: str = ""            # 前文脈
    context_after: str = ""             # 後文脈
    ocr_pos: int = 0                    # 原本側の文字位置
    input_pos: int = 0                  # 入力側の文字位置
    confirmed: bool = False             # 確認済みフラグ（将来用）


# ─────────────────────────────
# メイン比較関数
# ─────────────────────────────

def compare_texts(
    ocr_text: str,
    input_text: str,
    options: DiffOptions,
) -> list[DiffItem]:
    """
    OCRテキストと入力済み本文を比較し、差分リストを返す。

    比較は「正規化済みコピー」で行い、
    表示は「元テキストから切り出した文字列」で行う。

    Args:
        ocr_text: OCRで抽出した原本テキスト
        input_text: 入力済み本文
        options: 比較オプション

    Returns:
        DiffItemのリスト
    """
    if not ocr_text or not input_text:
        return []

    # ─── 正規化（比較用。元テキストは温存）───
    ocr_norm = _normalize(ocr_text, options)
    input_norm = _normalize(input_text, options)

    # ─── SequenceMatcherで差分ブロックを取得 ───
    # autojunk=Falseで短い文字列も正確に比較
    matcher = difflib.SequenceMatcher(
        None, ocr_norm, input_norm, autojunk=False
    )
    opcodes = matcher.get_opcodes()

    # ─── 差分ブロックをDiffItemに変換 ───
    results: list[DiffItem] = []
    idx = 1

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            continue  # 一致部分はスキップ

        # 正規化テキストから差分文字列を取得
        ocr_diff = ocr_norm[i1:i2]
        input_diff = input_norm[j1:j2]

        # 前後文脈（元テキストから取得）
        context_before, context_after = _get_context(
            ocr_norm, i1, i2, window=15
        )

        # 差分種別の分類
        diff_type = _classify_diff(ocr_diff, input_diff, tag)

        item = DiffItem(
            index=idx,
            diff_type=diff_type,
            ocr_text=ocr_diff,
            input_text=input_diff,
            context_before=context_before,
            context_after=context_after,
            ocr_pos=i1,
            input_pos=j1,
        )
        results.append(item)
        idx += 1

    return results


# ─────────────────────────────
# 正規化
# ─────────────────────────────

def _normalize(text: str, options: DiffOptions) -> str:
    """
    比較用テキストの正規化。
    オプションに応じて改行・空白・全角半角を処理する。
    """
    result = text

    if options.ignore_newlines:
        # 改行を除去（空白も一緒に除去）
        result = result.replace("\r\n", "").replace("\r", "").replace("\n", "")
    else:
        # 改行は統一（\r\nと\rを\nに）
        result = result.replace("\r\n", "\n").replace("\r", "\n")

    if options.ignore_whitespace:
        # 連続空白（全角スペース含む）を1つに圧縮
        result = re.sub(r"[ \t\u3000]+", " ", result)
        result = result.strip()
    
    if options.ignore_zenkaku:
        # 全角→半角変換（数字・英字・記号）
        result = result.translate(ZENKAKU_MAP)
        # Unicode NFKC正規化（互換文字の統一）
        result = unicodedata.normalize("NFKC", result)

    return result


# ─────────────────────────────
# 差分種別分類
# ─────────────────────────────

def _classify_diff(ocr_diff: str, input_diff: str, tag: str) -> str:
    """
    差分の種別を分類する。

    insert/delete でも内容が句読点・記号の場合は細分化する。
    （例：「、」が抜けている → 「句読点削除」として検出）

    種別:
        句読点差    - 句読点の違い（replace）
        句読点削除  - 原本の句読点が入力に存在しない
        句読点挿入  - 入力に句読点が追加されている
        括弧・記号差 - 括弧・記号の違い（replace）
        記号削除    - 原本の記号が入力に存在しない
        記号挿入    - 入力に記号が追加されている
        空白差      - スペース・タブの違い
        改行差      - 改行の違い
        全角半角差  - 全角半角の違い（数字・英字）
        挿入        - 原本にないテキストが入力に存在
        削除        - 原本にあるテキストが入力に存在しない
        表記差      - 漢字↔かな等、その他の文字違い
    """
    all_chars = set(ocr_diff + input_diff)

    # 全角半角差（replace時: 正規化すると同じになる）
    if tag == "replace" and _is_zenkaku_hankaku_diff(ocr_diff, input_diff):
        return "全角半角差"

    # 全文字が句読点か（insert/deleteも細分化）
    if all_chars and all_chars <= PUNCTUATION_ALL:
        if tag == "insert":
            return "句読点挿入"
        if tag == "delete":
            return "句読点削除"
        return "句読点差"

    # 句読点主体の差分（句読点＋空白程度）
    if any(c in PUNCTUATION_ALL for c in all_chars):
        non_punct = all_chars - PUNCTUATION_ALL
        if not non_punct or all(c in " \t\u3000\n" for c in non_punct):
            if tag == "insert":
                return "句読点挿入"
            if tag == "delete":
                return "句読点削除"
            return "句読点差"

    # 全文字が括弧・記号か（insert/deleteも細分化）
    if all_chars and all_chars <= SPECIAL_CHARS:
        if tag == "insert":
            return "記号挿入"
        if tag == "delete":
            return "記号削除"
        return "括弧・記号差"

    # 括弧・記号主体の差分
    if any(c in SPECIAL_CHARS for c in all_chars):
        non_special = all_chars - SPECIAL_CHARS
        if not non_special or all(c in " \t\u3000\n" for c in non_special):
            if tag == "insert":
                return "記号挿入"
            if tag == "delete":
                return "記号削除"
            return "括弧・記号差"

    # 空白差（スペース・タブのみ）
    if all_chars and all(c in " \t\u3000" for c in all_chars):
        return "空白差"

    # 改行差（改行のみ）
    if all_chars and all(c in "\n\r" for c in all_chars):
        return "改行差"

    # 挿入・削除（上記に当てはまらないもの）
    if tag == "insert":
        return "挿入"
    if tag == "delete":
        return "削除"

    # その他の表記差（漢字↔かな等）
    return "表記差"


def _is_zenkaku_hankaku_diff(a: str, b: str) -> bool:
    """
    全角半角の違いだけかどうかを判定する。
    """
    if not a or not b:
        return False
    # 両方を半角変換して同じなら全角半角差
    a_norm = unicodedata.normalize("NFKC", a.translate(ZENKAKU_MAP))
    b_norm = unicodedata.normalize("NFKC", b.translate(ZENKAKU_MAP))
    return a_norm == b_norm and a != b


# ─────────────────────────────
# 前後文脈の取得
# ─────────────────────────────

def _get_context(
    text: str, start: int, end: int, window: int = 15
) -> tuple[str, str]:
    """
    差分位置の前後 window 文字を取得する。
    改行は空白に変換して表示用に整形。
    """
    before_start = max(0, start - window)
    after_end = min(len(text), end + window)

    before = text[before_start:start]
    after = text[end:after_end]

    # 改行を可視化
    before = before.replace("\n", "↵")
    after = after.replace("\n", "↵")

    # 省略記号の付与
    prefix = "…" if before_start > 0 else ""
    suffix = "…" if after_end < len(text) else ""

    return prefix + before, after + suffix


# ─────────────────────────────
# 差分種別の表示名・色
# ─────────────────────────────

DIFF_TYPE_CONFIG = {
    "句読点差":     {"color": "#ff6b6b", "bg": "#fff0f0", "badge": "🔴"},
    "句読点削除":   {"color": "#e17055", "bg": "#fff2ee", "badge": "🔴"},
    "句読点挿入":   {"color": "#d63031", "bg": "#fff0f0", "badge": "🔴"},
    "括弧・記号差": {"color": "#ff9f43", "bg": "#fff8f0", "badge": "🟠"},
    "記号削除":     {"color": "#e67e22", "bg": "#fff6ee", "badge": "🟠"},
    "記号挿入":     {"color": "#f39c12", "bg": "#fffaee", "badge": "🟠"},
    "表記差":       {"color": "#c0a020", "bg": "#fffbf0", "badge": "🟡"},
    "全角半角差":   {"color": "#0984e3", "bg": "#f0fbff", "badge": "🔵"},
    "空白差":       {"color": "#b2bec3", "bg": "#f8f9fa", "badge": "⚪"},
    "改行差":       {"color": "#a29bfe", "bg": "#f5f0ff", "badge": "🟣"},
    "挿入":         {"color": "#00b894", "bg": "#f0fff8", "badge": "🟢"},
    "削除":         {"color": "#fd79a8", "bg": "#fff0f5", "badge": "🔺"},
}

# フィルター用グループ定義（細分化された種別をまとめる）
DIFF_TYPE_GROUPS = {
    "句読点差": ["句読点差", "句読点削除", "句読点挿入"],
    "括弧・記号差": ["括弧・記号差", "記号削除", "記号挿入"],
}

def get_diff_type_config(diff_type: str) -> dict:
    return DIFF_TYPE_CONFIG.get(diff_type, {"color": "#636e72", "bg": "#f0f0f0", "badge": "⬜"})
