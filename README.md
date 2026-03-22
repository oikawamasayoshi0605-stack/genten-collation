# 原典照合サポートツール

国語テスト作成業務における「原典照合」作業を支援するツールです。
原本（PDF/画像）のOCR結果と入力済み本文を比較し、差分を一覧表示します。

> ⚠️ **注意**: OCR結果は誤認識を含む場合があります。最終判断は必ず人間が行ってください。

---

## 必要な環境

- Python 3.10 以上
- Tesseract OCRエンジン（別途インストール必要）
- poppler（PDF処理に必要）

---

## セットアップ手順

### Step 1: Tesseract OCRエンジンのインストール

#### Windows
1. https://github.com/UB-Mannheim/tesseract/wiki からインストーラをダウンロード
2. インストール時に「Additional language data」→「Japanese」にチェックを入れる
3. インストール後、環境変数 PATH に Tesseract のパスを追加
   - デフォルトは `C:\Program Files\Tesseract-OCR`

#### Mac
```bash
brew install tesseract
brew install tesseract-lang   # 日本語データを含む言語パック
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-jpn
```

---

### Step 2: Poppler のインストール（PDF処理用）

#### Windows
1. https://github.com/oschwartz10612/poppler-windows/releases から最新版をダウンロード
2. 解凍して任意の場所に置く（例: `C:\poppler`）
3. 環境変数 PATH に `C:\poppler\Library\bin` を追加

#### Mac
```bash
brew install poppler
```

#### Linux
```bash
sudo apt install poppler-utils
```

---

### Step 3: Pythonライブラリのインストール

```bash
pip install -r requirements.txt
```

または個別に：

```bash
pip install streamlit pytesseract Pillow pdf2image
```

---

### Step 4: アプリの起動

```bash
streamlit run app.py
```

ブラウザが自動で開きます。開かない場合は http://localhost:8501 にアクセスしてください。

---

## 使い方

### 基本的な流れ

1. **原本をアップロード**
   - 左側の「ファイルをアップロード」でPDFまたは画像を選択
   - 「OCR実行」ボタンを押す
   - OCR結果テキストを目視確認し、明らかな誤認識があれば手動修正

2. **入力済み本文を貼り付け**
   - Wordで入力した本文を Ctrl+A → Ctrl+C でコピー
   - 右側のテキストエリアに Ctrl+V で貼り付け

3. **比較条件を設定**
   - 「改行を無視する」「連続空白を無視する」「全角半角差を無視する」を必要に応じてON
   - 句読点差・記号差は基本的に検出対象（無視オプションなし）

4. **照合実行**
   - 「照合実行」ボタンを押す
   - 差分一覧が表示される

5. **差分を確認**
   - 種別フィルターで絞り込んで確認
   - 「原本側」と「入力側」を照らし合わせて修正要否を判断
   - CSVダウンロードで記録・共有も可能

---

## 差分種別の説明

| 種別 | 内容 | 優先度 |
|------|------|--------|
| 🔴 句読点差 | 「。」「、」「．」「，」等の違い | 高 |
| 🟠 括弧・記号差 | 「」『』【】…―等の違い | 高 |
| 🟡 表記差 | 漢字↔かな等、その他の文字違い | 高 |
| 🔵 全角半角差 | 数字・英字の全角↔半角 | 中 |
| ⚪ 空白差 | スペース・全角スペースの違い | 低 |
| 🟣 改行差 | 改行位置の違い | 低 |
| 🟢 挿入 | 原本にないテキストが入力に存在 | 要確認 |
| 🔺 削除 | 原本にあるテキストが入力に存在しない | 要確認 |

---

## ディレクトリ構成

```
gentenapp/
├── app.py                  # メインアプリ（Streamlit）
├── requirements.txt        # Pythonライブラリ一覧
├── README.md               # このファイル
└── modules/
    ├── __init__.py
    ├── ocr.py              # OCR処理モジュール
    ├── diff.py             # 差分比較モジュール
    └── ui_components.py    # UIコンポーネント
```

---

## OCRを使わずにテストする場合

OCRライブラリが未インストールでもテスト可能です。
左側の「OCR結果テキスト」欄に手動でテキストを貼り付けることができます。

**サンプル入力例（左側に貼り付け）:**
```
吾輩は猫である。名前はまだ無い。
どこで生まれたかとんと見当がつかぬ。
何でも薄暗いじめじめした所でニャーニャー泣いて居た事だけは記憶している。
```

**サンプル入力例（右側に貼り付け - 意図的に差分を入れた版）:**
```
吾輩は猫である。名前はまだない。
どこで生れたかとんと見当がつかぬ。
何でも薄暗いじめじめした所でニャーニャー泣いていた事だけは記憶している。
```

---

## 既知の制限

- 縦書きOCRの精度は低い（Tesseractの制限）
- ルビ・傍点は現在未対応
- 複数案件の同時管理は未実装
- Wordファイル（.docx）の直接読み込みは未実装

---

## 今後の改善案

- [ ] 縦書き対応の改善（別OCRエンジン検討）
- [ ] 確認済みフラグ機能（差分ごとにOK/要修正を記録）
- [ ] .docx 直接読込
- [ ] 段落単位の比較モード
- [ ] ルビ・傍点の検出
- [ ] 複数ファイルの一括処理
