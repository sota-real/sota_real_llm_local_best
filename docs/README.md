# 文档索引

根目录 [README.md](../README.md) 是**汇总报告**；[REPORT.md](../REPORT.md) 是自动生成的完整数据表。
本目录是项目概况与共享文档；每个方案一个自包含文件夹，放在根目录 `methods/` 下。

| 文档 | 内容 |
|---|---|
| [../README.md](../README.md) | **汇总报告**：结论、按维度榜单、数据、方案、带图对比、复现 |
| [../REPORT.md](../REPORT.md) | 完整数据表：全并发档、逐题作答明细、口径说明 |
| [overview.md](overview.md) | **项目概况**：目标 / 任务定义 / 数据 / 评测口径 / 复现 / 目录结构 |
| [io_contract.md](io_contract.md) | 请求 / 输出 / 产物路径 / 指标字段契约 |
| [../methods/](../methods/) | 方案目录（每个 `methods/<name>/` 含 `method.json` + `adapter.py` + `README.md` + `paper/` + `results/` + `data/`） |
| [appendix/](appendix/) | 落选 / 未实测方案 |
| [upstream/](upstream/) | 上游模型卡 / 权重 / 许可 |
| [figures/](figures/) | 共享图与 `INDEX.md` |
| [metrics/raw/](metrics/raw/) | 原始运行结果与跨方案汇总 `summary.json` |
| [papers/](papers/) | 背景论文 |

维护规则与评测契约见根目录 [AGENTS.md](../AGENTS.md)。
