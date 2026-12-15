"""所有方案的统一出口。

无论上游服务返回什么格式，适配器都必须转换成 ``MethodResult``，
汇总与报告只认这个对象，从而保证不同模型 / 不同部署可比。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class MethodResult:
    """一次「方案 × 数据集」的运行结果。

    字段
    ----
    method: 方案名（与 ``outputs/<method>/``、``docs/methods/<method>/`` 一致）。
    dataset: 数据集名（``qa72`` 问答集 / ``serving_load`` 压测集）。
    metrics: 统一指标，键名来自 docs/io_contract.md §5。
    artifacts: 产物路径，相对仓库根（如 ``docs/figures/quality.png``）。
    notes: 计时口径、失败模式、许可等补充说明。
    """

    method: str
    dataset: str
    metrics: dict[str, float]
    artifacts: dict[str, str] = field(default_factory=dict)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "dataset": self.dataset,
            "metrics": dict(self.metrics),
            "artifacts": dict(self.artifacts),
            "notes": self.notes,
        }
