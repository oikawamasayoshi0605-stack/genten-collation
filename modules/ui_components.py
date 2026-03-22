"""
ui_components.py - UIコンポーネントモジュール

Streamlit用のUI部品をまとめたモジュール。
差分テーブル・フィルター・並列表示などを提供する。
"""

import streamlit as st
import html as html_module
from modules.diff import DiffItem, DiffOptions, get_diff_type_config

# ─────────────────────────────
# 比較オプションのUI
# ─────────────────────────────

def render_compare_options() -> DiffOptions:
    """
    比較条件のチェックボックスを表示し、DiffOptionsを返す。
    """
    col1, col2, col3 = st.columns(3)
    with col1:
        ignore_newlines = st.checkbox(
            "改行を無視する",
            value=False,
            help="ON にすると、改行位置の違いを差分として検出しません。",
        )
    with col2:
        ignore_whitespace = st.checkbox(
            "連続空白を無視する",
            value=False,
            help="ON にすると、スペースの数・全角半角の違いを無視します。",
        )
    with col3:
        ignore_zenkaku = st.checkbox(
            "全角半角差を無視する",
            value=False,
            help="ON にすると、数字・英字の全角半角の違いを無視します。",
        )

    return DiffOptions(
        ignore_newlines=ignore_newlines,
        ignore_whitespace=ignore_whitespace,
        ignore_zenkaku=ignore_zenkaku,
    )


# ─────────────────────────────
# 差分フィルター
# ─────────────────────────────

FILTER_OPTIONS = [
    "すべて",
    "句読点差",      # 句読点差・句読点削除・句読点挿入をまとめる
    "括弧・記号差",  # 括弧・記号差・記号削除・記号挿入をまとめる
    "表記差",
    "全角半角差",
    "空白差",
    "改行差",
    "挿入",
    "削除",
]

# フィルター選択時に対応する実際の種別リスト
FILTER_TO_TYPES = {
    "すべて":      None,  # Noneはすべて表示
    "句読点差":    ["句読点差", "句読点削除", "句読点挿入"],
    "括弧・記号差":["括弧・記号差", "記号削除", "記号挿入"],
    "表記差":      ["表記差"],
    "全角半角差":  ["全角半角差"],
    "空白差":      ["空白差"],
    "改行差":      ["改行差"],
    "挿入":        ["挿入"],
    "削除":        ["削除"],
}

def render_diff_filters(diff_results: list[DiffItem]) -> list[DiffItem]:
    """
    差分フィルターUIを表示し、フィルター後の差分リストを返す。
    """
    # 種別ごとの件数を集計（グループ単位）
    group_counts: dict[str, int] = {}
    for item in diff_results:
        for group, types in FILTER_TO_TYPES.items():
            if types and item.diff_type in types:
                group_counts[group] = group_counts.get(group, 0) + 1
                break
        else:
            # どのグループにも属さない場合は種別名そのまま
            group_counts[item.diff_type] = group_counts.get(item.diff_type, 0) + 1

    # フィルターUI
    col_filter, col_count = st.columns([3, 1])
    with col_filter:
        options_with_count = []
        for opt in FILTER_OPTIONS:
            if opt == "すべて":
                options_with_count.append(f"すべて（{len(diff_results)}件）")
            elif opt in group_counts:
                options_with_count.append(f"{opt}（{group_counts[opt]}件）")
            else:
                options_with_count.append(opt)

        selected_label = st.radio(
            "差分種別で絞り込み",
            options=options_with_count,
            horizontal=True,
            label_visibility="collapsed",
        )

    # 選択種別の抽出（「（N件）」を除去）
    selected = selected_label.split("（")[0]
    target_types = FILTER_TO_TYPES.get(selected)

    if target_types is None:
        filtered = diff_results
    else:
        filtered = [item for item in diff_results if item.diff_type in target_types]

    with col_count:
        st.metric("表示件数", len(filtered))

    return filtered


