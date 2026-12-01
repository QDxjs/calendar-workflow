# 每日文学日历 · Calendar Workflow

[![CI](https://github.com/QDxjs/calendar-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/QDxjs/calendar-workflow/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/QDxjs/calendar-workflow)](https://github.com/QDxjs/calendar-workflow/releases/latest)
[![Code license: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

离线生成每日文学日历的 Windows 桌面工具。选择单日、日期范围、周、月或年，使用九种版式导出 **2244 × 2804** 的高清 PNG、可编辑 SVG、离线网页预览和可恢复的批次清单。当前源码版本：**0.6.17**；已发布的版本以 GitHub Releases 为准。

桌面预览、语录挑选、网页浏览和下载统一使用 2× 高清图片；桌面显示同时适配设备像素比。SVG 逻辑画布仍为 **1122 × 1402**。已有批次可从清单恢复到新目录，用当前模板生成高清版本。

## 软件界面与生成效果

### 桌面界面

在一个窗口内选择生成范围、随机出图数量、版式和语录来源；顶部可以查看历史批次或检查软件更新。下图由 **0.6.14** 的实际桌面组件渲染，使用演示日期与通用保存目录。Windows EXE、窗口和任务栏使用[原创日历与书页图标](assets/calendar.png)。

![每日文学日历桌面界面：左侧设置日期、版式与语录，右侧查看批次摘要并生成或恢复日历](docs/images/desktop.png)

<details>
<summary>展开查看 0.6.14 的自动更新设置、首张预览与语料导入诊断</summary>

生成设置底部可开关“启动时自动检查更新”。发现新版后会先提醒，由用户明确选择下载安装。

![0.6.14 自动更新设置：勾选启动时自动检查更新，并保留手动检查入口](docs/images/auto-update-settings.png)

“查看首张效果”在导出前展示本次首张；内容设置不变时，正式导出的首张与预览一致。下例导入左思诗句并选择 C · 留白版式，尚未保存正式批次。

![0.6.14 首张预览窗口：以左思诗句查看 C 留白版式，可切换适应窗口与原始尺寸](docs/images/first-page-preview.png)

导入确认先展示可用、重复和无效记录数，再按原始位置列出正文、出处和处理原因。下例使用专门准备的古诗文演示数据，包含两条可导入记录、一条重复记录和一条过短记录；选中的重复项在下方显示完整详情。

![0.6.14 语料导入诊断窗口：只读表格定位重复和过短记录，并显示完整正文与出处](docs/images/quote-import.png)

</details>

### 生成结果

下面是 **0.6.16** 用同一天、同一句古诗实际导出的九种版式。宜忌采用与语录同款的仿宋，D 版竖排入圆，星期在所有页脚居中。[了解宜忌如何配对](docs/daily-advice.md)。

![0.6.16 A 至 I 九种版式的实际导出：D 版圆内竖排，九版星期居中](docs/images/daily-advice-layouts.png)

<details>
<summary>展开查看 0.6.14 的历史生成示例</summary>

以下图片由 **0.6.14** 实际导出，展示 **A · 网格、C · 留白、D · 双色圆形**。PNG 原图为 **2244 × 2804**，同时可导出 SVG。

![实际生成的三种日历效果，从左到右为 A 网格、C 留白、D 双色圆形](docs/images/calendar-examples.png)

[查看单页原尺寸 PNG](docs/images/calendar-single.png) · [查看九种版式大图](docs/images/all-layouts.png)

</details>

新版示例为陶渊明《归去来兮辞》的“云无心以出岫，鸟倦飞而知还。”，使用内置配对「宜倦时知返」。历史示例为左思《咏史·郁郁涧底松》的“郁郁涧底松，离离山上苗。”；示例输入与图片来源见[图片说明](docs/images/README.md)。

## 直接使用

1. 在 [Releases](https://github.com/QDxjs/calendar-workflow/releases/latest) 下载 `CalendarWorkflow-版本号-windows-x64.zip`。
2. 完整解压，双击 `CalendarWorkflow.exe`。无需安装 Python；生成日历可离线使用。若默认保存位置不可写，仍可进入主界面并按提示另选目录。
3. 选择生成范围。默认全随机、**1 张 / per Date**；数量只接受正整数，可勾选版式限制随机范围。单日点击“挑选语录 / 搜索…”可从推荐或搜索结果确认一条语录，进入“同语录换版式”。“预览本批”可逐张查看，“重抽本批”重新抽选；需要个人署名时勾选并填写，软件会记住署名设置。导入 JSON／JSONL 时先检查只读诊断。
4. 选择保存位置，点击“生成日历”。生成期间设置暂时锁定，摘要保持为本次任务的内容。任务结束后可以继续编辑；失败时可按提示修正后重试。
5. 生成成功后手动点击“预览日历”打开批次网页。新任务取消或失败后，仍可查看上次成功的批次网页。

请保留 EXE、`_internal/` 和 `Documentation/` 的完整结构。发行页的 **Source code** 是开发源码；普通 Windows 用户应下载上述便携 ZIP。详细操作见 [USER_GUIDE.md](USER_GUIDE.md)。

桌面版可点击窗口上方的“检查更新”。检查、下载和安装需要网络；程序会验证 GitHub 发布的 SHA-256 和包内文件清单，并在用户确认后关闭、更新和重启。默认生成的 `calendar_runs/` 会保留。程序目录不可写时，请按上方方式手动下载并解压新版。

0.6.12 默认启用“启动时自动检查更新”：便携版启动 10 秒后在后台检查，成功结果复用 24 小时，持续运行时定时复查。发现新版后可选“下载并安装”“稍后”或“跳过此版本”；生成任务、其他对话框及窗口未激活时延后提醒，离线失败不弹窗。可在生成设置底部关闭自动检查。检查改用官方 Release 的静态 `update.json`，兼容旧 Release，不再调用 GitHub REST API；手动连续检查复用 60 秒，失败按退避或服务端重试时间处理。

0.6.11 修复了传输已成功却被误报为网络故障的问题。若旧版已无法完成更新检查，首次换用修复版时需手动完整解压新版便携包。

## 功能

- 0.6.17 首张预览和整批预览窗口提供标题栏最大化按钮，便于全尺寸查看高清日历；大图仍可滚动检查。
- 0.6.16 全部九种版式显示与内置语录离线配对的「今日宜忌」；D 版圆内竖排，星期保留原字形并在页脚居中。不匹配的语录不填宜忌，旧批次不会被改写。详见[配对与版式说明](docs/daily-advice.md)。
- 0.6.15 校订内置语料：修正并保留174条，移除63条无法可靠恢复的记录和64条重复副本，保留2,339条可用候选；增加已删 UUID、修正字段与危险字符的防回流检查。详见[校订说明](docs/corpus-curation-2026-12-01.md)。
- 0.6.14 统一导出 **2244 × 2804** 高清 PNG，桌面预览适配高 DPI 屏幕；SVG 保留原逻辑画布，旧清单可恢复为高清图片。
- 0.6.13 调整主窗口内容分布和底部操作区，改善窄窗口日期输入、版式示意、语录挑选、导入诊断与历史列表，并补充键盘焦点和 Tab 顺序。
- 0.6.12 增加后台自动发现与提醒、稍后/跳过版本、缓存与失败退避；发布流程生成静态更新清单，检查不再依赖匿名 GitHub REST API 配额。
- 0.6.11 修复 PowerShell 更新传输的状态格式化异常，恢复成功响应后的版本检查、下载进度和完成通知。
- 0.6.10 修复更新检查和下载的 Windows TLS 证书链验证，保留安全校验并兼容 Windows 系统信任证书与 HTTPS 代理。
- 0.6.9 新增 GitHub 更新检查与便携包自动安装：下载前验证 Release 附件和 SHA-256，安装前验证包内文件，更新后保留生成数据。
- 0.6.8 修复搜索框回车误换候选；回车立即执行完整搜索，点“使用这条”才确认。
- 0.6.7 默认语录和版式全随机，**1 张 / per Date**，数量仅正整数；每张独立语录，A+B、数量 5 表示每日期共 5 张。另有“同语录换版式”，A+B 各出一张。单日挑选提供 3/5 条候选、完整语录库关键词搜索与实际预览；确认才采用，换版式保留选定语录。整批预览可翻页，与导出一致，支持显式重抽。
- 0.6.6 支持勾选 A–I 多种版式或全选：每天按选中的版式各出一张，同一天共用一条语录。摘要显示实际总页数；版式示意窗口支持多选后确认。正文、分隔线与出处按各模板可用空间分配间距，修复多行交叉，图片仍为 **1122 × 1402**。
- 0.6.5 的“打开本次生成文件夹”直接进入最近一次成功生成或恢复的批次目录，查看该批次的 PNG、SVG、网页与清单；生成前及任务进行中禁用，失败或取消保留上次成功的目录。
- 0.6.4 为下拉框增加独立箭头区域，收起时滚轮只滚动页面、不改选项；增大默认窗口，窄窗口自动重排，底部生成与预览操作始终可见，单日手写会自动显示编辑区。
- 0.6.2 单日手写允许正文和出处留空，生成留白日历；只含标点仍会提示修改。空白页与仅出处页支持九种版式导出及清单恢复。
- 0.6.1 新增“单日手写”：输入多行正文与可选出处，实时字数与字段校验；超过 58 字仅提醒，随机版式在九种实际 SVG 试排通过的候选中抽选。手写不改变语料库，切换多日自动回到语录库，草稿仅在本次打开期间保留。
- 手写沿用首张预览、原子导出与清单恢复，内部换行和空出处无损保存；视觉断行仍由当前模板平衡。历史清单改为单次解析，详情展示本地“清单更新时间”，不推断生成时间。
- 0.6.0 新增“历史批次”：重启后扫描当前保存位置，也可另选历史位置，打开批次网页/目录或恢复到新目录；缺失网页、缺图与清单错误分别提示，查看不改原文件。
- 便携版与源码版均记住用户显式选择的保存目录；“恢复默认目录”清除覆盖，默认位置继续随当前程序位置计算。
- 可选的个人署名（最多 32 字）以较小字号居中显示在星期下方；输入和勾选状态会记忆，默认值为空且默认不启用。署名随每页写入 `manifest.csv`，支持恢复。
- 新生成的离线网页支持大图灯箱、左右键翻页、Esc 关闭、适应窗口/原始尺寸及按年月组合筛选。旧批次网页保持原样，可用清单恢复生成新版网页。
- B/E 年份和 A–E 日相关编号随实际日期更新；日编号采用三位年积日，版式 B 的版本号/系列号保持原意。
- 切换日期模式时同步更新输入框与格式提示，回到已填写过的模式会恢复原输入。
- 九种 SVG 版式 A–I，可勾选一种、多种或全选。随机制作将勾选项作为随机范围，每日期出图总数由数量决定，尽量避免相邻图片版式相同；同语录换版式按勾选版式各出一张。
- 版式示意使用同一段内置示例文字。整批预览与正式导出共用内容计划，只改保存位置不影响计划；失败或取消可沿用计划重试，成功后清除本批计划。未填种子时下一批重新抽选，不保证跨批去重；固定种子配合相同参数和语料可复现抽选。
- 本地 Hitokoto b/d/h/k 语料固定版本，保留出处及 UUID；同批次内语录正文不重复。
- 导入自己的 UTF-8 JSON／JSONL 语料。在只读虚拟表格的“可导入”页核对正文与最终展示出处，在“未导入原因”页查看无效或重复记录；选中记录可看完整详情。无可导入记录时只能查看诊断；取消保留当前语料，确认后才替换本次运行中的语料，不修改源文件。
- 桌面导入正文去除首尾空白后须为 4–58 个字符，计入标点和内部空白；正文不会截断，出处单独处理。固定版式框使用估算宽度换行、均衡行长，必要时缩小字号；这不是字体精测或碰撞检测，诗歌分行和特殊符号应实际查看首张效果。
- 生成 SVG、PNG、`index.html` 和 `manifest.csv`；网页支持离线搜索、版式筛选与单页下载。
- 按清单恢复内容和实际版式；生成前预检，失败或取消时清理暂存文件，拒绝覆盖已有批次。
- 包内文件哈希校验，以及随发行包保留的第三方许可和构建依赖记录。

## 从源码运行

当前完整桌面及 PNG 流程面向 **Windows x64**。建议 Python **3.12**，CI 同时检查 3.10 和 3.12。随附 PNG 渲染器是 Windows 可执行文件，尚未验收 macOS / Linux。

```powershell
git clone https://github.com/QDxjs/calendar-workflow.git
cd calendar-workflow
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launcher.py --desktop
```

无需激活虚拟环境即可使用上述命令。首次安装依赖需要联网；安装完成后的日历生成使用本地文件。

终端菜单：`.\.venv\Scripts\python.exe launcher.py --console`。源码版不带参数运行 `launcher.py` 时也进入终端菜单；桌面界面请明确使用 `--desktop`。

手动 CSV 预检及生成：

```powershell
.\.venv\Scripts\python.exe generate.py --input content.csv --check
.\.venv\Scripts\python.exe generate.py --input content.csv --seed 31415
```

CSV 必须包含唯一表头 `date,quote,source,layout`，日期使用 `YYYY-MM-DD`；正文或出处含逗号时请按 CSV 规则加双引号。版式可填 A–I，或填 `R` / `auto` / 留空以随机选择。可使用[可选宜忌字段](docs/daily-advice.md#csv-与清单)指定配对。预检不生成 PNG，也不写出批次。

内置语料与 JSON／JSONL 语料库（包括命令行 `--quotes`）共用 4–58 字符筛选；CLI CSV 或既有 manifest 没有统一的 58 字上限，继续按原有处理方式校验与恢复。

## 输出与恢复

便携版默认保存到 EXE 同目录的 `calendar_runs/`；源码版默认保存到 `output/calendar_runs/`。更改后会记住用户选择，点击“恢复默认目录”可清除覆盖。程序在生成前检查保存位置是否可写；若检查未通过，请在界面改选可写目录，程序不会自动换目录。每次生成一个独立批次：

```text
批次目录/
├── svg/2027-01-01_layout-C.svg
├── png/2027-01-01_layout-C.png
├── index.html
└── manifest.csv
```

清单记录日期、ISO 周、实际版式、语录、出处、UUID、宜忌、制作者署名、种子及程序版本。旧清单缺少宜忌字段仍可恢复，不会重新匹配宜忌。桌面版可点击“从批次清单恢复…”；命令行示例：

```powershell
.\.venv\Scripts\python.exe generate.py --replay .\某个批次\manifest.csv --outdir .\restored-batch
```

恢复目录必须尚未存在。恢复使用当前模板、字体和渲染器；如需保存原始像素效果，请同时备份原图片。

## 检查与构建

```powershell
.\.venv\Scripts\python.exe tools/check_project.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
.\build_portable.ps1
```

构建脚本在临时目录打包，收集许可并自检九种版式示意、首张一致性、单页生成及清单恢复的取消和重试，通过后才生成 `dist/CalendarWorkflow/`，已有目录不会被覆盖。发布版本标签会触发 GitHub Actions，自动构建便携 ZIP、校验文件并创建 Release。具体步骤见 [RELEASE_HANDOFF.md](RELEASE_HANDOFF.md)。

## 开源与维护

原创代码和文档采用 [MIT](LICENSE)，版权人为青灯。特别感谢 [Hitokoto 一言开源社区](https://github.com/hitokoto-osc/sentences-bundle) 和 [resvg](https://github.com/linebender/resvg)。第三方组件的许可边界见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

内置语料以固定版本的漫画（b）、文学（d）、影视（h）、哲学（k）四类共 2,631 条上游记录为基础；2026-12-01 本地校订后保留 2,504 条，按长度、出处等规则筛选后有 2,339 条可用候选。上游声明 AGPL-3.0，同时提示并不拥有所有句子的著作权。**本项目 MIT 不会额外授予语料或单条句子的使用权。** 来源、固定提交与随附许可见 [HITOKOTO_SOURCE.md](HITOKOTO_SOURCE.md) 和 `data/hitokoto/`；公开或商业再分发前请核对相应内容权利。

- 不熟悉 GitHub 维护：先看 [MAINTENANCE.md](MAINTENANCE.md)。
- 报告问题或建议：[Issues](https://github.com/QDxjs/calendar-workflow/issues)。
- 参与修改：[CONTRIBUTING.md](CONTRIBUTING.md)；安全问题：[SECURITY.md](SECURITY.md)。
- 版本变化：[CHANGELOG.md](CHANGELOG.md)；后续方向：[ROADMAP.md](ROADMAP.md)。
