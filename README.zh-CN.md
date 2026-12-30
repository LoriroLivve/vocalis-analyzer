# Vocalis Analyzer

[English](README.md) | **简体中文** | [日本語](README.ja.md)

[![CI](https://github.com/LoriroLivve/vocalis-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/LoriroLivve/vocalis-analyzer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

**把录制的歌声变成可编辑的音符和歌词，并在 VOCALOID4 中打开。**

Vocalis Analyzer 是一款面向 VOCALOID 翻唱制作者的桌面应用。导入一段纯人声录音，程序自动识别
演唱的音符；你在钢琴卷帘中修正音符、输入歌词，然后导出 VOCALOID4 工程文件（VSQX）或 MIDI 文件。
全部功能在普通 CPU 上离线运行，无需 AI 模型。

> 说明：应用界面为英文。下文中的按钮和菜单名称保留英文原名，并在括号中附上中文说明。

![Vocalis Analyzer 主窗口](docs/screenshot-main.png)

---

## 1. 项目介绍

### 要解决的问题
制作一首已有歌曲的 VOCALOID 翻唱，需要把旋律写成音符：每个音的音高、开始时间、时长，以及唱的是哪个
音节。靠耳朵扒谱并逐个输入 VOCALOID 要花好几个小时，对没有音乐制作经验的人来说也很难。

### Vocalis Analyzer 能做什么
- 使用成熟的 CPU 算法（pYIN）检测歌手随时间变化的音高，并转换为音符。
- 把音符叠加在测得的音高曲线上显示，一眼就能看出哪些音符正确、哪些需要修改。不确定的音符用橙色标出。
- 用鼠标修正音符、输入歌词，并设置速度（tempo）和拍号。
- 导出 **VOCALOID4 用的 VSQX 文件**（含日语歌词和音素）或 **MIDI 文件**。

### 目标用户
想要还原歌曲人声旋律的 VOCALOID 用户，尤其是不会扒谱的初学者。基本流程不需要编程、命令行或乐理知识。

### 不包含的功能
不能从完整歌曲中分离人声，也不能自动识别歌词。详见[局限性](#局限性)。

---

## 2. 功能说明

| 步骤 | 功能 |
|---|---|
| **导入** | 支持 WAV、FLAC、MP3；对不支持、损坏、空白或无声的文件给出清楚的提示 |
| **分析** | 一键完成；在后台运行并显示进度条；无需 GPU |
| **检查** | 波形和播放、带音符与音高曲线的钢琴卷帘、音符表格；不确定的音符显示为橙色；可单独播放一个音符用耳朵确认 |
| **修正** | 拖动音符移动位置，拖动右边缘调整长度，双击添加音符；可在表格中直接修改数值；可吸附到十六分音符网格；所有编辑都支持撤销和重做 |
| **歌词** | 输入整行歌词（如 `さくらさくら`），程序自动拆分为音节并按顺序分配给音符；也可单独编辑某个音符的歌词 |
| **音乐设置** | 速度、第一拍的位置（**Use Playhead** 按钮）、拍号；网格会随之对齐音乐 |
| **导出** | VOCALOID4 用的 VSQX（主要格式），或包含歌词、速度和拍号的 MIDI |
| **工程** | 保存并重新打开全部内容；每分钟自动保存，程序崩溃后可恢复 |
| **高级模式** | *View → Advanced Mode*（视图 → 高级模式）：调整音域、发声阈值、最短音符长度和平滑程度后重新分析。默认隐藏，以免干扰初学者 |
| **命令行** | `vocalis analyze` 和 `vocalis export`，可用于脚本和批量处理 |

### 典型使用场景
1. 你有一首歌的纯人声录音（例如官方的清唱音轨，或用其他工具分离出的人声）。
2. 导入后点击 **Analyze**（分析）。等待约为歌曲时长四分之一的时间后，音符就会出现。
3. 设置歌曲的 **速度** 和 **第一拍**，让小节线与音乐对齐。
4. 用 **Play Note**（播放音符，快捷键 **P**）试听橙色音符，拖动修正错误的音符。
5. 选中第一个音符，用 **Enter Lyrics**（输入歌词）输入歌词。
6. **导出** VSQX 文件并在 VOCALOID4 中打开。旋律和歌词都已就位，你只需添加表情参数。

---

## 3. 安装与运行

### 普通用户：Windows 应用（无需安装 Python）

**环境要求：** Windows 10 或 11（64 位），建议 8 GB 内存。下载后无需 GPU，也无需联网。

1. 打开 [Releases 页面](https://github.com/LoriroLivve/vocalis-analyzer/releases)，从最新版本中下载
   `VocalisAnalyzer-windows-x64.zip`。
2. 解压到任意文件夹（例如 `Documents\VocalisAnalyzer`）。
3. 双击 `VocalisAnalyzer.exe`。

**首次启动须知**
- Windows 可能会显示 *"Windows 已保护你的电脑"*，因为本应用没有使用付费证书签名。点击 **更多信息 → 仍要运行** 即可。
- **第一次分析** 会稍慢一些，因为音高检测代码会在首次使用时编译。之后的分析会更快。
- 应用文件夹约 400 MB。卸载时直接删除该文件夹即可。

### 开发者与评审者：从源码运行（Windows、Linux、macOS）

**环境要求：** [uv](https://docs.astral.sh/uv/) 和 Git。uv 会自动安装正确的 Python 版本（3.12）。

```bash
git clone https://github.com/LoriroLivve/vocalis-analyzer.git
cd vocalis-analyzer
uv sync                          # 按 uv.lock 中的确切版本创建 .venv
uv run vocalis-gui               # 启动桌面应用
uv run vocalis --help            # 命令行工具
```

开发时可以用 `uv run python -m vocalis_analyzer.gui.app` 启动图形界面，以便在终端中看到错误信息。

在 Linux 上，Qt 需要一些系统库（Ubuntu：`libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libpulse0`）。

### 作为 Python 包安装

每个发布版本还包含 wheel 和源码包：

```bash
pip install vocalis_analyzer-0.1.1-py3-none-any.whl
vocalis --help
vocalis-gui
```

---

## 4. 使用示例

**第一次使用？** 应用首次启动时会打开一份简短指南（之后可按 **F1** 再次打开）。通过
**Help → Open Demo Recording**（帮助 → 打开示例录音），可以先用一段测试录音体验所有步骤，再使用自己的录音。

### 桌面应用
1. **Import Audio**（导入音频）→ 选择一段纯人声录音。
2. **Analyze**（分析）→ 等待进度条完成。
3. 输入歌曲的 **Tempo**（速度）。播放歌曲，在第一个强拍处暂停，点击 **Use Playhead**（使用播放头）
   设置 **Beat 1**（第一拍）。选择 **Time signature**（拍号）。
4. 检查音符：黑线是测得的音高。如果某个音符的色块没有落在黑线上，它很可能是错的。点击它，按 **P** 试听，
   然后拖到正确的音高。
5. 点击第一个音符，按 **Ctrl+L**，输入歌词，例如 `さくらさくら`。
6. **Save**（保存，Ctrl+S），然后 **Export**（导出，Ctrl+E）→ 选择 *VOCALOID4 file (\*.vsqx)*。
7. 在 VOCALOID4 中：*File → Open*（文件 → 打开）导出的文件。

### 命令行：完整、可复现的示例
这个示例会自己生成测试录音，因此无需任何音频文件即可运行：

```bash
uv run python examples/make_demo_vocal.py demo.wav     # 依次发出 C3、E3、G3（测试音）
uv run vocalis analyze demo.wav --tempo 120 -o demo.vocalis
uv run vocalis export demo.vocalis demo.vsqx
uv run vocalis export demo.vocalis demo.mid
```

`analyze` 步骤的预期输出：

```text
Detected 3 notes (0 low-confidence).
Project saved to demo.vocalis
```

`demo.vsqx` 在 VOCALOID4 中打开后有三个音符：C3、E3 和 G3。使用自己的录音时，把 `demo.wav` 换成你的文件，
并把 `--tempo` 设为歌曲的速度。
`analyze` 不会覆盖已存在的工程文件（其中可能有你的修改）；可用 `-o` 指定其他文件名，或用 `--overwrite` 覆盖。

### 快捷键

| 按键 | 功能 | 按键 | 功能 |
|---|---|---|---|
| Ctrl+I | 导入音频 | Space | 播放 / 暂停 |
| F5 | 分析 | P | 播放选中的音符 |
| Ctrl+S | 保存 | Ctrl+Z / Ctrl+Y | 撤销 / 重做 |
| Ctrl+E | 导出 | Ins / Delete | 添加 / 删除音符 |
| Ctrl+L | 输入歌词 | Ctrl + 鼠标滚轮 | 缩放钢琴卷帘 |

### 需要了解的事项
- **音名采用 VOCALOID 的命名方式：** MIDI 音符 60 是 **C3**，与 VOCALOID 钢琴卷帘一致（许多其他软件称之为 C4）。
- **VSQX 的歌词必须是日语假名**（平假名或片假名）。每个音符都会得到 VOCALOID 所需的音素（さ → `s a`，
  きゃ → `k' a`）。`ー` 会重复前一个元音；`っ` 会变成一个短休止。其他歌词会被导出并以 "a" 演唱，同时给出警告。
- 音符的质量取决于录音：请使用干净的纯人声。

### VOCALOID4 兼容性
VSQX 导出功能依据 VOCALOID4 自身保存的文件构建，并已**在 VOCALOID4 Editor 4.0.0.3 中用 MIKU V4X Original 测试**：
文件打开时没有警告，音符、歌词、音素、速度和拍号均正确。详见 [docs/zh-CN/vocaloid4-test.md](docs/zh-CN/vocaloid4-test.md)。

![在 VOCALOID4 中打开的导出工程](docs/screenshot-vocaloid4.png)

---

## 5. 开发与测试

```bash
uv sync                                       # 安装（包括开发工具）
uv run pytest                                 # 运行全部测试（GUI 测试在后台离屏运行）
uv run pytest --cov=vocalis_analyzer --cov-branch --cov-report=term-missing
uv run ruff check .                           # 静态检查
uv run ruff format .                          # 代码格式化
uv run pre-commit install                     # 每次提交前自动运行 Ruff
uv build                                      # 构建 wheel 和 sdist 到 dist/
```

**测试：** 约 330 个自动化测试覆盖正常、边界和异常情况：音频加载、音高检测（使用生成的测试音）、音符提取、
编辑与撤销、歌词、工程文件、MIDI 和 VSQX 导出（与真实的 VOCALOID4 文件对照检查）、命令行、桌面窗口、
自动保存与恢复，以及一个覆盖完整流程的端到端测试。项目需求中的每项验收测试如何被覆盖，见
[docs/zh-CN/test-plan.md](docs/zh-CN/test-plan.md)。

**持续集成**（GitHub Actions）：
- [`ci.yml`](.github/workflows/ci.yml)：每次 push 和 pull request 时，在 Python 3.12 和 3.13 上运行 Ruff 和全部测试，
  然后构建 wheel，安装到空环境中并进行冒烟测试。
- [`release.yml`](.github/workflows/release.yml)：推送版本标签（`v*`）时，在 Windows 上运行测试，用 PyInstaller
  构建 Windows 应用，构建 wheel 和 sdist，并发布 GitHub Release。

### 项目结构

```text
src/vocalis_analyzer/
├── core/          # 不含 GUI 代码：音频、音高分析、音符、编辑/撤销、歌词、
│                  # 工程文件、MIDI/VSQX 导出、自动保存
├── cli/           # 命令行界面（vocalis analyze / export）
└── gui/           # PySide6 桌面应用
tests/             # pytest 测试；tests/data/jp_reference.vsqx 是一个真实的 VOCALOID4 文件
examples/          # 用于使用示例的示例录音生成器
packaging/         # Windows 应用（PyInstaller）的启动脚本
docs/              # 测试计划、VOCALOID4 测试记录、截图；docs/zh-CN/ 与 docs/ja/ 为译文
```

`core` 包从不导入 Qt，因此所有分析和导出逻辑都可以在没有显示器的环境中测试，命令行和桌面应用共用完全相同的代码。

---

## 局限性

- **仅支持纯人声。** 对带伴奏的完整歌曲，音高检测也会听到乐器，得到的音符不可靠。本项目不包含人声分离。
- 每个工程只有**一个固定速度**；不会自动检测速度。
- **VSQX 导出：** 仅一条音轨；歌词必须是日语假名；不导出力度、颤音、弯音等表情参数；歌手固定为
  MIKU V4X Original（可在 VOCALOID 中打开后更换）。
- **MIDI 歌词**以 UTF-8 存储；某些软件可能需要其他编码来显示日语。
- 音符是需要用耳朵校正的**近似结果**，而不是完美的扒谱。
- **较宽的颤音与同音重复：** 超过约 0.7 个半音的颤音可能把一个唱出的音拆成多个音符，或丢失短小的片段；
  在同一音高上没有停顿地连续唱出的两个音节会合并为一个音符。可手动修正：调整音符长度，再在钢琴卷帘中双击补上缺少的音符。
- 分析一旦开始就无法取消（在笔记本 CPU 上，3–4 分钟的录音约需 1 分钟）。
- 只有一个自动保存槽位：同时运行两个应用实例会共用恢复文件。
- 导出内容是音符和歌词，而不是完成的混音：在添加表情和效果之前，VOCALOID 的渲染听起来会比制作完成的原曲更干、更平淡。

### 课程结束后的计划
以可单独安装的扩展形式加入可选的 AI 功能（人声分离、歌词识别、更好的音高跟踪），支持中文和英文歌词，
以及颤音和表情参数的导出。没有这些扩展时，应用也将始终可以正常使用。

---

## 许可证

Vocalis Analyzer 以 [MIT 许可证](LICENSE) 发布。

Windows 应用捆绑了遵循各自许可证的第三方开源组件，包括 Qt / PySide6（LGPL-3.0）、Qt Multimedia 使用的
FFmpeg（LGPL-2.1+）、libsndfile（LGPL-2.1）、librosa（ISC）、NumPy 和 SciPy（BSD）、numba（BSD）、
mido（MIT）以及 platformdirs（MIT）。应用以文件夹形式（"onedir"）构建，因此这些库保持为独立、可替换的文件。

*开发说明：本项目是《开源软件开发与技术》课程的个人项目。开发中使用了 AI 编程助手进行设计讨论和代码审查；
所有代码均由作者审阅、测试并维护。*
