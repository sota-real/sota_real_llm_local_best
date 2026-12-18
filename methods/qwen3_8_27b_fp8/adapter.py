"""方案：Qwen3.8-27B-FP8（dense 27B，部署在卡1，端口 10005）。

单方案报告见 ``methods/qwen3_8_27b_fp8/README.md``；
部署参数取自服务日志（权重 / KV 池 / max-model-len），不是论文数字。
"""

from __future__ import annotations

from sota_real_llm_local_best.common import ModelSpec

NAME = "qwen3_8_27b_fp8"

SPEC = ModelSpec(
    name="Qwen3.8-27B-FP8",
    served_name="model_chat",
    port=10005,
    gpu="卡1",
    weights_gb=29.11,
    kv_tokens=1_539_180,
    ctx_len=262144,
    note="dense 27B（64 层 / 16 层 full-attn）+ MTP，KV FP8，max-num-seqs 16",
)
