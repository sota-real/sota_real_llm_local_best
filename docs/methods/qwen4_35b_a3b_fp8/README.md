# `qwen4_35b_a3b_fp8` — Qwen4-35B-A3B-FP8（MoE 35B / 3B 激活，卡3）

> **一句话**：MoE 结构（35B 总参 / 3B 激活）+ 1 层 MTP，同机全维度第一：并发 32 输出吞吐 1634.8 tok/s、
> 思考模式 72/72，代价是权重 39.0 GiB。

| | |
|---|---|
| 模型 | Qwen4-35B-A3B-FP8（MoE，40 层 / 10 层 full-attn）+ 20B ngram 嵌入（CPU）+ 1 层 MTP |
| 部署 | vLLM，卡3，端口 10006，`served-model-name=model_chat_qwen4`，`max-num-seqs 16`，KV FP8 |
| 权重 | 39.0 GiB |
| KV 池 / 上下文 | 3,806,474 tokens / `max-model-len` 1048576 |
| 输入 / 输出 | 单轮文本 prompt → 流式文本（思考模式另有 reasoning 内容） |
| 适配器 | [`src/sota_real_llm_local_best/methods/qwen4_35b_a3b_fp8.py`](../../../src/sota_real_llm_local_best/methods/qwen4_35b_a3b_fp8.py) |

## 方法（部署要点）

MoE 每 token 只激活约 3B 参数，所以单卡 39.0 GiB 权重下仍能保持低 TPOT（8.6 ms vs dense 的 14.4 ms）；
20B ngram 嵌入放在 CPU，KV 用 FP8，`max-num-seqs` 与对手一致设 16。
`max-model-len=1048576`、KV 池 3.81M tokens，是 20k+ 长文档场景的主要优势。
思考 / 非思考只切 `chat_template_kwargs.enable_thinking`。

## 实测

问答（`qa72`，72 题）：

| 模式 | `accuracy` | 分类正确率 | 单题端到端 | 平均输出 tokens | 其中思考 tokens |
|---|---:|---|---:|---:|---:|
| 非思考 | 93.1% (67/72) | 数学 85% / 逻辑 94% / 代码 100% / 事实 100% / 指令 88% | 0.103 s | 15.1 | 0.0 |
| 思考 | 100.0% (72/72) | 全部 100% | 0.304 s | 63.9 | 57.7 |

- 答错题：非思考 #22、#48、#53、#54、#55；思考模式无错题。
- 思考模式耗时是非思考的 2.95x（远低于 dense 对手的 11.24x），收益 +6.9 pt。

压测（`serving_load`，固定 256 输出 tokens、非思考除非注明）：

| 项 | 请求/s | 输出 tok/s | TTFT p50 | TTFT p95 | TPOT |
|---|---:|---:|---:|---:|---:|
| 并发 1 | 1.03 | 171.4 | 0.055 s | 0.070 s | 5.5 ms |
| 并发 16 | 11.44 | 1640.1 | 0.231 s | 0.236 s | 8.2 ms |
| 并发 32 | 11.38 | 1634.8 | 1.501 s | 1.588 s | 8.6 ms |
| 并发 32（思考） | 7.04 | 1802.2 | 2.348 s | 2.397 s | 8.1 ms |

长上下文 prefill（随机 nonce 前缀，避免 prefix caching 命中）：

| 目标长度 | 实际 prompt tokens | TTFT | Prefill | 总耗时 |
|---|---:|---:|---:|---:|
| ~8k | 5134 | 0.26 s | 19433 tok/s | 0.52 s |
| ~32k | 20297 | 0.80 s | 25470 tok/s | 1.03 s |

- 原始指标：`results/metrics.json`（由 `outputs/qwen4_35b_a3b_fp8/metrics.json` 归档）。
- 原始结果：`docs/metrics/raw/quality.json`、`docs/metrics/raw/perf.json`。
- 图：[docs/figures/quality.png](../../figures/quality.png)、[throughput.png](../../figures/throughput.png)、[ttft.png](../../figures/ttft.png)。

## 优点 / 局限

**优点**

- 全维度第一：吞吐 1.64x（并发 32）、TTFT p95 更低、prefill 2.90x、上下文 4x；
- TPOT 8.6 ms（对手 14.4 ms），单请求 171.4 tok/s（对手 81.1）——同等并发下用户体感更快；
- 思考模式 72/72，且只多花 0.20 s/题，是「难题直接开思考」的现实选项。

**局限**

- 权重 39.0 GiB（对手 29.11 GiB），单卡余量更小，KV 池虽大但 `gpu-memory-utilization` 更紧；
- 部署更复杂：20B ngram 嵌入跑在 CPU，依赖主机内存与进程间通信；
- 非思考仍会算错：`#53` 输出 `**33**`（正确 47）、`#55` 答 9.3（正确 15.6）、`#54` 答 3（正确 8）；
- 并发 32 时 TTFT p95 从 0.236 s 抬到 1.588 s（排队），超过 `max-num-seqs 16` 后收益递减。

## 适用场景

- 默认推荐：高并发短答（非思考）与长文档 / 大上下文（prefill 25k tok/s）的主力服务；
- 需要「一次答对」的难题场景：开思考，成本仅 2.95x；
- **不要**在显存极紧（<40 GiB 可用于权重）的单卡上部署。

## 复现

```bash
# 起服务：卡3，端口 10006，served-model-name=model_chat_qwen4（MoE + 1 层 MTP，KV FP8，max-num-seqs 16）
curl http://127.0.0.1:10006/v1/models
uv run sota-real-llm-local-best info
uv run sota-real-llm-local-best run all
```

## 已知问题

- 部署启动参数（权重路径 / ngram 嵌入进程 / `gpu-memory-utilization`）在各服务的 compose 里，本仓库只记录实测值；
- 思考模式 `max_tokens=1536`，超长截断即判错（与对手同口径）；
- `#48`（3.7 四舍五入）非思考答 3，说明非思考模式仍缺「先算后答」的自我校验。
