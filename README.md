# sota_real_llm_local_best — 本地部署 LLM 服务选型：Qwen3.8-27B-FP8 vs Qwen4-35B-A3B-FP8

> 实测日期 2026-12-15 · 两张 RTX PRO 6000 Blackwell（97.9 GiB）各跑一个单实例
> （卡1 → Qwen3.8-27B-FP8 :10005，卡3 → Qwen4-35B-A3B-FP8 :10006）· OpenAI 兼容流式接口，temperature=0
>
> 项目概况：[docs/overview.md](docs/overview.md) ｜ 维护手册：[AGENTS.md](AGENTS.md) ｜
> 逐题明细与完整数据表：[REPORT.md](REPORT.md) ｜ 输入输出与指标契约：[docs/io_contract.md](docs/io_contract.md)

本仓库是「**本地部署大模型服务**」的长期评测台：固定题库 + 固定压测参数，同机同口径实测，
按维度（效果 / 吞吐 / 延迟 / 上下文 / 部署成本）维护「当前时间点最优」的选型结论。

---

## 0 结论

1. **吞吐**：并发 32、非思考模式，Qwen4-35B-A3B-FP8 **1634.8 tok/s** vs Qwen3.8-27B-FP8 995.6 tok/s（**1.64x**）；
   单请求 171.4 vs 81.1 tok/s（**2.11x**）。
2. **思考模式的解码代价≈0**：固定 256 输出 tokens 时 TPOT 基本不变，
   思考模式吞吐甚至略高（1802.2 / 1048.9 tok/s）；真实成本是「多生成推理 token」，
   单题端到端耗时变成 **2.95x**（Qwen4）/ **11.24x**（Qwen3.8）。
3. **延迟**：非思考 TPOT Qwen4 **8.6 ms** / Qwen3.8 14.4 ms；思考模式 8.1 ms / 14.4 ms。
4. **长上下文**：~20k prompt prefill Qwen4 **25470 tok/s** vs Qwen3.8 8771 tok/s（**2.90x**）；
   上下文上限 1048576 vs 262144 tokens，KV 池 3.81M vs 1.54M tokens。
5. **问答效果（72 题）**：非思考 **93.1%** vs 90.3%，思考 **100.0%** vs 98.6%；
   思考增益 +6.9 pt / +8.3 pt。
6. **选型建议**：默认「非思考 + Qwen4-35B-A3B-FP8」——吞吐、延迟、上下文、效果四项全占优，
   代价是权重更大（39.0 vs 29.11 GiB）；难题、多步算术 / 逻辑推理场景开思考，
   能在非思考算错的题上补回来，但端到端耗时翻数倍。

> 样本量提醒：72 题的单比例标准误约 5.9 个百分点，95% 置信区间约 ±12 点。
> 两模型的问答正确率差距在这条噪声带内，只能算「接近」；吞吐 / 延迟 / 上下文差异远大于噪声。

---

## 1 按维度榜单

