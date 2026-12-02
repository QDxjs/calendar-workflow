# 随附数据

当前源码与便携版读取 `hitokoto/` 内固定版本的 b/d/h/k 四类本地校订 JSON，以及防止已知错误回流的 `CURATION.json`。2026-12-01 校订后保留2,504条记录、2,339条可用候选；处理原则见 `docs/corpus-curation-2026-12-01.md`。`DAILY_ADVICE.json` 保存与2,339条当前可用语录精确绑定的编辑性宜忌和经审阅的分行点。配对方法、快照校验、数据许可边界及导入规则见 `docs/daily-advice.md`。
来源、提交、记录数量、筛选规则和权利说明见根目录
[HITOKOTO_SOURCE.md](../docs/HITOKOTO_SOURCE.md)，上游 AGPL-3.0 原文位于
`hitokoto/AGPL-3.0.txt`。

本项目没有将这些数据改为 MIT。上游也声明并不拥有所有句子的著作权；
日历输出或语料再分发时仍需确认相应权利。

旧的 `chinese-gushiwen-sentences.json` 已退役，不随公开仓库或发行包分发。
