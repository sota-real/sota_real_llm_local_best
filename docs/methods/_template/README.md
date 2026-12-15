# `<method>` — 单方案报告模板

> 复制本文件夹为 `docs/methods/<method>/`，替换占位符；`paper/`、`results/`、`data/` 一并复制。

> **一句话**：TODO（它是什么、在本项目的定位、一个关键数字）。

| | |
|---|---|
| 模型 | TODO（名称 / 参数量 / 量化） |
| 部署 | TODO（卡号 / 端口 / `served-model-name`） |
| 权重 | TODO（GiB） |
| KV 池 / 上下文 | TODO |
| 输入 / 输出 | 单轮文本 → 流式文本 |
| 适配器 | `src/sota_real_llm_local_best/methods/<method>.py` |

## 方法（部署要点）

TODO：3–6 句讲清部署形态（dense / MoE、MTP、KV FP8、max-num-seqs 等），以及它与对手的结构差异。

## 实测

| 数据集 | `accuracy_non_thinking` | `accuracy_thinking` | 单题端到端（非思考/思考） | 资源 |
|---|---:|---:|---:|---:|
| `qa72` | TODO | TODO | TODO | TODO |

| 压测项 | `output_tokens_per_s` | `tpot_ms` | `ttft_p95_s` | 备注 |
|---|---:|---:|---:|---|
| 并发 1 | TODO | TODO | TODO | 非思考 |
| 并发 32 | TODO | TODO | TODO | 非思考 |
| 20k prefill | TODO（tok/s） | — | TODO | 长上下文 |

- 计时口径：TODO（纯推理 / 端到端；是否含思考 token）。
- 原始指标：`results/metrics.json`（由 `outputs/<method>/metrics.json` 归档）。
- 图见 [docs/figures](../../figures/README.md)；跨方案对比见根 [README.md](../../../README.md)。

## 优点 / 局限

**优点**

- TODO

**局限**

- TODO（失败模式写具体题号与现象）

## 适用场景

TODO：什么条件下选它，什么条件下不要选。

## 复现

```bash
# TODO：起服务（端口 / served-model-name / 关键启动参数）
curl http://127.0.0.1:<port>/v1/models
uv run sota-real-llm-local-best run all
```

## 已知问题

- TODO
