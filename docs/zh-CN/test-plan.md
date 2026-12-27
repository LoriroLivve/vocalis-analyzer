# 测试计划与证据

[English](../test-plan.md) | **简体中文** | [日本語](../ja/test-plan.md)

本文说明项目需求中的各项验收测试（测试 A 至 E）分别如何被覆盖。需求文档本身不在本仓库中，因此每项测试的内容都概括在对应的标题中。

## 测试 A — 不依赖 AI 的核心流程
- **自动化：** `tests/test_workflow.py` 依次执行导入 → 分析 → 编辑（含撤销/重做）→ 歌词 → 速度和拍号 →
  保存 → 重新打开 → MIDI 和 VSQX 导出。
- **图形界面：** `tests/test_gui.py` 通过窗口（离屏）覆盖相同的步骤。
- **手动：** 用一段 21 秒的纯人声样本进行了检查（见下文）。
- **示例录音：** `tests/test_demo.py` 检查内置示例录音能得到 README 中承诺的 C3、E3、G3 三个音符。
- **VOCALOID4：** 导出的 VSQX 已在 VOCALOID4 Editor 4.0.0.3 中打开并播放，详见 [vocaloid4-test.md](vocaloid4-test.md)。

## 测试 B — 初学者可用性
- 由一位此前未使用过本应用的人进行了测试，详见 [usability-test.md](usability-test.md)。所有任务均在无帮助的情况下完成；
  测试中发现的首次启动引导缺失问题已修复（新增入门指南和示例录音）。

## 测试 C — 可选的 AI 功能
- 不适用：目前还没有 AI 功能（计划在课程结束后加入）。应用不依赖任何 AI；所有测试都在没有模型和 GPU 的情况下运行。

## 测试 D — 可靠性与错误处理
| 情况 | 测试 |
|---|---|
| 不支持的音频格式 | `test_audio.py::test_unsupported_format` |
| 损坏的音频文件 | `test_audio.py::test_corrupted_file` |
| 空的音频文件 | `test_audio.py::test_empty_file`、`test_wav_with_no_frames` |
| 无声录音 | `test_pitch.py::test_silent_audio_rejected`、`test_cli.py::test_silent_audio` |
| 音高不可靠 | `test_reliability.py::test_noise_is_mostly_not_detected_as_singing` |
| 源音频丢失 | `test_project_io.py::test_missing_audio_still_opens` |
| 无效或损坏的工程文件 | `test_project_io.py`（非 JSON、格式错误、版本更新、缺少字段） |
| 无效的音符数据 | `test_project_io.py::test_invalid_note_data`、`test_model.py`、`test_editing.py` |
| 缺少可选的 AI 模型 | 不适用（尚无 AI 功能） |
| 系统资源不足 | `test_reliability.py::test_out_of_memory_is_reported_by_cli`、`test_gui.py::test_worker_reports_out_of_memory` |
| 导出失败 | `test_reliability.py::test_export_to_read_only_file_fails_cleanly`、`test_*_export.py::test_unwritable_path` |
| 编辑过程中崩溃 | `test_recovery.py`、`test_gui.py`（自动保存与恢复） |

## 测试 E — 自动化测试与持续集成
- `uv run pytest` 运行全部测试；GitHub Actions 在每次 push 和 pull request 时运行 Ruff 和 pytest
  （`.github/workflows/ci.yml`）。

## 手动性能检查
- 录音：3 分 41 秒的纯人声，WAV
- 在 Intel Core i7（第 11 代）笔记本上的分析时间：约 62 秒（约为实时速度的 3.5 倍；分析期间进度条持续更新）
- 有 555 个音符时，编辑（拖动、调整长度、撤销、歌词）依然流畅：是
- Windows 应用（PyInstaller，onedir）：392 MB，无需安装 Python 即可启动

## 已知不足
**代码覆盖率**（`uv run pytest --cov=vocalis_analyzer --cov-branch`，335 个测试）：语句和分支总体覆盖率 **87 %**。

| 部分 | 覆盖率 | 未覆盖的内容 |
|---|---|---|
| `core`（分析、编辑、文件、导出） | 89–100 %，大多数模块为 100 % | `project_io` 和 `recovery` 中少数罕见的文件系统错误路径 |
| `cli` | 95 % | 2 条语句 |
| `gui` 组件 | 86–100 % | 部分鼠标和键盘操作路径 |
| `gui/main_window.py` | 73 % | 依赖对话框的路径（文件对话框、确认框），测试无法点击 |
| `gui/player.py` | 61 % | 真实的音频播放（需要声音设备） |
| `gui/app.py` | 0 % | 应用启动过程；每次启动应用时都会手动检查 |

测试未覆盖或仅部分覆盖的内容：
- **真实歌声的转录准确度**没有系统地测量。自动化测试使用已知音高的生成音；真实歌声只用一段录音检查过
  （手动检查和 VOCALOID4 往返测试）。测试中没有带标注的真实歌声数据集。
- **较宽的颤音与同音重复：** 超过约 0.7 个半音的颤音可能把一个唱出的音拆成多个音符或丢失短小片段；
  在同一音高上没有停顿地连续唱出的两个音节会合并为一个音符。这是仅基于音高的音符检测的局限（没有起音检测）；
  用户需要手动修正这些音符。该问题已列入 README 的“局限性”。
- **音频输出：** 测试覆盖了播放逻辑（位置、跳转、播放单个音符），但没有验证声音确实从扬声器发出；这一点经过了手动检查。
- **鼠标编辑：** 移动、单击和双击音符有自动化测试；拖动调整长度和缩放只经过手动检查。
- **Windows 应用与 VOCALOID4：** PyInstaller 构建过程及其测试在 CI 的 Windows 环境中运行，
  但启动应用以及在 VOCALOID4（商业软件）中打开导出文件是手动检查的。
- **平台：** CI 在 Linux（Python 3.12 和 3.13）和 Windows（发布工作流）上运行；未在 macOS 上测试。
- **可用性：** 测试 B 只有一位参与者。
