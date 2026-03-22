"""
原典照合サポートツール - メインアプリ
"""

import streamlit as st
from pathlib import Path
import sys

# モジュールパスを追加
sys.path.insert(0, str(Path(__file__).parent))

from modules.ocr import run_ocr
from modules.diff import compare_texts, DiffOptions
from modules.ui_components import (
    render_diff_table,
    render_side_by_side,
    render_diff_filters,
    render_compare_options,
)

# ─────────────────────────────
# ページ設定
# ─────────────────────────────
st.set_page_config(
    page_title="原典照合サポートツール",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.title("📖 原典照合サポートツール")
st.caption("原本と入力済み本文を比較し、差分を抽出します。最終判断は必ず人間が行ってください。")

st.divider()

# ─────────────────────────────
# セッションステートの初期化
# ─────────────────────────────
if "ocr_text" not in st.session_state:
    st.session_state.ocr_text = ""
if "input_text" not in st.session_state:
    st.session_state.input_text = ""
if "diff_results" not in st.session_state:
    st.session_state.diff_results = []
if "ocr_done" not in st.session_state:
    st.session_state.ocr_done = False

# ─────────────────────────────
# 上段：左右2カラム（原本 / 入力テキスト）
# ─────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("① 原本（PDF/画像）")
    uploaded_file = st.file_uploader(
        "PDFまたは画像ファイルをアップロード",
        type=["pdf", "png", "jpg", "jpeg", "tiff", "bmp"],
        help="スキャンPDF・画像に対応しています。OCR処理を行います。",
    )

    if uploaded_file is not None:
        # OCR実行ボタン
        if st.button("🔍 OCR実行", type="primary", use_container_width=True):
            with st.spinner("OCR処理中... しばらくお待ちください"):
                ocr_result = run_ocr(uploaded_file)
                if ocr_result["success"]:
                    st.session_state.ocr_text = ocr_result["text"]
                    st.session_state.ocr_done = True
                    st.success(f"OCR完了（{ocr_result['page_count']}ページ）")
                    if ocr_result.get("warnings"):
                        for w in ocr_result["warnings"]:
                            st.warning(w)
                else:
                    st.error(f"OCRエラー: {ocr_result['error']}")

    # OCR結果テキストエリア（手動編集可能）
    st.session_state.ocr_text = st.text_area(
        "OCR結果テキスト（手動修正可）",
        value=st.session_state.ocr_text,
        height=380,
        help="OCR結果を確認・修正できます。OCRは誤認識があるため、必ず目視確認してください。",
        placeholder="ここにOCR結果が表示されます。\n手動でテキストを貼り付けることもできます。",
    )

    if st.session_state.ocr_text:
        char_count = len(st.session_state.ocr_text)
        st.caption(f"文字数: {char_count}文字")

with col_right:
    st.subheader("② 入力済み本文")
    st.session_state.input_text = st.text_area(
        "Wordなどから本文を貼り付けてください",
        value=st.session_state.input_text,
        height=440,
        help="WordやテキストエディタからCtrl+Aで全選択→コピー→貼り付け",
        placeholder="Wordで入力した本文をここに貼り付けてください。",
    )

    if st.session_state.input_text:
        char_count = len(st.session_state.input_text)
        st.caption(f"文字数: {char_count}文字")

st.divider()

# ─────────────────────────────
# 比較条件とボタン
# ─────────────────────────────
st.subheader("③ 比較条件")

options = render_compare_options()

col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 1])
with col_btn1:
    run_compare = st.button(
        "🔎 照合実行",
        type="primary",
        use_container_width=True,
        disabled=(not st.session_state.ocr_text or not st.session_state.input_text),
    )
with col_btn2:
    if st.button("🗑️ 差分クリア", use_container_width=True):
        st.session_state.diff_results = []
        st.rerun()
with col_btn3:
    if st.button("↺ 全リセット", use_container_width=True):
        st.session_state.ocr_text = ""
        st.session_state.input_text = ""
        st.session_state.diff_results = []
        st.session_state.ocr_done = False
        st.rerun()

if not st.session_state.ocr_text or not st.session_state.input_text:
    st.info("原本OCR結果と入力済み本文の両方を入力してから「照合実行」を押してください。")

# ─────────────────────────────
# 照合実行
# ─────────────────────────────
if run_compare:
    with st.spinner("差分を計算中..."):
        diff_results = compare_texts(
            st.session_state.ocr_text,
            st.session_state.input_text,
            options,
        )
        st.session_state.diff_results = diff_results

    count = len(diff_results)
    if count == 0:
        st.success("✅ 差分は検出されませんでした（設定された条件での比較結果です）。")
    else:
        st.warning(f"⚠️ {count}件の差分が検出されました。内容を確認してください。")

st.divider()

# ─────────────────────────────
# 差分一覧
# ─────────────────────────────
if st.session_state.diff_results:
    st.subheader("④ 差分一覧")
    st.caption("⚠️ OCRの誤認識を含む可能性があります。最終判断は必ず人間が行ってください。")

    # フィルター
    filtered_results = render_diff_filters(st.session_state.diff_results)

    # テーブル表示
    render_diff_table(filtered_results)

    # 差分ハイライト付き並列表示
    with st.expander("📋 テキスト並列表示（差分ハイライト）", expanded=False):
        render_side_by_side(
            st.session_state.ocr_text,
            st.session_state.input_text,
            st.session_state.diff_results,
        )

elif st.session_state.ocr_text and st.session_state.input_text:
    st.info("「照合実行」を押すと差分一覧が表示されます。")
