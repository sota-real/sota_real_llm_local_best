# AGENTS.md — 维护手册（给下一次接手这个项目的 AI）

> **系列**：`sota_real` 系列的 **`llm_local_best`** 方向。
>
> **这个项目是什么**：`sota_real_llm_local_best` 是「**本地部署大模型服务（vLLM + OpenAI 兼容接口）的效果与吞吐选型**」的长期实验台。
> 它不绑定任何模型，目标是在**固定题库 + 固定压测参数 + 同一台机器**上，持续维护「当前时间点各维度最优」的结论：
> 问答效果、吞吐、延迟、长上下文、部署成本。
>
> **你的任务**：找到比现有基线更好的方案 → 在同一套题库与压测口径下实测 → 更新根 README 的榜单与单方案报告。
> 不做「论文数字搬运」，不写「未验证的更好」。

---

## 1 铁律

1. **所有数字必须来自本机同口径运行**：题库固定为 `data/raw/qa_set.jsonl`，压测参数固定为
   `perf.py` 里的 `CONCURRENCY_LEVELS` / `REQUESTS_PER_LEVEL` / `MAX_TOKENS`，不引用论文或博客指标。
2. **跑不通就写「未实测」**，并写清卡在哪（权重 / 显存 / 端口 / 依赖 / 网络）。不允许编造，也不允许换题库代跑后混进同一张表。
3. **计时与判分口径写清楚**：TTFT 是否含思考 token、TPOT 怎么算、思考模式 `max_tokens` 是多少、截断判错还是判对。
4. **比较前必须先对齐**：所有方案先转成 `MethodResult`（见 `src/sota_real_llm_local_best/types.py`），
   用 `metrics/` 里同一套函数计算；指标键名按 `docs/io_contract.md` §5。
5. **不破坏已验证结论**：改代码后跑 `pytest tests -q` 与 `report`，确认历史数字没漂；历史文档只修链接，不改结论。
6. **数据合规**：题库自建、无保密内容；`data/raw/SOURCES.json` 记录 sha256 与许可。
   权重、`.env`、服务凭证不得入库。
7. **不擅自改动** `docs/metrics/raw/*.json` 里的历史证据；需要替换时在根 README §8 变更记录写一行。

---

## 2 项目地图

| 路径 | 职责 |
|---|---|
| `README.md` | **汇总报告（主文档）**：结论、按维度榜单、带图对比 |
| `REPORT.md` | **自动生成**的完整数据表（逐题明细、全并发档），由 `report` 写出，不要手改 |
| `docs/overview.md` | **项目概况**：目标 / 任务定义 / 数据 / 评测口径 / 复现 / 目录结构 |
| `docs/io_contract.md` | **契约**：请求 / 输出 / 产物路径 / 指标字段 |
| `docs/methods/<name>/` | 每个方案一个文件夹：`README.md` + `paper/` + `results/` + `data/` |
| `docs/appendix/` | 落选 / 未实测方案（结构同上） |
| `docs/upstream/` | 上游模型卡 / 许可证 / 权重来源 |
| `docs/figures/` | 共享图（`quality` / `throughput` / `ttft`），`INDEX.md` 由脚本生成 |
| `docs/metrics/raw/` | 原始运行结果 `quality.json` / `perf.json` + 汇总 `summary.json`（证据） |
| `src/.../paths.py` | 统一路径与环境变量 |
| `src/.../types.py` | `MethodResult`：所有方案的统一出口 |
| `src/.../methods/<name>.py` | 方案清单：每个模型的部署参数 `SPEC` |
| `src/.../metrics/` | 共用指标函数（`mean` / `pct` / `ratio`） |
| `src/.../qa.py` `perf.py` | 问答评测 / 压测的执行器（对 `MODELS` 逐个跑） |
| `src/.../summary.py` | 原始结果 → `MethodResult` → `outputs/` 与 `docs/` 归档 |
| `src/.../report.py` | 渲染 `REPORT.md` 与三张图 |
| `src/.../cli/main.py` | `sota-real-llm-local-best {info,run,report}` |
| `scripts/fetch_data.py` | 按 `SOURCES.json` 校验 / 下载数据 |
| `scripts/build_dataset.py` | raw → processed（`normalize()` 里做字段校验与转换） |
| `scripts/make_figures.py` | 图件索引 + 链接自检 |
| `data/raw/` `data/processed/` | 原始题库 / 统一格式 |
| `outputs/` `weights/` `third_party/` | 运行产物 / 权重 / 第三方源码（均不入库） |