# ─────────────────────────────
# 差分テーブル
# ─────────────────────────────

def render_diff_table(diff_results: list[DiffItem]) -> None:
    """
    差分一覧をHTMLテーブルで表示する。

    各行に以下を表示：
    - 通し番号
    - 差分種別（バッジ付き）
    - 原本側テキスト
    - 入力側テキスト
    - 前後文脈
    """
    if not diff_results:
        st.info("この条件での差分はありません。")
        return

    # CSSスタイル
    table_css = """
    <style>
    .diff-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
        font-family: 'Noto Sans JP', 'Hiragino Sans', 'Yu Gothic', sans-serif;
    }
    .diff-table th {
        background: #2d3436;
        color: white;
        padding: 8px 10px;
        text-align: left;
        position: sticky;
        top: 0;
        z-index: 10;
    }
    .diff-table td {
        padding: 7px 10px;
        border-bottom: 1px solid #dfe6e9;
        vertical-align: middle;
    }
    .diff-table tr:hover td {
        background: #f8f9fa !important;
    }
    .diff-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: bold;
        white-space: nowrap;
    }
    .diff-text {
        font-family: 'Courier New', monospace;
        padding: 2px 6px;
        border-radius: 4px;
        font-size: 13px;
        font-weight: bold;
    }
    .ocr-text {
        background: #ffe0e0;
        color: #c0392b;
        border: 1px solid #e74c3c;
    }
    .input-text {
        background: #e0ffe0;
        color: #27ae60;
        border: 1px solid #2ecc71;
    }
    .context-text {
        color: #636e72;
        font-size: 12px;
    }
    .empty-mark {
        color: #b2bec3;
        font-style: italic;
        font-size: 11px;
    }
    .pos-num {
        color: #74b9ff;
        font-size: 11px;
    }
    </style>
    """

    # テーブルHTML生成
    rows_html = []
    for item in diff_results:
        config = get_diff_type_config(item.diff_type)
        badge_style = (
            f"background:{config['bg']};"
            f"color:{config['color']};"
            f"border: 1px solid {config['color']};"
        )

        # 原本テキスト表示
        ocr_display = _format_diff_text(item.ocr_text)
        # 入力テキスト表示
        input_display = _format_diff_text(item.input_text)

        # 差分テキストのHTML
        ocr_html = (
            f'<span class="diff-text ocr-text">{ocr_display}</span>'
            if item.ocr_text
            else '<span class="empty-mark">（なし）</span>'
        )
        input_html = (
            f'<span class="diff-text input-text">{input_display}</span>'
            if item.input_text
            else '<span class="empty-mark">（なし）</span>'
        )

        # 前後文脈
        ctx_before = html_module.escape(item.context_before)
        ctx_after = html_module.escape(item.context_after)
        context_html = (
            f'<span class="context-text">{ctx_before}</span>'
            f"<b>▼</b>"
            f'<span class="context-text">{ctx_after}</span>'
        )

        # 行のbg色
        row_bg = config["bg"]

        row = f"""
        <tr style="background:{row_bg}">
            <td style="text-align:center; width:50px;">
                <b>{item.index}</b><br>
                <span class="pos-num">:{item.ocr_pos}</span>
            </td>
            <td style="width:120px;">
                <span class="diff-badge" style="{badge_style}">
                    {config['badge']} {item.diff_type}
                </span>
            </td>
            <td style="width:160px;">{ocr_html}</td>
            <td style="width:160px;">{input_html}</td>
            <td>{context_html}</td>
        </tr>
        """
        rows_html.append(row)

    table_html = f"""
    {table_css}
    <div style="overflow-x:auto; max-height:500px; overflow-y:auto;">
    <table class="diff-table">
        <thead>
            <tr>
                <th>#</th>
                <th>種別</th>
                <th>原本側（OCR）</th>
                <th>入力済み本文</th>
                <th>前後文脈</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
    </div>
    """

    st.html(table_html)

    # CSVダウンロード
    _render_csv_download(diff_results)


