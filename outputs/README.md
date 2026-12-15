# 运行产物

每个方案一个目录：

```
outputs/<method>/
└── metrics.json     # 按 dataset 嵌套的统一指标（键名见 docs/io_contract.md §5）
```

- 本目录默认不入库（见 `.gitignore`）；
- 报告引用的证据请归档到 `docs/methods/<method>/results/metrics.json` 与 `docs/figures/`；
- 原始运行结果（逐题 rows / 全并发档）归档在 `docs/metrics/raw/`，不要放这里。
