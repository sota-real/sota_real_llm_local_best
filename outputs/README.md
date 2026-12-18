# 跨方案共享缓存

本目录仅用于**跨方案共用的缓存 / 中间产物**（默认不入库，见 `.gitignore`）。

- 方案自己的运行产物写到 `methods/<name>/outputs/`（`paths.method_outputs_dir(name)`，已 gitignore）：

  ```
  methods/<method>/outputs/
  └── metrics.json     # 按 dataset 嵌套的统一指标（键名见 docs/io_contract.md §5）
  ```

- 跑完 `report` 后 `metrics.json` 会归档到 `methods/<method>/results/metrics.json`（入库）；
- 报告引用的证据在 `methods/<method>/results/` 与 `docs/figures/`；
- 原始运行结果（逐题 rows / 全并发档）归档在 `docs/metrics/raw/`，不要放这里。
