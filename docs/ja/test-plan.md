# テスト計画と根拠

[English](../test-plan.md) | [简体中文](../zh-CN/test-plan.md) | **日本語**

プロジェクト要件の各受け入れテスト（テスト A〜E）がどのように確認されているかをまとめます。要件文書そのものは
このリポジトリに含まれていないため、各テストの内容は見出しに要約しています。

## テスト A — AI を使わない基本ワークフロー
- **自動テスト：** `tests/test_workflow.py` が、読み込み → 解析 → 編集（元に戻す／やり直しを含む）→ 歌詞 →
  テンポと拍子 → 保存 → 再度開く → MIDI と VSQX の書き出し、を順に実行します。
- **GUI：** `tests/test_gui.py` が同じ手順を画面（オフスクリーン）経由で確認します。
- **手動：** 21 秒のボーカルだけのサンプルで確認しました（下記参照）。
- **デモ録音：** `tests/test_demo.py` が、内蔵のデモ録音から README に記載した C3・E3・G3 の音符が得られることを確認します。
- **VOCALOID4：** 書き出した VSQX を VOCALOID4 Editor 4.0.0.3 で開いて再生しました。[vocaloid4-test.md](vocaloid4-test.md) を参照。

## テスト B — 初心者の使いやすさ
- このアプリを使ったことのない人にテストしてもらいました。[usability-test.md](usability-test.md) を参照。
  すべてのタスクを手助けなしで完了しました。テストで見つかった初回起動時の案内不足は修正済みです
  （Getting Started ガイドとデモ録音）。

## テスト C — オプションの AI 機能
- 該当なし：AI 機能はまだありません（授業終了後に予定）。アプリは AI に依存しておらず、すべてのテストは
  モデルも GPU もなしで実行されます。

## テスト D — 信頼性とエラー処理
| ケース | テスト |
|---|---|
| 対応していない音声形式 | `test_audio.py::test_unsupported_format` |
| 壊れた音声ファイル | `test_audio.py::test_corrupted_file` |
| 空の音声ファイル | `test_audio.py::test_empty_file`、`test_wav_with_no_frames` |
| 無音の録音 | `test_pitch.py::test_silent_audio_rejected`、`test_cli.py::test_silent_audio` |
| 信頼できない音高 | `test_reliability.py::test_noise_is_mostly_not_detected_as_singing` |
| 元の音声ファイルが見つからない | `test_project_io.py::test_missing_audio_still_opens` |
| 無効または壊れたプロジェクトファイル | `test_project_io.py`（JSON でない、形式が違う、新しいバージョン、項目の欠落） |
| 無効な音符データ | `test_project_io.py::test_invalid_note_data`、`test_model.py`、`test_editing.py` |
| オプションの AI モデルがない | 該当なし（AI 機能はまだない） |
| システムリソースの不足 | `test_reliability.py::test_out_of_memory_is_reported_by_cli`、`test_gui.py::test_worker_reports_out_of_memory` |
| 書き出しの失敗 | `test_reliability.py::test_export_to_read_only_file_fails_cleanly`、`test_*_export.py::test_unwritable_path` |
| 編集中のクラッシュ | `test_recovery.py`、`test_gui.py`（自動保存と復元） |

## テスト E — 自動テストと CI
- `uv run pytest` ですべてのテストを実行します。GitHub Actions は push と pull request のたびに Ruff と pytest を
  実行します（`.github/workflows/ci.yml`）。

## 手動の性能確認
- 録音：3 分 41 秒のボーカルだけの音声、WAV
- Intel Core i7（第 11 世代）搭載ノート PC での解析時間：約 62 秒（実時間の約 3.5 倍の速さ。解析中は進捗バーが更新される）
- 音符 555 個でも編集（ドラッグ、長さ変更、元に戻す、歌詞）は快適に動作：はい
- Windows アプリ（PyInstaller、onedir）：392 MB。Python をインストールしなくても起動

## 既知の不足点
**コードカバレッジ**（`uv run pytest --cov=vocalis_analyzer --cov-branch`、335 テスト）：文と分岐の全体で **87 %**。

| 部分 | カバレッジ | カバーされていない部分 |
|---|---|---|
| `core`（解析、編集、ファイル、書き出し） | 89〜100 %、ほとんどのモジュールが 100 % | `project_io` と `recovery` のまれなファイルシステムエラーの経路 |
| `cli` | 95 % | 2 文 |
| `gui` のウィジェット | 86〜100 % | 一部のマウス操作・キーボード操作の経路 |
| `gui/main_window.py` | 73 % | ダイアログを伴う経路（ファイルダイアログ、確認ダイアログ）。テストではクリックできない |
| `gui/player.py` | 61 % | 実際の音声再生（サウンドデバイスが必要） |
| `gui/app.py` | 0 % | アプリの起動処理。アプリを起動するたびに手動で確認 |

テストでカバーされていない、または一部しかカバーされていない点：
- **実際の歌声に対する採譜の精度**は体系的に測定していません。自動テストは音高のわかっている生成音を使っており、
  実際の歌声は 1 つの録音でのみ確認しています（手動確認と VOCALOID4 での往復テスト）。テストにはラベル付きの
  実際の歌声のデータセットはありません。
- **幅の広いビブラートと同じ高さの連続音：** 約 0.7 半音より幅の広いビブラートは、1 つの音を複数の音符に分けたり、
  短い部分を落としたりすることがあります。また、同じ高さで切れ目なく歌われた 2 つの音節は 1 つの音符になります。
  これは音高だけに基づく音符検出の限界です（発音の開始を検出していないため）。ユーザーが手動で修正します。
  README の「制限事項」にも記載しています。
- **音声出力：** 再生ロジック（位置、シーク、1 音の再生）はテストしていますが、実際にスピーカーから音が出ることは
  手動で確認しました。
- **マウスでの編集：** 音符の移動、クリック、ダブルクリックはテスト済みです。ドラッグでの長さ変更とズームは手動でのみ確認しました。
- **Windows アプリと VOCALOID4：** PyInstaller でのビルドとそのテストは CI の Windows 環境で実行していますが、
  アプリの起動と、書き出したファイルを VOCALOID4（市販ソフトウェア）で開く確認は手動で行いました。
- **プラットフォーム：** CI は Linux（Python 3.12 と 3.13）と Windows（リリースワークフロー）で実行しています。
  macOS ではテストしていません。
- **使いやすさ：** テスト B の参加者は 1 人です。