| 维度 | 指标 | 第一 | 第二 | 口径 |
|---|---|---|---|---|
| 问答效果 | `accuracy_thinking` | **Qwen4 100.0% (72/72)** | Qwen3.8 98.6% (71/72) | 72 题，规则判分，max_tokens=1536 |
| 问答效果 | `accuracy_non_thinking` | **Qwen4 93.1% (67/72)** | Qwen3.8 90.3% (65/72) | 72 题，规则判分，max_tokens=256 |
| 吞吐 | `output_tokens_per_s_conc32` | **Qwen4 1634.8** | Qwen3.8 995.6 | 非思考，并发 32，固定 256 输出 tokens |
| 吞吐 | `output_tokens_per_s_conc1` | **Qwen4 171.4** | Qwen3.8 81.1 | 非思考，单请求 |
| 延迟 | `tpot_ms_conc32` ↓ | **Qwen4 8.6 ms** | Qwen3.8 14.4 ms | 非思考，`(端到端-TTFT)/(输出tokens-1)` |
| 延迟 | `ttft_p95_s_conc32` ↓ | **Qwen4 1.588 s** | Qwen3.8 1.761 s | 非思考，并发 32 |
| 单题延迟 | `avg_latency_s_non_thinking` ↓ | **Qwen4 0.103 s** | Qwen3.8 0.107 s | 端到端（含思考 token） |
| 长上下文 | `prefill_tokens_per_s_32k` | **Qwen4 25470** | Qwen3.8 8771 | ~20k prompt，TTFT 计 prefill |
| 上下文容量 | `ctx_len` | **Qwen4 1048576** | Qwen3.8 262144 | 服务 `max-model-len` |
| KV 池 | `kv_pool_mtokens` | **Qwen4 3.81M** | Qwen3.8 1.54M | 服务日志实测 |
| 部署成本 | `weights_gib` ↓ | **Qwen3.8 29.11 GiB** | Qwen4 39.0 GiB | 权重显存占用，取自服务日志 |

判定「更好」的规则（显著优势 / 不回退 / 全数据集成立）见 [AGENTS.md](AGENTS.md) §6。

---

## 2 数据

| 数据集 | 规模 | 内容 | 来源 / 许可 |
|---|---|---|---|
| `qa72` | 72 题 | 数学推理 20 / 逻辑推理 18 / 代码语义 14 / 事实细节 12 / 指令遵循 8 | 本项目自建（[data/raw/qa_set.jsonl](data/raw/qa_set.jsonl)），随仓库分发 |
| `serving_load` | 并发 1/4/8/16/32 × 2 模式 + 2 档长上下文 | 固定压测 prompt（说明 vLLM 为何比 transformers 快）与设备维护文档填充 | 压测 prompt 写在代码里，无外部数据 |

- 题库字段：`id / category / question / answers / mode`（`mode`：`number` 54 题、`contains` 18 题；
  未标注时按精确匹配判分）。
- 校验：`python scripts/fetch_data.py --check`（sha256 记录在 [data/raw/SOURCES.json](data/raw/SOURCES.json)）。
- 数据无保密内容；不含模型权重与运行产物。

---

## 3 方案

| 方案 | 部署卡 | 端口 | 权重 | KV 池 | 上下文上限 | 报告 |
|---|---|---|---|---|---|---|
| `qwen3_8_27b_fp8`（Qwen3.8-27B-FP8） | 卡1 | 10005 | 29.11 GiB | 1.54M tokens | 262144 | [methods/qwen3_8_27b_fp8/](methods/qwen3_8_27b_fp8/README.md) |
| `qwen4_35b_a3b_fp8`（Qwen4-35B-A3B-FP8） | 卡3 | 10006 | 39.0 GiB | 3.81M tokens | 1048576 | [methods/qwen4_35b_a3b_fp8/](methods/qwen4_35b_a3b_fp8/README.md) |

- 两者都是 FP8 量化、KV FP8、`max-num-seqs 16`；Qwen4 是 MoE（35B 总参 / 3B 激活）+ 20B ngram 嵌入（CPU）+ 1 层 MTP，
  Qwen3.8 是 dense 27B + MTP。
- 两种服务各自按自己的 compose 取最优部署，**没有**统一 KV 池 / 并发上限，因此吞吐只能同机对比，不能外推。
- 落选 / 未实测方案见 [docs/appendix/](docs/appendix/README.md)（当前为空）。

---

## 4 带图对比

问答效果（模型 × 模式）——思考模式把两模型都推到 98.6% 以上，Qwen4 达到 72/72：

![问答正确率](docs/figures/quality.png)

输出吞吐随并发变化——Qwen4 在全部并发档领先，两模型都在并发 16 附近饱和：

![输出吞吐 vs 并发](docs/figures/throughput.png)

首 token 延迟（p95）随并发变化——并发 ≤16 时都在 0.35s 内，并发 32 时排队导致明显抬升：