def _format_diff_text(text: str) -> str:
    """
    差分テキストを表示用に整形する。
    改行・スペースを可視化。
    """
    text = html_module.escape(text)
    text = text.replace("\n", "↵<br>")
    text = text.replace(" ", "·")
    text = text.replace("\u3000", "□")  # 全角スペース
    return text


def _render_csv_download(diff_results: list[DiffItem]) -> None:
    """差分一覧のCSVダウンロードボタン"""
    import io
    import csv

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["番号", "種別", "原本側", "入力側", "前文脈", "後文脈", "原本位置"])
    for item in diff_results:
        writer.writerow([
            item.index,
            item.diff_type,
            item.ocr_text,
            item.input_text,
            item.context_before,
            item.context_after,
            item.ocr_pos,
        ])

    csv_str = output.getvalue()

    st.download_button(
        label="📥 差分一覧をCSVでダウンロード",
        data=csv_str.encode("utf-8-sig"),  # BOM付き（Excelで文字化けしない）
        file_name="diff_results.csv",
        mime="text/csv",
    )


# ─────────────────────────────
# 並列テキスト表示
# ─────────────────────────────

def render_side_by_side(
    ocr_text: str,
    input_text: str,
    diff_results: list[DiffItem],
) -> None:
    """
    OCRテキストと入力テキストを並列表示する。
    差分箇所をハイライトしたHTML表示。
    """
    col_l, col_r = st.columns(2)

    with col_l:
        st.caption("🔴 原本（OCR結果）")
        # 差分位置をハイライト
        ocr_highlighted = _highlight_text(ocr_text, diff_results, side="ocr")
        st.html(
            f"""
            <div style="
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 12px;
                height: 400px;
                overflow-y: auto;
                font-size: 13px;
                line-height: 1.8;
                font-family: 'Noto Sans JP','Hiragino Sans','Yu Gothic',sans-serif;
                background: #fafafa;
                white-space: pre-wrap;
                word-break: break-all;
            ">{ocr_highlighted}</div>
            """
        )

    with col_r:
        st.caption("🟢 入力済み本文")
        input_highlighted = _highlight_text(input_text, diff_results, side="input")
        st.html(
            f"""
            <div style="
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 12px;
                height: 400px;
                overflow-y: auto;
                font-size: 13px;
                line-height: 1.8;
                font-family: 'Noto Sans JP','Hiragino Sans','Yu Gothic',sans-serif;
                background: #fafafa;
                white-space: pre-wrap;
                word-break: break-all;
            ">{input_highlighted}</div>
            """
        )


def _highlight_text(
    text: str,
    diff_results: list[DiffItem],
    side: str,
) -> str:
    """
    差分位置をHTMLでハイライトする。
    side: "ocr" or "input"
    """
    if not diff_results:
        return html_module.escape(text).replace("\n", "<br>")

    # 差分位置のリスト（開始・終了・色）
    highlights = []
    for item in diff_results:
        config = get_diff_type_config(item.diff_type)
        if side == "ocr":
            start = item.ocr_pos
            length = len(item.ocr_text)
        else:
            start = item.input_pos
            length = len(item.input_text)

        if length > 0:
            highlights.append((start, start + length, config["color"], item.index))

    # ハイライト適用（位置でソート）
    highlights.sort(key=lambda x: x[0])

    result_parts = []
    prev = 0

    for start, end, color, idx in highlights:
        if start > len(text):
            break
        if start > prev:
            result_parts.append(html_module.escape(text[prev:start]).replace("\n", "<br>"))
        snippet = html_module.escape(text[start:end]).replace("\n", "<br>")
        result_parts.append(
            f'<mark style="background:{color}33; border-bottom:2px solid {color};" '
            f'title="差分#{idx}">{snippet}</mark>'
        )
        prev = end

    if prev < len(text):
        result_parts.append(html_module.escape(text[prev:]).replace("\n", "<br>"))

    return "".join(result_parts)
