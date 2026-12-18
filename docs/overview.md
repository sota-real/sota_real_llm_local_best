# 项目概况 — sota_real_llm_local_best

> 本页说明**这个项目是什么、数据从哪来、怎么评测与复现、目录怎么组织**。
> 当前结论、完整榜单与图像证据在根目录汇总报告：[../README.md](../README.md)；
> 逐题明细与全并发档数据在 [../REPORT.md](../REPORT.md)。

## 1 定位

`sota_real` 系列中的 **`llm_local_best`** 方向：本地部署大模型服务（vLLM + OpenAI 兼容接口）的选型评测台。

要回答的工程问题：**在同一台机器、同一套题库、同一套压测参数下，哪个模型 / 哪种部署是「当前时间点各维度最优」**，
以及「思考模式值不值得开」——即效果提升多少、端到端成本增加多少。

不绑定模型：新模型接进来只需新增一个自包含方案目录 `methods/<name>/`（`adapter.py` 的 `SPEC` + 文档四件套）。

## 2 任务定义

- 输入：单轮中文 prompt（题库 72 题 + 固定压测 prompt + 长文档填充 prompt）。
- 输出：流式文本；思考模式还会产出推理内容（`reasoning` / `reasoning_content`），但**判分只看最终答案文本**。
- 真值：题库 `answers` 字段（人工编写），按 `mode` 用规则判分：
  `number`（整数容差 0.5、非整数 1%）、`contains`（关键词包含）、其余精确匹配。
- 约束：两个服务各占一张卡、各用一个端口（10005 / 10006），`temperature=0`，
  非思考 `max_tokens=256`、思考 `max_tokens=1536`；超出截断即判错。

## 3 数据

| 数据集 | 规模 | 内容 | 说明 |
|---|---|---|---|
| `qa72` | 72 题 | 数学推理 20 / 逻辑推理 18 / 代码语义 14 / 事实细节 12 / 指令遵循 8 | 自建题库，`number` 54 题、`contains` 18 题 |
| `serving_load` | 5 档并发 × 2 模式 + 2 档长上下文 | 固定压测 prompt；长上下文用「设备维护知识库」文档填充到 ~8k / ~32k 字符 | prompt 写在 `perf.py`，无外部数据 |

- 来源：`data/raw/qa_set.jsonl`（本项目自建，随仓库分发）；校验信息见 [data/raw/SOURCES.json](../data/raw/SOURCES.json)。
- 许可：题库为自建内容，可自由改写；不含第三方版权材料。
- 数据预览图：暂无（题库为文本，对比图见 `docs/figures/`）。

## 4 评测口径

| 指标 | 定义 | 方向 | 备注 |
|---|---|---|---|
| `accuracy_non_thinking` / `accuracy_thinking` | 72 题正确率 | ↑ | 主指标，两种模式都报 |
| `avg_latency_s_*` | 单题端到端耗时（含思考 token） | ↓ | 思考模式的真实成本 |
| `output_tokens_per_s_conc1/32` | 输出吞吐（固定 256 输出 tokens） | ↑ | 单请求 / 并发 32 |
| `req_per_s_conc32` | 请求吞吐 | ↑ | 并发 32 |
| `ttft_p50/p95_s` | 首 token 延迟（思考/正文先到为准） | ↓ | |
| `tpot_ms` | `(端到端 - TTFT) / (输出 tokens - 1)` | ↓ | 解码速度 |
| `prefill_tokens_per_s_32k` | `prompt_tokens / TTFT` | ↑ | 长上下文能力 |
| `ctx_len` / `kv_pool_mtokens` | 上下文上限 / KV 池容量 | ↑ | 取自服务日志 |
| `weights_gib` | 权重显存占用 | ↓ | 部署成本 |

**判定规则**：新方案要「更好」，需在某一维度显著优势（效果相对提升 ≥ 20%、速度快 ≥ 2× 或覆盖新场景），
且其他维度不回退 > 10%，并在 `qa72` 与 `serving_load` 上都成立。完整定义见 [io_contract.md](io_contract.md) 与 [../AGENTS.md](../AGENTS.md) §6。

## 5 流水线与统一对象

```
data/raw/qa_set.jsonl (qa72)
   │
   ├─► qa.py   ── 逐题流式调用 ──► 规则判分 ──► docs/metrics/raw/quality.json
   ├─► perf.py ── 并发梯度 + 长上下文 ──────► docs/metrics/raw/perf.json
   │
   └─► summary.py ── 统一 MethodResult ──► methods/<method>/outputs/metrics.json
                                        └► methods/<method>/results/metrics.json
                                        └► docs/metrics/raw/summary.json
       report.py  ──► REPORT.md（完整数据表） + docs/figures/{quality,throughput,ttft}.png
```

所有方案统一转换为 `MethodResult`（见 `src/sota_real_llm_local_best/types.py`），再用同一套指标函数与渲染。

## 6 目录结构

```
sota_real_llm_local_best/
├── README.md  REPORT.md  AGENTS.md  CITATION.cff  LICENSE
├── methods/<name>/           # 每个方案一个自包含文件夹：method.json + adapter.py + README.md + paper/ + results/ + data/ + outputs/ + weights/
├── docs/
│   ├── overview.md           # 本页
│   ├── io_contract.md        # 输入 / 输出 / 指标契约
│   ├── appendix/             # 落选 / 未实测方案说明（方案本体仍在 methods/<name>/）
│   ├── upstream/             # 上游模型卡与许可
│   ├── figures/              # 三张共享图 + INDEX.md
│   ├── metrics/raw/          # quality.json / perf.json / summary.json
│   └── papers/               # 背景论文
├── data/raw/  data/processed/
├── src/sota_real_llm_local_best/  # 公共代码（registry / paths / types / qa / perf / summary / report / cli）
├── tests/
├── scripts/
└── outputs/  weights/  third_party/   # 共享缓存 / 权重 / 第三方源码（不入库）
```

## 7 复现

```bash
uv sync --extra dev
python scripts/fetch_data.py --check         # 题库 sha256 校验
python scripts/build_dataset.py              # 可选：生成 data/processed/qa72.jsonl
# 起两个服务：10005（Qwen3.8-27B-FP8）/ 10006（Qwen4-35B-A3B-FP8）
uv run sota-real-llm-local-best run all      # 问答 + 压测 + 汇总 + 报告
PYTHONPATH=src uv run pytest tests -q
python scripts/make_figures.py
```

## 8 相关文档

| 想了解 | 读这份 |
|---|---|
| 当前哪个方案更好 | [../README.md](../README.md) |
| 逐题明细 / 全并发档数据 | [../REPORT.md](../REPORT.md) |
| 输入 / 输出 / 指标字段 | [io_contract.md](io_contract.md) |
| 某个模型的做法、实测、局限 | [../methods/](../methods/) |
| 落选 / 未实测方案 | [appendix/](appendix/) |
| 上游模型卡与许可 | [upstream/](upstream/) |
| 怎么继续找更好的方案 | [../AGENTS.md](../AGENTS.md) |

## 9 许可

- 代码：Apache-2.0（见 [../LICENSE](../LICENSE)）。
- 模型权重：由模型提供方授权，本仓库不收录权重；商用前需自行确认许可（见 [upstream/](upstream/) 与各方案 `methods/<name>/paper/`）。
- 题库：本项目自建，可自由改写与再分发。