![TTFT p95 vs 并发](docs/figures/ttft.png)

---

## 5 复现

```bash
# 0) 环境
uv sync --extra dev

# 1) 数据：题库自建、随仓库分发；校验完整性（可选：生成 processed/qa72.jsonl）
python scripts/fetch_data.py --check
python scripts/build_dataset.py

# 2) 起服务：两个模型各占一张卡，OpenAI 兼容端口 10005 / 10006
uv run sota-real-llm-local-best info      # 确认端口与题库路径

# 3) 跑评测：问答 → 压测 → 汇总指标 + 图表 + REPORT.md
uv run sota-real-llm-local-best run all

#    分步执行时
uv run sota-real-llm-local-best run quality   # → docs/metrics/raw/quality.json
uv run sota-real-llm-local-best run perf      # → docs/metrics/raw/perf.json
uv run sota-real-llm-local-best report        # → methods/*/outputs/metrics.json + results 归档 + summary.json + REPORT.md

# 4) 自检（不改数字，只查结构与链接）
PYTHONPATH=src uv run pytest tests -q
python scripts/make_figures.py
```

---

## 6 目录结构

```
sota_real_llm_local_best/
├── README.md                 # 本页：汇总报告（结论 / 榜单 / 带图对比 / 复现）
├── REPORT.md                 # 自动生成的完整数据表（逐题明细、全并发档）
├── AGENTS.md                 # AI 接手手册：铁律 / 目录契约 / 接入流程 / 评测契约
├── methods/<name>/           # 每个方案一个自包含文件夹：method.json + adapter.py + README.md + paper/ + results/ + data/ + outputs/ + weights/
├── docs/
│   ├── overview.md           # 项目概况
│   ├── io_contract.md        # 输入 / 输出 / 指标字段契约
│   ├── appendix/             # 落选 / 未实测方案说明（方案本体仍在 methods/<name>/）
│   ├── upstream/             # 上游资料与许可
│   ├── figures/              # 共享图 + INDEX.md
│   ├── metrics/raw/          # 原始运行结果 + summary.json（证据）
│   └── papers/               # 背景论文
├── data/raw/                 # 题库 + SOURCES.json（sha256 / 许可）
├── data/processed/           # 统一格式 + MANIFEST.json（由脚本生成）
├── src/sota_real_llm_local_best/  # 公共代码：paths / registry / types / metrics / common / qa / perf / summary / report / cli
├── scripts/                  # fetch_data / build_dataset / make_figures
├── tests/
└── outputs/  weights/        # 跨方案共享缓存 / 共享权重根（不入库）
```

---

## 7 口径说明

- TTFT：流式首个 token（思考内容或正文任一）的耗时；TPOT：`(端到端 - TTFT) / (输出 tokens - 1)`。
- 输出 / 思考 tokens 取自服务端 usage；思考模式的 `completion_tokens` 含推理 token。
- 非思考 `max_tokens=256`；思考 `max_tokens=1536`，两模型一致，超长截断即判错。
- 问答为规则判分（整数答案容差 0.5、非整数 1%、关键词包含、精确匹配），只看最终答案文本。
- 吞吐表每档请求数 8/16/24/32/64，样本有限：趋势可信，绝对值仅用于同机对比。
- 完整说明见 [REPORT.md](REPORT.md) §7 与 [docs/io_contract.md](docs/io_contract.md) §5。

---

## 8 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-15 | 首次实测（2 模型 × 2 模式，72 题 + 5 档并发 + 2 档长上下文） |
| 2026-12-15 | 项目按 `sota_real_template` 重组：README 汇总报告、AGENTS 手册、docs/methods 四件套、统一 MethodResult 与 CLI |
| 2026-12-18 | 目录重构为 `methods/<name>/` 自包含方案目录（`method.json` + `adapter.py` + 文档 + 结果 + 产物），新增 `registry.py` 自动发现；历史数字与结论不变 |
