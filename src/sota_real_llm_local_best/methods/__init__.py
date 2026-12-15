"""方案（模型 × 部署）清单：每个方案一个模块，模块里给出 ``SPEC``。

新增方案 = 新增一个 ``methods/<name>.py``，在 ``MODULES`` 里登记，
再在 ``docs/methods/<name>/`` 建四件套（README + paper + results + data）。
"""

from __future__ import annotations

from ..common import MODES
from . import qwen3_8_27b_fp8, qwen4_35b_a3b_fp8

MODULES = [qwen3_8_27b_fp8, qwen4_35b_a3b_fp8]
MODELS = [module.SPEC for module in MODULES]

__all__ = ["MODES", "MODELS", "MODULES"]
