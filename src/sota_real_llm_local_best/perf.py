"""吞吐与延迟压测：固定输出长度下的并发梯度 + 长上下文 prefill。"""

import asyncio
import json
import uuid
from pathlib import Path

from .common import MODES, ChatResult, chat, make_client
from .metrics import mean, pct
from .registry import list_specs

PERF_PROMPT = (
    "你是企业知识库助手。请用中文、分点说明：为什么在生产环境用 vLLM 部署大模型"
    "比直接用 HuggingFace transformers 推理更快？请给出 4 点原因，每点不超过 40 字。"
)
MAX_TOKENS = 256
CONCURRENCY_LEVELS = [1, 4, 8, 16, 32]
REQUESTS_PER_LEVEL = {1: 8, 4: 16, 8: 24, 16: 32, 32: 64}

LONG_CTX_TOKENS = [8000, 32000]
FILLER = (
    "本文档描述某制造企业的设备维护知识库规范：设备编号采用厂区-产线-工位三级编码，"
    "点检周期按设备等级划分为日检、周检、月检与季度检，所有异常需在 24 小时内录入系统并"
    "指派责任人跟踪闭环。历史工单以 JSON 存储，字段包含工单号、设备号、故障码、处理人、"
    "处理时长与备件消耗，便于后续做故障预测与备件计划。"
)


def build_long_prompt(target_tokens: int) -> str:
    """用中文字符数近似 token 数（Qwen 分词约 1 字≈1 token）。"""
    body = FILLER * (target_tokens // len(FILLER) + 1)
    body = body[:target_tokens]
    # 每次换一个随机前缀，避免 prefix caching 命中，测到的是真实 prefill
    nonce = uuid.uuid4().hex
    return (
        f"文档批次号 {nonce}。下面是一份设备维护知识库文档，请阅读后只回答一句话总结它的核心主题。\n\n"
        f"{body}\n\n问题：这份文档的核心主题是什么？请用一句话回答。"
    )


async def _level(spec, concurrency: int, n_requests: int, thinking: bool) -> dict:
    client = make_client(spec)
    sem = asyncio.Semaphore(concurrency)
    results: list[ChatResult] = []

    async def one() -> None:
        async with sem:
            results.append(
                await chat(
                    client,
                    spec,
                    [{"role": "user", "content": PERF_PROMPT}],
                    max_tokens=MAX_TOKENS,
                    thinking=thinking,
                )
            )

    import time

    t0 = time.perf_counter()
    await asyncio.gather(*(one() for _ in range(n_requests)))
    wall = time.perf_counter() - t0

    ok = [r for r in results if r.ok]
    out_tokens = sum(r.completion_tokens for r in ok)
    return {
        "model": spec.name,
        "mode": "思考" if thinking else "非思考",
        "concurrency": concurrency,
        "requests": n_requests,
        "success": len(ok),
        "wall_s": round(wall, 2),
        "req_per_s": round(len(ok) / wall, 2),
        "output_tokens_per_s": round(out_tokens / wall, 1),
        "ttft_p50": round(pct([r.ttft for r in ok], 0.5), 3),
        "ttft_p95": round(pct([r.ttft for r in ok], 0.95), 3),
        "latency_p50": round(pct([r.latency for r in ok], 0.5), 3),
        "latency_p95": round(pct([r.latency for r in ok], 0.95), 3),
        "tpot_ms": round(
            mean(
                [
                    (r.latency - r.ttft) / max(r.completion_tokens - 1, 1) * 1000
                    for r in ok
                ]
            ),
            1,
        ),
        "avg_completion_tokens": round(mean([float(r.completion_tokens) for r in ok]), 1),
        "avg_reasoning_tokens": round(mean([float(r.reasoning_tokens) for r in ok]), 1),
        "errors": [r.error for r in results if not r.ok][:3],
    }


async def _long_context(spec, target_tokens: int) -> dict:
    client = make_client(spec)
    prompt = build_long_prompt(target_tokens)
    res = await chat(
        client,
        spec,
        [{"role": "user", "content": prompt}],
        max_tokens=64,
    )
    prefill_tps = (res.prompt_tokens / res.ttft) if res.ok and res.ttft else 0.0
    return {
        "model": spec.name,
        "target_tokens": target_tokens,
        "prompt_tokens": res.prompt_tokens,
        "ttft_s": round(res.ttft, 2),
        "latency_s": round(res.latency, 2),
        "prefill_tokens_per_s": round(prefill_tps, 0),
        "completion_tokens": res.completion_tokens,
        "ok": res.ok,
        "error": res.error,
        "answer_head": res.text.strip()[:80],
    }


async def run_perf(out_dir: Path) -> dict:
    payload = {"throughput": [], "long_context": []}
    for spec in list_specs():
        for label, thinking in MODES:
            for conc in CONCURRENCY_LEVELS:
                row = await _level(spec, conc, REQUESTS_PER_LEVEL[conc], thinking)
                print(
                    f"[perf] {spec.name} / {label} conc={conc}: {row['req_per_s']} req/s, "
                    f"{row['output_tokens_per_s']} tok/s, ttft_p95={row['ttft_p95']}s "
                    f"(ok {row['success']}/{row['requests']}, think_tok={row['avg_reasoning_tokens']})",
                    flush=True,
                )
                payload["throughput"].append(row)
        # 长上下文 prefill 与思考模式无关，每个模型只测一次
        for target in LONG_CTX_TOKENS:
            row = await _long_context(spec, target)
            print(
                f"[long] {spec.name} ~{target} tok: prompt={row['prompt_tokens']} "
                f"ttft={row['ttft_s']}s prefill={row['prefill_tokens_per_s']} tok/s",
                flush=True,
            )
            payload["long_context"].append(row)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "perf.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return payload
