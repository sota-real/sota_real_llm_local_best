# 原始运行结果与跨方案汇总

这里放**证据**：

| 文件 | 内容 | 生成命令 |
|---|---|---|
| `quality.json` | 问答评测原始结果（含每题 `rows`：答案 / 对错 / 延迟 / tokens） | `run quality` |
| `perf.json` | 压测原始结果（`throughput` 20 行 + `long_context` 4 行） | `run perf` |
| `summary.json` | 跨方案汇总（由 `methods/*/results/metrics.json` 聚合） | `report` |

## summary.json 结构

```json
{
  "version": "0.1.0",
  "methods": {
    "<method>": {
      "qa72": {"method": "...", "dataset": "qa72", "metrics": {"accuracy_thinking": 1.0}, "artifacts": {}, "notes": "..."},
      "serving_load": {"method": "...", "dataset": "serving_load", "metrics": {"output_tokens_per_s_conc32": 1634.8}, "artifacts": {}, "notes": "..."}
    }
  }
}
```

## 规则

- 方案专属指标同时归档在 `methods/<method>/results/metrics.json`，不要只留汇总；
- 历史证据不要覆盖：重跑后把旧结论日期写进根 README §8 变更记录；
- 没有本机实测的方案不写数字，只写「未实测」，方案建 `methods/<name>/`（`status=appendix`）并在 `docs/appendix/README.md` 索引。
