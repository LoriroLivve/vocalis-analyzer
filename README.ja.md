# Vocalis Analyzer

[English](README.md) | [简体中文](README.zh-CN.md) | **日本語**

[![CI](https://github.com/LoriroLivve/vocalis-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/LoriroLivve/vocalis-analyzer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

**録音した歌声を、編集できる音符と歌詞に変換し、VOCALOID4 で開けるようにします。**

Vocalis Analyzer は、VOCALOID でカバー曲を作る人のためのデスクトップアプリです。ボーカルだけの録音を
読み込むと、歌われている音符を自動で検出します。ピアノロールで音符を修正して歌詞を入力し、VOCALOID4 の
プロジェクトファイル（VSQX）または MIDI ファイルとして書き出せます。すべて一般的な CPU 上でオフラインで動作し、
AI モデルは必要ありません。

> 注：アプリの画面は英語です。以下ではボタンやメニューの名前を英語のまま記載し、括弧内に日本語の説明を添えています。

![Vocalis Analyzer のメインウィンドウ](docs/screenshot-main.png)

---

## 1. プロジェクト紹介

### 解決したい問題
既存の曲の VOCALOID カバーを作るには、メロディを音符にする必要があります。各音の高さ、始まる位置、長さ、
そしてその音で歌われる音節です。これを耳コピして VOCALOID に 1 音ずつ入力するには何時間もかかり、
音楽制作の経験がない人には難しい作業です。

### Vocalis Analyzer でできること
- 実績のある CPU 向けアルゴリズム（pYIN）で歌声の音高の変化を検出し、音符に変換します。
- 測定した音高カーブの上に音符を重ねて表示するので、どの音符が正しく、どれを直すべきかが一目でわかります。
  確信度の低い音符はオレンジ色で表示されます。
- マウスで音符を修正し、歌詞を入力し、テンポと拍子を設定できます。
- **VOCALOID4 用の VSQX ファイル**（日本語の歌詞と音素付き）または **MIDI ファイル**として書き出せます。

### 対象ユーザー
曲のボーカルラインを再現したい VOCALOID ユーザー、特に耳コピができない初心者です。基本的な使い方には、
プログラミング、コマンド操作、音楽理論の知識は必要ありません。

### できないこと
完成した曲からボーカルを分離することや、歌詞を自動で認識することはできません。[制限事項](#制限事項)を参照してください。

---

## 2. 機能

| ステップ | できること |
|---|---|
| **読み込み** | WAV・FLAC・MP3 に対応。対応していない、壊れている、空の、または無音のファイルにはわかりやすいメッセージを表示 |
| **解析** | ワンクリック。進捗バー付きでバックグラウンド実行。GPU 不要 |
| **確認** | 再生付きの波形表示、音符と音高カーブを表示するピアノロール、音符の一覧表。確信度の低い音符はオレンジ色。1 音だけ再生して耳で確認可能 |
| **修正** | 音符をドラッグして移動、右端をドラッグして長さを変更、ダブルクリックで追加。表の値を直接編集。16 分音符グリッドへのスナップ。すべての編集を元に戻す／やり直し可能 |
| **歌詞** | `さくらさくら` のように 1 行まとめて入力すると、音節に分けて順番に音符へ割り当て。1 音ずつの編集も可能 |
| **音楽設定** | テンポ、1 拍目の位置（**Use Playhead** ボタン）、拍子。グリッドが曲に合わせて表示される |
| **書き出し** | VOCALOID4 用の VSQX（メイン）、または歌詞・テンポ・拍子付きの MIDI |
| **プロジェクト** | すべてを保存して再び開ける。1 分ごとの自動保存と、クラッシュ後の復元 |
| **詳細モード** | *View → Advanced Mode*（表示 → 詳細モード）：音域、有声判定のしきい値、最短の音符の長さ、スムージングを調整して再解析。初心者の邪魔にならないよう、初期状態では非表示 |
| **コマンドライン** | スクリプトや一括処理用の `vocalis analyze` と `vocalis export` |

### 典型的な使い方
1. 曲のボーカルだけの録音を用意します（公式のアカペラ音源や、別のツールで分離したボーカルなど）。
2. 読み込んで **Analyze**（解析）をクリックします。曲の長さの約 4 分の 1 の時間で音符が表示されます。
3. 曲の **テンポ** と **1 拍目** を設定して、小節線を曲に合わせます。
4. オレンジ色の音符を **Play Note**（音符を再生、キー **P**）で聴き、間違っている音符をドラッグで直します。
5. 最初の音符を選択し、**Enter Lyrics**（歌詞入力）で歌詞を入力します。
6. VSQX ファイルを**書き出し**、VOCALOID4 で開きます。メロディと歌詞はすでに入っているので、あとは表情付けをするだけです。

---

## 3. インストールと起動

### 一般ユーザー向け：Windows アプリ（Python 不要）

**動作環境：** Windows 10 または 11（64 ビット）、メモリ 8 GB 推奨。ダウンロード後は GPU もインターネット接続も不要です。

1. [Releases ページ](https://github.com/LoriroLivve/vocalis-analyzer/releases)を開き、最新リリースから
   `VocalisAnalyzer-windows-x64.zip` をダウンロードします。
2. 好きなフォルダーに展開します（例：`Documents\VocalisAnalyzer`）。
3. `VocalisAnalyzer.exe` をダブルクリックします。

**初回起動時の注意**
- アプリが有料の証明書で署名されていないため、*「Windows によって PC が保護されました」* と表示されることがあります。
  **詳細情報 → 実行** をクリックしてください。
- 音高検出のコードは初回使用時にコンパイルされるため、**最初の解析**は少し時間がかかります。2 回目以降は速くなります。
- アプリのフォルダーは約 400 MB です。アンインストールするにはフォルダーを削除してください。

### 開発者・レビュアー向け：ソースから実行（Windows・Linux・macOS）

**必要なもの：** [uv](https://docs.astral.sh/uv/) と Git。uv が正しいバージョンの Python（3.12）を自動でインストールします。

```bash
git clone https://github.com/LoriroLivve/vocalis-analyzer.git
cd vocalis-analyzer
uv sync                          # uv.lock の正確なバージョンで .venv を作成
uv run vocalis-gui               # デスクトップアプリを起動
uv run vocalis --help            # コマンドラインツール
```

開発中は `uv run python -m vocalis_analyzer.gui.app` で GUI を起動すると、エラーメッセージがターミナルに表示されます。

Linux では Qt にいくつかのシステムライブラリが必要です（Ubuntu の場合：`libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libpulse0`）。

### Python パッケージとして

各リリースには wheel とソース配布物も含まれています。

```bash
pip install vocalis_analyzer-0.1.0-py3-none-any.whl
vocalis --help
vocalis-gui
```

---

## 4. 使用例

**初めての方へ：** 初回起動時に簡単なガイドが開きます（あとから **F1** で再表示できます）。
**Help → Open Demo Recording**（ヘルプ → デモ録音を開く）を使うと、自分の録音を使う前にテスト用の録音ですべての手順を試せます。

### デスクトップアプリ
1. **Import Audio**（音声の読み込み）→ ボーカルだけの録音を選びます。
2. **Analyze**（解析）→ 進捗バーが終わるまで待ちます。
3. 曲の **Tempo**（テンポ）を入力します。曲を再生し、最初の強拍で一時停止して **Use Playhead**（再生位置を使用）を
   クリックすると **Beat 1**（1 拍目）が設定されます。**Time signature**（拍子）を選びます。
4. 音符を確認します。黒い線が測定した音高です。音符のバーが線の上にない場合、その音符はおそらく間違っています。
   クリックして **P** で聴き、正しい高さにドラッグします。
5. 最初の音符をクリックし、**Ctrl+L** を押して歌詞（例：`さくらさくら`）を入力します。
6. **Save**（保存、Ctrl+S）してから **Export**（書き出し、Ctrl+E）→ *VOCALOID4 file (\*.vsqx)* を選びます。
7. VOCALOID4 で *File → Open*（ファイル → 開く）から書き出したファイルを開きます。

### コマンドライン：完全に再現できる例
この例はテスト用の録音を自動で作成するので、音声ファイルがなくても実行できます。

```bash
uv run python examples/make_demo_vocal.py demo.wav     # C3・E3・G3 を順に鳴らす（テスト音）
uv run vocalis analyze demo.wav --tempo 120 -o demo.vocalis
uv run vocalis export demo.vocalis demo.vsqx
uv run vocalis export demo.vocalis demo.mid
```

`analyze` の期待される出力：

```text
Detected 3 notes (0 low-confidence).
Project saved to demo.vocalis
```

`demo.vsqx` を VOCALOID4 で開くと、C3・E3・G3 の 3 つの音符が表示されます。自分の録音を使う場合は、
`demo.wav` を置き換え、`--tempo` に曲のテンポを指定してください。
`analyze` は既存のプロジェクトファイルを上書きしません（編集内容が含まれている可能性があるため）。
別の名前にするには `-o`、上書きするには `--overwrite` を使います。

### キーボードショートカット

| キー | 操作 | キー | 操作 |
|---|---|---|---|
| Ctrl+I | 音声の読み込み | Space | 再生／一時停止 |
| F5 | 解析 | P | 選択した音符を再生 |
| Ctrl+S | 保存 | Ctrl+Z / Ctrl+Y | 元に戻す／やり直し |
| Ctrl+E | 書き出し | Ins / Delete | 音符の追加／削除 |
| Ctrl+L | 歌詞入力 | Ctrl + マウスホイール | ピアノロールのズーム |

### 知っておくと便利なこと
- **音名は VOCALOID 方式です：** MIDI ノート 60 は VOCALOID のピアノロールと同じく **C3** です
  （他の多くのソフトでは C4 と呼ばれます）。
- **VSQX の歌詞は日本語のかな**（ひらがなまたはカタカナ）で入力してください。各音符には VOCALOID が必要とする
  音素が付きます（さ → `s a`、きゃ → `k' a`）。`ー` は直前の母音を伸ばし、`っ` は短い休符になります。
  それ以外の歌詞は書き出されますが「a」で歌われ、警告が表示されます。
- 音符の品質は録音の品質次第です。ノイズの少ない、ボーカルだけの録音を使ってください。

### VOCALOID4 との互換性
VSQX の書き出しは、VOCALOID4 自身が保存したファイルをもとに作られ、**VOCALOID4 Editor 4.0.0.3 と
MIKU V4X Original でテスト済み**です。ファイルは警告なしで開き、音符・歌詞・音素・テンポ・拍子はすべて正しく表示されます。
詳細は [docs/ja/vocaloid4-test.md](docs/ja/vocaloid4-test.md) を参照してください。

![VOCALOID4 で開いた書き出し済みプロジェクト](docs/screenshot-vocaloid4.png)

---

## 5. 開発とテスト

```bash
uv sync                                       # インストール（開発ツールを含む）
uv run pytest                                 # 全テストを実行（GUI テストは画面外で実行）
uv run pytest --cov=vocalis_analyzer --cov-branch --cov-report=term-missing
uv run ruff check .                           # 静的チェック
uv run ruff format .                          # コード整形
uv run pre-commit install                     # コミット前に Ruff を自動実行
uv build                                      # wheel と sdist を dist/ に作成
```

**テスト：** 約 330 個の自動テストで、通常・境界・異常のケースを確認しています。音声の読み込み、音高検出
（生成したテスト音を使用）、音符の抽出、編集と元に戻す操作、歌詞、プロジェクトファイル、MIDI と VSQX の書き出し
（実際の VOCALOID4 ファイルと照合）、コマンドライン、デスクトップ画面、自動保存と復元、そしてワークフロー全体の
エンドツーエンドテストです。プロジェクト要件の各受け入れテストがどう確認されているかは
[docs/ja/test-plan.md](docs/ja/test-plan.md) にあります。

**継続的インテグレーション**（GitHub Actions）：
- [`ci.yml`](.github/workflows/ci.yml)：push と pull request のたびに、Python 3.12 と 3.13 で Ruff と全テストを実行し、
  wheel をビルドして空の環境にインストールし、スモークテストを行います。
- [`release.yml`](.github/workflows/release.yml)：バージョンタグ（`v*`）を push すると、Windows でテストを実行し、
  PyInstaller で Windows アプリをビルドし、wheel と sdist を作成して GitHub Release を公開します。

### プロジェクト構成

```text
src/vocalis_analyzer/
├── core/          # GUI コードなし：音声、音高解析、音符、編集／元に戻す、歌詞、
│                  # プロジェクトファイル、MIDI/VSQX 書き出し、自動保存
├── cli/           # コマンドラインインターフェース（vocalis analyze / export）
└── gui/           # PySide6 デスクトップアプリ
tests/             # pytest テスト。tests/data/jp_reference.vsqx は実際の VOCALOID4 ファイル
examples/          # 使用例のためのデモ録音生成スクリプト
packaging/         # Windows アプリ（PyInstaller）の起動スクリプト
docs/              # テスト計画、VOCALOID4 テスト記録、スクリーンショット。docs/zh-CN/ と docs/ja/ は翻訳
```

`core` パッケージは Qt を一切インポートしないため、解析と書き出しのロジックはすべて画面なしでテストでき、
コマンドラインとデスクトップアプリはまったく同じコードを共有しています。

---

## 制限事項

- **ボーカルだけの録音のみ対応。** 伴奏入りの完成した曲では、音高検出が楽器の音も拾ってしまい、音符が信頼できません。
  ボーカル分離機能は含まれていません。
- プロジェクトごとに**テンポは 1 つ（一定）**です。テンポの自動検出はありません。
- **VSQX の書き出し：** トラックは 1 つ。歌詞は日本語のかなのみ。ダイナミクス、ビブラート、ピッチベンドなどの
  表情パラメータは書き出されません。歌手は MIKU V4X Original に固定です（VOCALOID で開いた後に変更できます）。
- **MIDI の歌詞**は UTF-8 で保存されます。日本語に別の文字コードを想定するソフトもあります。
- 音符は耳で確認して直すための**近似**であり、完璧な採譜ではありません。
- **幅の広いビブラートと同じ高さの連続音：** 約 0.7 半音より幅の広いビブラートは、1 つの音を複数の音符に分けたり、
  短い部分を落としたりすることがあります。また、同じ高さで切れ目なく歌われた 2 つの音節は 1 つの音符になります。
  手動で直してください：音符の長さを調整し、足りない音符をピアノロールでダブルクリックして追加します。
- 解析は一度始めると中断できません（ノート PC の CPU で、3〜4 分の録音に約 1 分）。
- 自動保存のスロットは 1 つだけです。アプリを 2 つ同時に起動すると、復元ファイルを共有します。
- 書き出されるのは音符と歌詞であり、完成したミックスではありません。表情付けやエフェクトを加えるまでは、
  VOCALOID のレンダリングは制作済みの原曲よりも乾いた、平坦な音に聞こえます。

### 授業終了後の予定
ボーカル分離、歌詞認識、より高精度な音高追跡などのオプションの AI 機能を、別途インストールできる追加機能として提供すること、
中国語と英語の歌詞への対応、ビブラートと表情パラメータの書き出し。これらがなくても、アプリは常にそのまま動作します。

---

## ライセンス

Vocalis Analyzer は [MIT ライセンス](LICENSE)で公開しています。

Windows アプリには、それぞれのライセンスに従うサードパーティのオープンソースコンポーネントが同梱されています。
Qt / PySide6（LGPL-3.0）、Qt Multimedia が使用する FFmpeg（LGPL-2.1+）、libsndfile（LGPL-2.1）、librosa（ISC）、
NumPy と SciPy（BSD）、numba（BSD）、mido（MIT）、platformdirs（MIT）などです。アプリはフォルダー形式（"onedir"）で
ビルドされているため、これらのライブラリは個別に置き換え可能なファイルのまま残っています。

*開発メモ：本プロジェクトは「オープンソースソフトウェア開発と技術」の授業の個人課題です。設計の検討とコードレビューに
AI コーディングアシスタントを使用しました。すべてのコードは作者がレビュー・テストし、保守しています。*
