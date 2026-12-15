# 数据与产物

本方案不单独复制数据；输入与产物统一由仓库的 `data/` 与 `docs/` 管理。

| 类型 | 路径 |
|---|---|
| 输入题库 | `data/raw/qa_set.jsonl`（或 `data/processed/qa72.jsonl`） |
| 压测 prompt | `src/sota_real_llm_local_best/perf.py` |
| 运行产物 | `outputs/<method>/metrics.json` |
| 归档指标 | `docs/methods/<method>/results/metrics.json` |
| 原始结果 | `docs/metrics/raw/{quality,perf}.json` |

数据来源与格式见 [docs/overview.md](../../../overview.md)；请求 / 指标约定见 [docs/io_contract.md](../../../io_contract.md)。
