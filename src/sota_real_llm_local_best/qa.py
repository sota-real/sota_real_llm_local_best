"""问答效果评测：固定题库（data/raw/qa_set.jsonl）+ 可判定的答案抽取，对比各模型正确率。"""

import asyncio
import json
import re
from pathlib import Path

from .common import MODES, ChatResult, chat, make_client
from .metrics import mean
from .paths import qa_set_path
from .registry import list_specs

NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")


def _norm(s: str) -> str:
    """归一化：去空白、标点、大小写，便于匹配。"""
    s = s.lower().strip()
    s = re.sub(r"[\s，。！？、,.!?：:；;\"'`（）()\[\]【】]", "", s)
    # 下标/上标数字归一（H₂O -> h2o）
    subs = str.maketrans("₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹", "01234567890123456789")
    return s.translate(subs)


def judge(answer: str, item: dict) -> bool:
    mode = item["mode"]
    ans = _norm(answer)
    if mode == "number":
        nums = [abs(float(x)) for x in NUM_RE.findall(answer.replace(",", ""))]
        accepts = [abs(float(x)) for x in item["answers"]]
        # 整数答案要求误差 ≤ 0.5（防止 "99999" 混进 "99997"），非整数按 1% 容差
        return any(
            abs(n - a) <= (0.5 if a.is_integer() else max(1e-6, a * 0.01))
            for n in nums
            for a in accepts
        )
    if mode == "contains":
        return any(_norm(a) in ans for a in item["answers"])
    return ans in {_norm(a) for a in item["answers"]}


def load_qa() -> list[dict]:
    with qa_set_path().open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


THINK_MAX_TOKENS = 1536  # 思考模式留足推理空间，超了就算答错（对两模型口径一致）


async def run_one(spec, items: list[dict], thinking: bool) -> dict:
    client = make_client(spec)
    rows = []
    for item in items:
        res: ChatResult = await chat(
            client,
            spec,
            [{"role": "user", "content": item["question"]}],
            max_tokens=THINK_MAX_TOKENS if thinking else item.get("max_tokens", 256),
            thinking=thinking,
        )
        correct = res.ok and judge(res.text, item)
        rows.append(
            {
                "id": item["id"],
                "category": item["category"],
                "question": item["question"],
                "expect": item["answers"],
                "answer": res.text.strip(),
                "reasoning_chars": len(res.reasoning),
                "correct": correct,
                "latency": round(res.latency, 3),
                "ttft": round(res.ttft, 3),
                "completion_tokens": res.completion_tokens,
                "reasoning_tokens": res.reasoning_tokens,
                "error": res.error,
            }
        )
    cats: dict[str, list[bool]] = {}
    for r in rows:
        cats.setdefault(r["category"], []).append(r["correct"])
    return {
        "model": spec.name,
        "mode": "思考" if thinking else "非思考",
        "served_name": spec.served_name,
        "port": spec.port,
        "accuracy": round(mean([1.0 if r["correct"] else 0.0 for r in rows]), 4),
        "n": len(rows),
        "by_category": {k: round(mean([1.0 if x else 0.0 for x in v]), 3) for k, v in cats.items()},
        "avg_latency": round(mean([r["latency"] for r in rows]), 3),
        "avg_ttft": round(mean([r["ttft"] for r in rows]), 3),
        "avg_completion_tokens": round(mean([float(r["completion_tokens"]) for r in rows]), 1),
        "avg_reasoning_tokens": round(mean([float(r["reasoning_tokens"]) for r in rows]), 1),
        "rows": rows,
    }


async def run_quality(out_dir: Path) -> list[dict]:
    items = load_qa()
    results = []
    for spec in list_specs():
        for label, thinking in MODES:
            print(f"[quality] {spec.name} / {label} ...", flush=True)
            results.append(await run_one(spec, items, thinking))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "quality.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return results