---

## 3 五步工作流

### 第 1 步：数据

1. 题库改动只允许「加题 / 修错答案」，改动后必须重跑**全部方案**，否则新旧数字不可比；
2. 新增字段时同步改 `scripts/build_dataset.py::normalize()` 与 `docs/io_contract.md`；
3. 改完 `python scripts/fetch_data.py --check` 更新 sha256，再 `python scripts/build_dataset.py`。

### 第 2 步：方案

1. 在 `src/.../methods/<name>.py` 写 `SPEC`（服务名 / 端口 / 卡号 / 权重 / KV 池 / 上下文上限 / 部署要点），
   在 `methods/__init__.py` 的 `MODULES` 登记；
2. 起服务，确认 `http://127.0.0.1:<port>/v1/models` 可用；
3. 产物写 `outputs/<method>/`，复现命令写进该方案 `docs/methods/<name>/README.md`；
4. 两种模式（思考 / 非思考）都必须测，缺一不能进榜。

### 第 3 步：指标

1. 所有方案用**同一套指标函数**（`src/.../metrics/`）与同一套压测参数（`perf.py`）；
2. 至少报：问答准确率（两种模式）、单请求吞吐、并发 32 吞吐、TPOT、TTFT p95、20k prefill、上下文上限、权重占用；
3. 原始结果写 `docs/metrics/raw/{quality,perf}.json`，统一指标写 `outputs/<method>/metrics.json`，
   并归档到 `docs/methods/<name>/results/metrics.json`；
4. 跑 `run all` 或 `report` 生成 `docs/metrics/raw/summary.json`。

### 第 4 步：图

1. 共享图放 `docs/figures/`，当前固定三张：`quality.png`（正确率）、`throughput.png`（吞吐 vs 并发）、`ttft.png`（TTFT p95 vs 并发）；
2. 图里的方案顺序、配色在所有图里保持一致（先 Qwen3.8 后 Qwen4，思考模式用虚线）；
3. 跑 `python scripts/make_figures.py` 生成索引并检查链接。

### 第 5 步：报告

1. 根 `README.md` = 汇总报告：结论、按维度榜单、数据、方案、带图对比、复现；
2. `docs/overview.md` = 项目概况，README 顶部链接过去；
3. 每个方案 `docs/methods/<name>/README.md` 写：定位 / 方法（部署参数）/ 实测 / 优缺点 / 适用 / 复现 / 已知问题；
4. 更新 `docs/README.md` 索引；`REPORT.md` 由 `report` 自动覆盖，不要手写。

---

## 4 目录与命名契约

### 4.1 方案文件夹（强制）

```
docs/methods/<name>/
├── README.md     # 定位 / 部署 / 实测 / 优缺点 / 适用 / 复现 / 已知问题
├── paper/        # 模型卡 / 论文 / 权重来源与许可
├── results/      # metrics.json + README（关键数字 / 图链接）
└── data/         # README（输入题库 + 输出产物路径）
```

- 进榜方案：`docs/methods/<name>/`（目录名用 `snake_case`，如 `qwen3_8_27b_fp8`）；
- 落选 / 未实测：`docs/appendix/methods/<name>/`（结构相同）。

### 4.2 数据集与产物命名

| 名称 | 含义 |
|---|---|
| `qa72` | 72 题固定问答集（`data/raw/qa_set.jsonl`） |
| `serving_load` | 压测集：并发梯度 + 长上下文 prefill |
| `quality.png` / `throughput.png` / `ttft.png` | 三张共享图 |

### 4.3 指标命名

