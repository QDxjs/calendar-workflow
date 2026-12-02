# README 展示图片

除特别标注外，这些图片展示应用 0.6.14 的界面和真实导出结果。`daily-advice-layouts.png` 是 0.6.16 实际九版式 PNG 联系表；其余原有示例继续保留作历史参考。示例使用古代诗句，不包含用户私人语料、日历批次或个人文件路径。图像作为项目文档发布不改变语录原作者的权利；另见 `../HITOKOTO_SOURCE.md`。

| 文件 | 内容与来源 |
| --- | --- |
| `desktop.png` | 直接渲染 `desktop.CalendarWindow` 的实际 Qt 桌面组件，设置日期 `20270101`、随机制作及种子 `31415`；保存目录显示为通用示例 `calendar_runs`。无操作系统标题栏。 |
| `auto-update-settings.png` | 同一实际窗口滚动到设置底部，显示“启动时自动检查更新”开关；不使用模拟发行消息。 |
| `first-page-preview.png` | 实际 `FirstPageDialog` 首张预览窗口；以导入的左思诗句建立生成计划，经 `run_preview_job` 渲染，并核对 PNG 字节与 C 版式正式导出一致。 |
| `quote-import.png` | 实际 `QuotePreviewDialog` 导入诊断窗口；显示演示文件中的两条有效记录、一条重复记录和一条过短记录，选中重复项查看完整详情。 |
| `calendar-examples.png` | A、C、D 三种版式的实际 PNG 缩略拼图，只增加版式名称和画布边距。 |
| `all-layouts.png` | A–I 九种版式的实际 PNG 对照图；排序从左至右、从上至下。 |
| `calendar-single.png` | C 版式的 2244 × 2804 原尺寸 PNG，未缩放或修改。 |
| `daily-advice-layouts.png` | 0.6.16 实际导出的 A–I 九张 2244 × 2804 PNG 缩略图，并标记版式；使用陶渊明《归去来兮辞》“云无心以出岫，鸟倦飞而知还。”与内置配对「宜倦时知返」，日期 2027-01-01。通过 `plan_pages` / `write_batch` 生产流程渲染，由 `tools/verify_daily_advice.py::sheet` 拼图，未改动日历页图像。D 版可见浅色圆内竖排宜忌，页脚星期居中。 |

生成输入为仓库的 `examples/template_gallery.csv` 和 `examples/template_gallery_F-I.csv`，示例日期为 2027-01-01，诗句为左思《咏史·郁郁涧底松》的“郁郁涧底松，离离山上苗。”。导入诊断另含周兴嗣《千字文》的“天地玄黄，宇宙洪荒。”、一条重复的左思诗句及过短的“短”字演示项。日历内容由现有 `generate.prepare_pages` / `generate.write_batch` 产生，没有修改模板或渲染逻辑。

安装项目桌面依赖后，可在 Windows 的项目根目录运行以下命令，重新生成全部展示图片。脚本读取系统已有的 Segoe UI 与微软雅黑字体，直接渲染实际 Qt 组件（不含操作系统标题栏），覆盖本目录 PNG，并自动清理临时日历批次：

```powershell
python tools/render_readme_images.py
```

重新生成示例可在项目根目录执行下列命令，目标目录必须尚未存在：

```powershell
python generate.py --input examples/template_gallery.csv --outdir output/readme-gallery-a-e
python generate.py --input examples/template_gallery_F-I.csv --outdir output/readme-gallery-f-i
```

0.6.14 原有日历内容由 `generate.prepare_pages` / `generate.write_batch` 产生。0.6.16 联系表由 `tools/verify_daily_advice.py` 调用实际九版式生产渲染器、内置语料和配对数据产生；完整版配对验收材料位于被忽略的 `output/validation-v0.6.16/advice/`。仓库仅收录经过挑选的文档图片；手动生成的完整运行批次、清单和网页保存在被忽略的 `output/` 下。
