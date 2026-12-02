# 每日文学日历 · Calendar Workflow

[![CI](https://github.com/QDxjs/calendar-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/QDxjs/calendar-workflow/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/QDxjs/calendar-workflow)](https://github.com/QDxjs/calendar-workflow/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

面向 Windows 的离线文学日历生成器。选择日期、语录和版式，生成高清图片、可编辑矢量图与可搜索的离线批次预览。

> 当前源码：`main` / 0.6.17。最新正式发行版：0.6.14。源码已包含尚未发布的后续改动；普通用户请下载 Releases 中的便携包。

[下载最新 Windows 便携版](https://github.com/QDxjs/calendar-workflow/releases/latest) · [使用手册](docs/USER_GUIDE.md) · [报告问题](https://github.com/QDxjs/calendar-workflow/issues)

## 预览

一份日历内容可以用九种风格呈现。以下为实际生成的 A–I 高清版式示例。

![每日文学日历 A–I 九种版式示例](docs/images/daily-advice-layouts.png)

## 功能

- 按单日、日期范围、周、月或年生成；支持随机选择、固定种子和手写单日内容。
- 提供 A–I 九种 SVG 版式，并导出 **2244 × 2804** PNG。
- 使用内置文学语录，或导入 JSON / JSONL 语料及 CSV 日历任务。
- 输出 SVG、PNG、可离线浏览的 HTML 画廊和可恢复的 `manifest.csv`。
- 预览单页或整批日历；检查并恢复历史批次，不覆盖已有文件。
- 生成和浏览可离线使用；检查或安装软件更新需要网络。

详细操作、输入格式和恢复说明见 [用户手册](docs/USER_GUIDE.md)。

## 下载使用

1. 从 [Releases](https://github.com/QDxjs/calendar-workflow/releases/latest) 下载 `CalendarWorkflow-版本号-windows-x64.zip`。
2. 完整解压后运行 `CalendarWorkflow.exe`；无需另装 Python。
3. 选择日期、内容与版式，然后生成并预览日历。

请保留发行包中的 `_internal/` 和 `Documentation/` 目录。GitHub 自动生成的 **Source code** 是开发源码，不是 Windows 应用安装包。

## 从源码运行

开发和完整桌面流程面向 **Windows x64**。建议使用 Python 3.12；CI 覆盖 Python 3.10 和 3.12。

```powershell
git clone https://github.com/QDxjs/calendar-workflow.git
cd calendar-workflow
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launcher.py --desktop
```

批量处理 CSV 也可通过命令行完成：

```powershell
.\.venv\Scripts\python.exe generate.py --input content.csv --check
.\.venv\Scripts\python.exe generate.py --input content.csv --seed 31415
```

CSV 格式及宜忌字段见[说明](docs/daily-advice.md#csv-与清单)；终端菜单可运行 `launcher.py --console`。

## 技术栈与结构

- **桌面界面：** Python、PySide6 / Qt Widgets。
- **绘图与导出：** Python SVG 模板、resvg PNG 渲染、Python 标准库批次发布与 HTML 预览。
- **便携构建：** PyInstaller；GitHub Actions 执行检查、测试和发行构建。

核心实现位于 `calendar_workflow/` Python 包：九种版式、桌面界面、语录、更新和批次导出各按职责拆分，方便单独测试与维护。仓库根目录只保留 `launcher.py` 与 `generate.py` 两个稳定命令入口，以及兼容旧导入的轻量转发模块。维护和发布说明集中在 `docs/`、自动检查脚本集中在 `tools/`。见 [贡献指南](CONTRIBUTING.md) 和 [维护手册](docs/MAINTENANCE.md)。

运行测试：

```powershell
python tools/check_project.py
python -m unittest discover -s tests -v
```

## 许可证与语料来源

原创代码采用 [MIT 许可证](LICENSE)。内置语料来自固定版本的 [Hitokoto 一言句库](docs/HITOKOTO_SOURCE.md)，上游声明 AGPL-3.0 并提示句子版权并非全部由其持有。**本项目的 MIT 许可证不授予语料或单条引文的额外使用权。**公开或商业再分发语录前，请核对来源及相应权利；第三方组件许可见 [第三方组件说明](docs/THIRD_PARTY_NOTICES.md)。

## 参与项目

- [贡献指南](CONTRIBUTING.md) · [安全问题](SECURITY.md) · [更新日志](CHANGELOG.md)
- [项目路线图](docs/ROADMAP.md) · [发布验收记录](docs/validation_v0.6.17.md)
