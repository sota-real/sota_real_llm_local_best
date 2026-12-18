# IO 契约 — 请求 / 输出 / 产物 / 指标

新增方案必须遵守本文件，否则数字不可比。

## 1 请求与判分口径

- 客户端：OpenAI 兼容 `/v1/chat/completions`，`stream=True`，`stream_options={"include_usage": True}`，`temperature=0`。
- 思考开关：`extra_body={"chat_template_kwargs": {"enable_thinking": <bool>}}`（两模型一致）。
- token 上限：非思考 `max_tokens=256`（题库可按题给 `max_tokens`）；思考 `max_tokens=1536`，超长截断即判错。
- TTFT：流式首个 token 到达时间——**思考内容或正文任一先到为准**。
- 判分只看最终答案文本，不看推理过程。

## 2 输入（`data/raw/qa_set.jsonl`，每行一个 JSON）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | int | 题号，全库唯一，`REPORT.md` §6 按它排序 |
| `category` | str | 数学推理 / 逻辑推理 / 代码语义 / 事实细节 / 指令遵循 |
| `question` | str | 单轮问题（含「只回答数字」等约束） |
| `answers` | list[str] | 可接受答案（多写法） |
| `mode` | str | `number`（数值容差）/ `contains`（关键词包含）/ 其它按精确匹配 |
| `max_tokens` | int | 可选，非思考模式下的单题上限，默认 256 |

压测输入不在数据文件里：`perf.PERF_PROMPT`（固定 256 输出 tokens）与 `perf.build_long_prompt()`（随机 nonce 前缀，避免 prefix caching 命中）。

## 3 输出（统一出口）

`src/sota_real_llm_local_best/types.py::MethodResult`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `method` | str | 方案名（`qwen3_8_27b_fp8` / `qwen4_35b_a3b_fp8`），与 `methods/<method>/` 目录名、`method.json.name` 一致 |
| `dataset` | str | `qa72` 或 `serving_load` |
| `metrics` | dict[str, float] | 统一指标，键名见 §5 |
| `artifacts` | dict[str, str] | 产物路径（相对仓库根） |
| `notes` | str | 计时口径 / 失败模式 / 许可 |

每个方案产出两条 `MethodResult`（两个数据集各一条）。

## 4 产物路径

```
<repo>/
├── REPORT.md                     # 由 report.py 生成（完整数据表）
├── methods/<method>/
│   ├── method.json               # 方案元数据（name / display_name / status / license）
│   ├── adapter.py                # 方案清单：导出 NAME 与 SPEC（部署参数）
│   ├── README.md                 # 方法报告
│   ├── paper/                    # 模型卡 / 论文 / 权重来源
│   ├── results/                  # metrics.json 归档（入库）+ README
│   ├── data/                     # 输入题库与产物路径说明
│   ├── outputs/                  # 运行产物（不入库）：metrics.json
│   └── weights/                  # 权重（不入库，可选）
├── outputs/README.md             # 跨方案共享缓存说明
└── docs/
    ├── metrics/raw/
    │   ├── quality.json          # 原始问答结果（含逐题 rows）
    │   ├── perf.json             # 原始压测结果（throughput / long_context）
    │   └── summary.json          # 跨方案汇总（由 collect_metrics 从 methods/*/results/metrics.json 生成）
    └── figures/
        ├── quality.png  throughput.png  ttft.png
        └── INDEX.md              # 由 scripts/make_figures.py 生成
```

## 5 指标字段

| 字段 | 方向 | 说明 |
|---|---|---|
| `accuracy_non_thinking` | ↑ | `qa72` 非思考正确率（0–1） |
| `accuracy_thinking` | ↑ | `qa72` 思考正确率（0–1） |
| `avg_latency_s_non_thinking` / `avg_latency_s_thinking` | ↓ | 单题端到端耗时 |
| `avg_completion_tokens_*` | — | 平均输出 tokens（思考模式含推理 token） |
| `avg_reasoning_tokens_thinking` | — | 平均推理 tokens |
| `n_questions` | — | 题库题数（72） |
| `output_tokens_per_s_conc1` / `_conc32` | ↑ | 非思考、固定 256 输出 tokens 的输出吞吐 |
| `req_per_s_conc32` | ↑ | 并发 32 的请求吞吐 |
| `ttft_p95_s_conc32` | ↓ | 并发 32 的首 token p95 |
| `tpot_ms_conc32` | ↓ | 并发 32 的解码速度 |
| `prefill_tokens_per_s_32k` | ↑ | ~20k prompt 的 prefill 速度 |
| `ttft_s_32k` | ↓ | ~20k prompt 的首 token |
| `weights_gib` | ↓ | 权重显存占用（服务日志） |
| `kv_pool_mtokens` | ↑ | KV 池容量（百万 tokens） |
| `ctx_len` | ↑ | `max-model-len` |
| `failure` | — | 失败题号 / 超时并发档，写进 `notes` |

## 6 新增方案的最小要求

1. 新建 `methods/<name>/`（snake_case）并写 `method.json`；在 `adapter.py` 导出 `NAME` 与 `SPEC`（服务名 / 端口 / 卡号 / 权重 / KV 池 / 上下文上限），`registry.py` 自动发现，无需中央注册表；
2. 两种模式（思考 / 非思考）都跑，题库与压测参数不改；
3. 在 `methods/<name>/` 下建 README + paper/ + results/ + data/，写清部署参数 / 计时口径 / 失败模式 / 许可；
4. `methods/<name>/outputs/metrics.json` 与 `methods/<name>/results/metrics.json` 同源（由 `summary.write_results` 写出）；
5. 更新根 `README.md` 榜单与 `docs/metrics/raw/summary.json`（`report` 生成）。
