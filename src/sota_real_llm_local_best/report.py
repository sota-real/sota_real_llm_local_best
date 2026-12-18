"""把压测结果渲染成 Markdown 报告（根 REPORT.md）+ 图表（docs/figures/）。"""

from datetime import datetime
from pathlib import Path

from .metrics import ratio as _ratio
from .paths import figures_dir, report_path
from .registry import list_specs


def _md_table(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def _setup_font() -> None:
    """优先用系统中文字体，避免图表中文变方框。"""
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import font_manager, rcParams

    for name in ("Noto Sans CJK SC", "Noto Serif CJK SC", "AR PL UMing TW"):
        if any(f.name == name for f in font_manager.fontManager.ttflist):
            rcParams["font.sans-serif"] = [name]
            break
    rcParams["axes.unicode_minus"] = False


def _key(model: str, mode: str) -> tuple[str, str]:
    return (model, mode)


def _charts(fig_dir: Path, quality: list[dict], perf: dict) -> dict[str, str]:
    """生成图表到 docs/figures/（matplotlib 缺失时跳过，不影响报告主体）。"""
    try:
        _setup_font()
        import matplotlib.pyplot as plt
    except Exception:  # noqa: BLE001
        return {}

    fig_dir.mkdir(parents=True, exist_ok=True)
    combos = [(q["model"], q["mode"]) for q in quality]
    files: dict[str, str] = {}

    # 1) 输出吞吐随并发变化（模型 × 模式）
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for model, mode in combos:
        rows = [r for r in perf["throughput"] if (r["model"], r["mode"]) == (model, mode)]
        ax.plot(
            [r["concurrency"] for r in rows],
            [r["output_tokens_per_s"] for r in rows],
            marker="o",
            label=f"{model}（{mode}）",
            linestyle="--" if mode == "思考" else "-",
        )
    ax.set_xlabel("并发数")
    ax.set_ylabel("输出吞吐 (tokens/s)")
    ax.set_title("输出吞吐 vs 并发")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(fig_dir / "throughput.png", dpi=130)
    plt.close(fig)
    files["throughput"] = "docs/figures/throughput.png"

    # 2) TTFT p95 随并发变化
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for model, mode in combos:
        rows = [r for r in perf["throughput"] if (r["model"], r["mode"]) == (model, mode)]
        ax.plot(
            [r["concurrency"] for r in rows],
            [r["ttft_p95"] for r in rows],
            marker="s",
            label=f"{model}（{mode}）",
            linestyle="--" if mode == "思考" else "-",
        )
    ax.set_xlabel("并发数")
    ax.set_ylabel("TTFT p95 (s)")
    ax.set_title("首 token 延迟 vs 并发")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(fig_dir / "ttft.png", dpi=130)
    plt.close(fig)
    files["ttft"] = "docs/figures/ttft.png"

    # 3) 问答正确率（模型 × 模式）
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    labels = [f"{q['model'].replace('-FP8', '')}\n{q['mode']}" for q in quality]
    vals = [q["accuracy"] * 100 for q in quality]
    colors = ["#4C78A8", "#4C78A8", "#F58518", "#F58518"][: len(vals)]
    ax.bar(labels, vals, color=colors)
    ax.set_ylabel("正确率 (%)")
    ax.set_ylim(0, 108)
    ax.set_title("问答效果（思考 vs 非思考）")
    for i, v in enumerate(vals):
        ax.text(i, v + 1, f"{v:.1f}%", ha="center", fontsize=9)
    plt.xticks(fontsize=7)
    fig.tight_layout()
    fig.savefig(fig_dir / "quality.png", dpi=130)
    plt.close(fig)
    files["quality"] = "docs/figures/quality.png"
    return files


def build_report(quality: list[dict], perf: dict) -> Path:
    """渲染 REPORT.md（完整数据表）并把图表写到 docs/figures/。"""
    charts = _charts(figures_dir(), quality, perf)
    q = {_key(x["model"], x["mode"]): x for x in quality}
    models = list_specs()
    m0, m1 = models[0].name, models[1].name
    n_questions = quality[0]["n"]

    def thr(model: str, mode: str) -> list[dict]:
        return [r for r in perf["throughput"] if (r["model"], r["mode"]) == (model, mode)]

    def lc(model: str) -> list[dict]:
        return [r for r in perf["long_context"] if r["model"] == model]

    deploy = _md_table(
        ["模型", "部署卡", "权重", "KV 池", "上下文上限", "部署要点"],
        [
            [
                m.name,
                m.gpu,
                f"{m.weights_gb} GiB",
                f"{m.kv_tokens/1e6:.2f}M tokens",
                f"{m.ctx_len}",
                m.note,
            ]
            for m in models
        ],
    )

    # 2. 问答效果：模型 × 模式
    q_rows = []
    for model in (m0, m1):
        for mode in ("非思考", "思考"):
            x = q[(model, mode)]
            cats = "、".join(f"{k} {v*100:.0f}%" for k, v in x["by_category"].items())
            q_rows.append(
                [
                    model,
                    mode,
                    f"{x['accuracy']*100:.1f}% ({sum(r['correct'] for r in x['rows'])}/{x['n']})",
                    cats,
                    f"{x['avg_latency']}s",
                    x["avg_completion_tokens"],
                    x["avg_reasoning_tokens"],
                ]
            )
    quality_tbl = _md_table(
        ["模型", "模式", "正确率", "分类正确率", "平均端到端", "平均输出 tokens", "其中思考 tokens"],
        q_rows,
    )

    # 思考模式带来的变化
    delta_rows = []
    for model in (m0, m1):
        a0 = q[(model, "非思考")]
        a1 = q[(model, "思考")]
        delta_rows.append(
            [
                model,
                f"{a0['accuracy']*100:.1f}% → {a1['accuracy']*100:.1f}%",
                f"{(a1['accuracy'] - a0['accuracy'])*100:+.1f} pt",
                f"{a0['avg_latency']}s → {a1['avg_latency']}s",
                _ratio(a1["avg_latency"], a0["avg_latency"]),
                f"{a0['avg_completion_tokens']} → {a1['avg_completion_tokens']}",
            ]
        )
    delta_tbl = _md_table(
        ["模型", "正确率（非思考 → 思考）", "差值", "平均端到端", "耗时倍数", "输出 tokens"],
        delta_rows,
    )

    # 3. 吞吐：模型 × 模式 × 并发
    thr_rows = []
    for model in (m0, m1):
        for mode in ("非思考", "思考"):
            for r in thr(model, mode):
                thr_rows.append(
                    [
                        model,
                        mode,
                        r["concurrency"],
                        r["req_per_s"],
                        r["output_tokens_per_s"],
                        r["ttft_p50"],
                        r["ttft_p95"],
                        r["tpot_ms"],
                        r["avg_reasoning_tokens"],
                        f"{r['success']}/{r['requests']}",
                    ]
                )
    thr_tbl = _md_table(
        [
            "模型",
            "模式",
            "并发",
            "请求/s",
            "输出 tokens/s",
            "TTFT p50",
            "TTFT p95",
            "TPOT(ms)",
            "平均思考 tokens",
            "成功",
        ],
        thr_rows,
    )

    lc_tbl = _md_table(
        [
            "模型",
            "目标长度",
            "实际 prompt tokens",
            "TTFT(s)",
            "Prefill(tok/s)",
            "总耗时(s)",
            "状态",
        ],
        [
            [
                r["model"],
                r["target_tokens"],
                r["prompt_tokens"],
                r["ttft_s"],
                r["prefill_tokens_per_s"],
                r["latency_s"],
                "OK" if r["ok"] else f"失败 {r['error'][:40]}",
            ]
            for model in (m0, m1)
            for r in lc(model)
        ],
    )

    # 5. 逐题明细（非思考 + 思考 四列）
    detail_rows = []
    r00 = {r["id"]: r for r in q[(m0, "非思考")]["rows"]}
    r01 = {r["id"]: r for r in q[(m0, "思考")]["rows"]}
    r10 = {r["id"]: r for r in q[(m1, "非思考")]["rows"]}
    r11 = {r["id"]: r for r in q[(m1, "思考")]["rows"]}

    def cell(row: dict | None) -> str:
        if row is None:
            return "-"
        return f"{'✓' if row['correct'] else '✗'} {row['answer'][:20]}".replace("|", "/")

    for qid in sorted(r00):
        base = r00[qid]
        detail_rows.append(
            [
                qid,
                base["category"],
                base["question"].replace("|", "/")[:30],
                cell(r00.get(qid)),
                cell(r01.get(qid)),
                cell(r10.get(qid)),
                cell(r11.get(qid)),
            ]
        )
    detail_tbl = _md_table(
        ["#", "类别", "问题", f"{m0} 非思考", f"{m0} 思考", f"{m1} 非思考", f"{m1} 思考"],
        detail_rows,
    )

    chart_md = {k: f"![{k}]({v})" for k, v in charts.items()}

    # 关键数字
    q00, q01 = q[(m0, "非思考")], q[(m0, "思考")]
    q10, q11 = q[(m1, "非思考")], q[(m1, "思考")]
    t00, t01 = thr(m0, "非思考"), thr(m0, "思考")
    t10, t11 = thr(m1, "非思考"), thr(m1, "思考")
    lc0, lc1 = lc(m0), lc(m1)
    noise = 100 / (n_questions**0.5)

    def wrong(x: dict) -> str:
        return "、".join(f"#{r['id']}" for r in x["rows"] if not r["correct"]) or "无"

    md = f"""# 卡1 {m0} vs 卡3 {m1}：思考 / 非思考双模式评测

生成时间：{datetime.now():%Y-%m-%d %H:%M}　｜　OpenAI 兼容流式接口，temperature=0，
两模型、两种模式同口径（思考模式用 `chat_template_kwargs.enable_thinking=true`，非思考模式关闭）

## 1. 部署概况

{deploy}

两张 RTX PRO 6000 Blackwell（97.9 GiB）各跑一个单实例，互不干扰。

## 2. 问答效果（{n_questions} 题：数学推理 / 逻辑推理 / 代码语义 / 事实细节 / 指令遵循）

{quality_tbl}

{chart_md.get("quality", "")}

### 2.1 思考模式带来的变化

{delta_tbl}

- 非思考模式的答错题：{m0} {wrong(q00)}；{m1} {wrong(q10)}。
- 思考模式的答错题：{m0} {wrong(q01)}；{m1} {wrong(q11)}。
- {n_questions} 题的单比例标准误约 {noise / 2:.1f} 个百分点，95% 置信区间约 ±{noise:.0f} 点；
  小于该区间的差距只能算"接近"。
- 思考模式输出明显变长（含推理 token），端到端耗时是非思考的
  {_ratio(q01['avg_latency'], q00['avg_latency'])}（{m0}）/ {_ratio(q11['avg_latency'], q10['avg_latency'])}（{m1}）。

## 3. 吞吐与延迟（固定 256 输出 tokens，并发 1/4/8/16/32，两种模式各测一遍）

{thr_tbl}

{chart_md.get("throughput", "")}

{chart_md.get("ttft", "")}

说明：本表固定 256 输出 tokens，思考模式下这 256 个 token 大多消耗在推理上（最后一列是平均思考 token 数），
因此该表测的是"解码吞吐/延迟"，不是"每题完整思考成本"；完整成本见 2.1 的端到端耗时。

## 4. 长上下文 prefill（与思考模式无关）

{lc_tbl}

## 5. 结论

1. **吞吐（并发 32，非思考）**：{m1} {t10[-1]["output_tokens_per_s"]} tok/s vs {m0} {t00[-1]["output_tokens_per_s"]} tok/s，
   {m1} 为 {_ratio(t10[-1]["output_tokens_per_s"], t00[-1]["output_tokens_per_s"])}；
   单请求 {t10[0]["output_tokens_per_s"]} vs {t00[0]["output_tokens_per_s"]} tok/s。
2. **思考模式的解码代价几乎为零**：固定 256 token 时，思考模式吞吐 {m1} {t11[-1]["output_tokens_per_s"]} tok/s（非思考 {t10[-1]["output_tokens_per_s"]}）、
   {m0} {t01[-1]["output_tokens_per_s"]} tok/s（非思考 {t00[-1]["output_tokens_per_s"]}），TPOT 基本不变；
   真实成本是"多生成推理 token"，端到端耗时变成 {_ratio(q11['avg_latency'], q10['avg_latency'])}（{m1}）/ {_ratio(q01['avg_latency'], q00['avg_latency'])}（{m0}）。
3. **延迟**：非思考 TPOT {m1} {t10[-1]["tpot_ms"]}ms / {m0} {t00[-1]["tpot_ms"]}ms；
   思考模式下 TPOT {t11[-1]["tpot_ms"]}ms / {t01[-1]["tpot_ms"]}ms。
4. **长上下文**：20k prompt prefill {m1} {lc1[-1]["prefill_tokens_per_s"]} tok/s，
   {m0} {lc0[-1]["prefill_tokens_per_s"]} tok/s（{_ratio(lc1[-1]["prefill_tokens_per_s"], lc0[-1]["prefill_tokens_per_s"])}）；
   上下文上限 {models[1].ctx_len} vs {models[0].ctx_len} tokens，KV 池 {models[1].kv_tokens/1e6:.2f}M vs {models[0].kv_tokens/1e6:.2f}M。
5. **问答效果**：非思考 {q10['accuracy']*100:.1f}% vs {q00['accuracy']*100:.1f}%，
   思考 {q11['accuracy']*100:.1f}% vs {q01['accuracy']*100:.1f}%；
   思考模式对 {m1} 的增益 {(q11['accuracy'] - q10['accuracy'])*100:+.1f} pt、对 {m0} {(q01['accuracy'] - q00['accuracy'])*100:+.1f} pt。
6. **选型建议**：高并发/短答场景用非思考（{m1} 吞吐约 {_ratio(t10[-1]["output_tokens_per_s"], t00[-1]["output_tokens_per_s"])}）；
   难题、多步算术/逻辑推理场景开思考，两者都能明显补上非思考时的算错，代价是端到端耗时翻数倍。

## 6. 逐题作答明细

{detail_tbl}

## 7. 口径说明

- TTFT：流式首个 token（思考内容或正文任一）的耗时；TPOT：`(端到端 - TTFT) / (输出 tokens - 1)`。
- 输出/思考 tokens 取自服务端 usage（思考模式的 completion_tokens 含推理 token）。
- 非思考模式 `max_tokens=256`；思考模式 `max_tokens=1536`，两模型一致，超长截断即判错。
- 问答判分为规则判分（整数答案容差 0.5、非整数 1%、关键词包含、精确匹配），只看最终答案文本，不看推理过程。
- 吞吐表为各并发档均值，每档请求数 8/16/24/32/64，样本有限，趋势可信、绝对值仅用于同机对比。
- 两个服务的 KV 池、max-num-seqs 按各自 compose 的最优部署设置，未做统一化。
- 复现：`uv run sota-real-llm-local-best run all`（原始数据归档在 `docs/metrics/raw/*.json`）。
"""
    path = report_path()
    path.write_text(md, encoding="utf-8")
    return path