- `snake_case` + 单位后缀：`accuracy_thinking`、`output_tokens_per_s_conc32`、`ttft_p95_s_conc32`、`tpot_ms_conc32`；
- 方向（越大越好 / 越小越好）、含义写进 `docs/io_contract.md` §5，不要靠猜。

---

## 5 接入一个新方案的 checklist

- [ ] 读模型卡 / 官方 README，确认输入输出、上下文上限、许可、权重来源；
- [ ] 写 `src/.../methods/<name>.py::SPEC` 并在 `MODULES` 登记；
- [ ] 起服务（独立端口），确认 `/v1/models` 与流式返回可用；
- [ ] 在题库与压测参数不变的前提下跑 `run all`；
- [ ] 建 `docs/methods/<name>/` 四件套，`results/metrics.json` 归档；
- [ ] 更新根 `README.md` 榜单（进前二才进榜）；
- [ ] 更新 `docs/README.md`；
- [ ] `pytest tests -q` 全绿、`python scripts/make_figures.py` 无 broken link。

---

## 6 评测契约（判定「更好」的唯一标准）

每次实验必须报全：

| 维度 | 指标 | 备注 |
|---|---|---|
| 效果 | `accuracy_non_thinking` + `accuracy_thinking` | 禁止只挑一种模式 |
| 吞吐 | 单请求 / 并发 32 的 `output_tokens_per_s` | 说明并发档与每档请求数 |
| 延迟 | `tpot_ms`、`ttft_p95_s`、单题端到端 | 注明是否含思考 token |
| 上下文 | 20k prefill tok/s、`ctx_len`、KV 池 | 长上下文必须单测 |
| 资源 | `weights_gib`、并发上限 | 单卡能否装下必须写 |
| 失败模式 | 哪题答错 / 哪档并发超时 | 写具体题号或并发档 |
| 许可 | 模型许可 + 数据许可 | 商用限制必须写 |

**判定规则**：新方案要「更好」，必须满足

1. 至少一个维度**显著优势**（效果相对提升 ≥ 20%、速度快 ≥ 2×，或覆盖了此前不支持的场景如更长上下文）；
2. 其他维度**不回退 > 10%**；
3. 在全部固定数据集（`qa72` + `serving_load`）上都成立。

不满足的方案只能写进 `docs/appendix/`，不能进 README §1 榜单。

---

## 7 常见坑

| 坑 | 说明 |
|---|---|
| 只报吞吐或只报效果 | 吞吐高 1.6x 但难题全错，不能叫「更好」；必须两模式 × 两维度都报 |
| 思考模式的 256 token 吞吐当效果 | 固定 256 tokens 时思考 token 占满，吞吐高≠答对；效果看 `qa72`，成本看单题端到端 |
| 思考模式截断 | `max_tokens=1536` 超了就直接判错，两模型必须一致 |
| 部署不统一 | 两服务 KV 池 / `max-num-seqs` 各自最优，吞吐绝对值只用于同机对比 |
| 样本量误读 | 72 题的标准误约 5.9 pt，差 2–3 pt 属于噪声 |
| 换题库后混表 | 题库改动必须全量重跑，旧数字标日期或移到附录 |
| 图断链 | 移动文档后跑 `scripts/make_figures.py` 自检 |
| 手改 REPORT.md | 它每次 `report` 都会被覆盖；要改格式改 `report.py` |

---

## 8 交付物 checklist（一轮实验结束）

- [ ] `README.md`：结论、按维度榜单、数据、方案、带图对比、复现、变更记录
- [ ] `REPORT.md` 由 `report` 生成，与 README 数字一致
- [ ] `docs/overview.md` / `docs/io_contract.md` 与实际代码一致
- [ ] `docs/methods/<name>/` 四件套齐全，`results/metrics.json` 与 `outputs/<name>/metrics.json` 同源
- [ ] `docs/metrics/raw/{quality,perf,summary}.json` 为原始证据
- [ ] `docs/figures/` 三张图齐全且 README 已引用
- [ ] `pytest tests -q` 全绿；`python scripts/make_figures.py` 无 broken link
- [ ] 没有权重、大文件、服务凭证进入仓库
