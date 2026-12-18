# 数据与产物

本方案不单独复制数据；输入由仓库的 `data/` 共享，运行产物与归档写 `methods/qwen4_35b_a3b_fp8/`。

| 类型 | 路径 |
|---|---|
| 输入题库 | `data/raw/qa_set.jsonl`（或 `data/processed/qa72.jsonl`） |
| 压测 prompt | `src/sota_real_llm_local_best/perf.py` |
| 运行产物 | `methods/qwen4_35b_a3b_fp8/outputs/metrics.json` |
| 归档指标 | `methods/qwen4_35b_a3b_fp8/results/metrics.json` |
| 原始结果 | `docs/metrics/raw/quality.json`、`docs/metrics/raw/perf.json` |

题库为自建、随仓库分发，校验信息见 [data/raw/SOURCES.json](../../../data/raw/SOURCES.json)；
格式说明见 [docs/overview.md](../../../docs/overview.md)；请求与指标约定见 [docs/io_contract.md](../../../docs/io_contract.md)。
