"""所有方案共用的指标函数（禁止各方案自己算一套）。

- ``mean``：均值；
- ``pct``：线性插值分位数（TTFT p50 / p95）；
- ``ratio``：倍数，用于「快多少倍」这类对比。
"""

from __future__ import annotations

import statistics


def mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def pct(values: list[float], q: float) -> float:
    """线性插值分位数（q ∈ [0,1]）。"""
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    xs = sorted(values)
    pos = (len(xs) - 1) * q
    lo, hi = int(pos), min(int(pos) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def ratio(a: float, b: float) -> str:
    """a 相对 b 的倍数，如 ``1.64x``。"""
    return f"{a / b:.2f}x" if b else "-"
