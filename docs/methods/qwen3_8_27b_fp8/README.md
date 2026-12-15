# `qwen3_8_27b_fp8` — Qwen3.8-27B-FP8（dense 27B，卡1）

> **一句话**：dense 27B + MTP 的 FP8 单实例，权重最省（29.11 GiB）；同机吞吐是 MoE 对手的 0.61x，
> 但思考模式能把准确率从 90.3% 拉到 98.6%。

| | |
|---|---|
| 模型 | Qwen3.8-27B-FP8（dense 27B，64 层 / 16 层 full-attn）+ MTP |
| 部署 | vLLM，卡1，端口 10005，`served-model-name=model_chat`，`max-num-seqs 16`，KV FP8 |
| 权重 | 29.11 GiB |
| KV 池 / 上下文 | 1,539,180 tokens / `max-model-len` 262144 |
| 输入 / 输出 | 单轮文本 prompt → 流式文本（思考模式另有 reasoning 内容） |
| 适配器 | [`src/sota_real_llm_local_best/methods/qwen3_8_27b_fp8.py`](../../../src/sota_real_llm_local_best/methods/qwen3_8_27b_fp8.py) |

## 方法（部署要点）

dense 结构，没有 MoE 路由开销，权重 29.11 GiB 即可单卡放下；开 MTP 做投机解码、KV 用 FP8 省显存，
`max-num-seqs` 设 16（与对手一致，便于同机对比）。思考 / 非思考只切
`chat_template_kwargs.enable_thinking`，服务与部署不变。

## 实测

问答（`qa72`，72 题）：

| 模式 | `accuracy` | 分类正确率 | 单题端到端 | 平均输出 tokens | 其中思考 tokens |
|---|---:|---|---:|---:|---:|
| 非思考 | 90.3% (65/72) | 数学 75% / 逻辑 89% / 代码 100% / 事实 100% / 指令 100% | 0.107 s | 3.0 | 0.0 |
| 思考 | 98.6% (71/72) | 数学 95% / 其余 100% | 1.203 s | 116.3 | 111.4 |

- 答错题：非思考 #2、#3、#10、#22、#53、#55、#62；思考 #6。
- 思考模式耗时是非思考的 11.24x，收益 +8.3 pt（在 72 题 ±12 pt 的 95% 区间内，属「接近显著」）。

压测（`serving_load`，固定 256 输出 tokens、非思考除非注明）：

| 项 | 请求/s | 输出 tok/s | TTFT p50 | TTFT p95 | TPOT |
|---|---:|---:|---:|---:|---:|
| 并发 1 | 0.92 | 81.1 | 0.095 s | 0.097 s | 11.4 ms |
| 并发 16 | 10.18 | 955.5 | 0.241 s | 0.251 s | 14.1 ms |
| 并发 32 | 10.54 | 995.6 | 1.607 s | 1.761 s | 14.4 ms |
| 并发 32（思考） | 4.10 | 1048.9 | 4.018 s | 4.199 s | 14.4 ms |

长上下文 prefill（随机 nonce 前缀，避免 prefix caching 命中）：

| 目标长度 | 实际 prompt tokens | TTFT | Prefill | 总耗时 |
|---|---:|---:|---:|---:|
| ~8k | 5129 | 0.58 s | 8817 tok/s | 0.92 s |
| ~32k | 20288 | 2.31 s | 8771 tok/s | 2.65 s |

- 原始指标：`results/metrics.json`（由 `outputs/qwen3_8_27b_fp8/metrics.json` 归档）。
- 原始结果：`docs/metrics/raw/quality.json`、`docs/metrics/raw/perf.json`。
- 图：[docs/figures/quality.png](../../figures/quality.png)、[throughput.png](../../figures/throughput.png)、[ttft.png](../../figures/ttft.png)。

## 优点 / 局限

**优点**

- 权重最省：29.11 GiB，单卡余量更大，可给 KV 池或并发留空间；
- 思考模式收益明确（+8.3 pt），且非思考时输出极短（平均 3.0 tokens），适合「只回答数字」类任务；
- prefill 稳定在 ~8.8k tok/s，8k–20k 文档处理可用。

**局限**

- 吞吐是 Qwen4-35B-A3B-FP8 的 0.61x（并发 32：995.6 vs 1634.8 tok/s），单请求 0.47x；
- 长上下文 prefill 只有对手的 0.34x（8771 vs 25470 tok/s），上下文上限 262144（对手 1M）；
- 思考模式单题 1.203 s（11.24x），高并发思考场景 TTFT p95 达 4.199 s；
- 选题仍会错：非思考 #2（余数立方答 125）、#3（答 49）、#55（面积保留位数错），
  思考模式 #6（蜗牛爬井）答 5（正确 8）。

## 适用场景

- 显存吃紧、只需中等并发（≤16）的常驻服务；
- 任务以「短答 + 少量数学/代码语义」为主，或可以接受「难题才开思考」的两段式策略；
- **不要**选它做高并发长文本（≥20k prompt 或并发 32+）——那是 MoE 对手的强项。

## 复现

```bash
# 起服务：卡1，端口 10005，served-model-name=model_chat（dense 27B + MTP，KV FP8，max-num-seqs 16）
curl http://127.0.0.1:10005/v1/models
uv run sota-real-llm-local-best info
uv run sota-real-llm-local-best run all
```

## 已知问题

- 部署启动参数（权重路径 / MTP 层数 / `gpu-memory-utilization`）在各服务的 compose 里，本仓库只记录实测值；
- 思考模式 `max_tokens=1536`，超长截断即判错（与对手同口径）；
- `#22` 日期题非思考答「星期三」，与对手同错，属题库常见的星期推算失手。
