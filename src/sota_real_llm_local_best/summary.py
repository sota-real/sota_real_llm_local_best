"""把「原始运行结果」转成统一的 MethodResult，并落盘汇总指标。

- 每个方案（模型）在两个数据集上各产出一条 ``MethodResult``：
  ``qa72``（问答效果）与 ``serving_load``（吞吐 / 延迟 / 长上下文）；
- ``outputs/<method>/metrics.json`` 为运行产物（不入库）；
- ``docs/methods/<method>/results/metrics.json`` 为归档证据（入库）；
- ``docs/metrics/raw/summary.json`` 为跨方案汇总。
"""

from __future__ import annotations

import json
from pathlib import Path

from . import __version__
from .methods import MODULES
from .paths import methods_dir, metrics_dir, outputs_dir
from .types import MethodResult

DATASET_QA = "qa72"
DATASET_PERF = "serving_load"


def _quality_row(quality: list[dict], model: str, mode: str) -> dict:
    for row in quality:
        if row["model"] == model and row["mode"] == mode:
            return row
    raise KeyError(f"quality.json 缺少 {model} / {mode}")


def _throughput_row(perf: dict, model: str, mode: str, concurrency: int) -> dict:
    for row in perf["throughput"]:
        if (row["model"], row["mode"], row["concurrency"]) == (model, mode, concurrency):
            return row
    raise KeyError(f"perf.json 缺少 {model} / {mode} / conc={concurrency}")


def _long_context_row(perf: dict, model: str, target_tokens: int) -> dict:
    for row in perf["long_context"]:
        if (row["model"], row["target_tokens"]) == (model, target_tokens):
            return row
    raise KeyError(f"perf.json 缺少 {model} / target={target_tokens}")


def build_results(quality: list[dict], perf: dict) -> list[MethodResult]:
    """两条原始结果 → 每个方案两条 ``MethodResult``。"""
    results: list[MethodResult] = []
    for module in MODULES:
        spec = module.SPEC
        q_off = _quality_row(quality, spec.name, "非思考")
        q_on = _quality_row(quality, spec.name, "思考")
        t1 = _throughput_row(perf, spec.name, "非思考", 1)
        t32 = _throughput_row(perf, spec.name, "非思考", 32)
        lc = _long_context_row(perf, spec.name, 32000)

        results.append(
            MethodResult(
                method=module.NAME,
                dataset=DATASET_QA,
                metrics={
                    "accuracy_non_thinking": round(q_off["accuracy"], 4),
                    "accuracy_thinking": round(q_on["accuracy"], 4),
                    "avg_latency_s_non_thinking": q_off["avg_latency"],
                    "avg_latency_s_thinking": q_on["avg_latency"],
                    "avg_completion_tokens_non_thinking": q_off["avg_completion_tokens"],
                    "avg_completion_tokens_thinking": q_on["avg_completion_tokens"],
                    "avg_reasoning_tokens_thinking": q_on["avg_reasoning_tokens"],
                    "n_questions": q_off["n"],
                },
                artifacts={"chart": "docs/figures/quality.png", "detail": "REPORT.md"},
                notes="端到端单题耗时（思考模式的 completion_tokens 含推理 token）；规则判分，只看最终答案",
            )
        )
        results.append(
            MethodResult(
                method=module.NAME,
                dataset=DATASET_PERF,
                metrics={
                    "output_tokens_per_s_conc1": t1["output_tokens_per_s"],
                    "output_tokens_per_s_conc32": t32["output_tokens_per_s"],
                    "req_per_s_conc32": t32["req_per_s"],
                    "ttft_p95_s_conc32": t32["ttft_p95"],
                    "tpot_ms_conc32": t32["tpot_ms"],
                    "prefill_tokens_per_s_32k": lc["prefill_tokens_per_s"],
                    "ttft_s_32k": lc["ttft_s"],
                    "weights_gib": spec.weights_gb,
                    "kv_pool_mtokens": round(spec.kv_tokens / 1e6, 2),
                    "ctx_len": spec.ctx_len,
                },
                artifacts={"throughput": "docs/figures/throughput.png", "ttft": "docs/figures/ttft.png"},
                notes="固定 256 输出 tokens、非思考模式；prefill 用 ~20k prompt；权重 / KV 取自服务日志",
            )
        )
    return results


def _write_json(path: Path, payload: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def write_results(results: list[MethodResult]) -> list[Path]:
    """按方案归档：outputs/<method>/metrics.json + docs/methods/<method>/results/metrics.json。"""
    grouped: dict[str, dict[str, dict]] = {}
    for result in results:
        grouped.setdefault(result.method, {})[result.dataset] = result.to_dict()

    written: list[Path] = []
    for method, payload in grouped.items():
        written.append(_write_json(outputs_dir() / method / "metrics.json", payload))
        written.append(_write_json(methods_dir() / method / "results" / "metrics.json", payload))
    return written


def collect_metrics(outputs: Path | None = None) -> dict:
    """汇总 outputs/<method>/metrics.json；缺失的文件跳过。"""
    root = outputs or outputs_dir()
    methods: dict[str, object] = {}
    if root.is_dir():
        for child in sorted(root.iterdir()):
            metrics_file = child / "metrics.json"
            if child.is_dir() and metrics_file.is_file():
                methods[child.name] = json.loads(metrics_file.read_text(encoding="utf-8"))
    return {"version": __version__, "methods": methods}


def write_summary(outputs: Path | None = None) -> Path:
    return _write_json(metrics_dir() / "summary.json", collect_metrics(outputs))
