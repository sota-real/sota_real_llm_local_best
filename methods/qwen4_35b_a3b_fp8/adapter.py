"""方案：Qwen4-35B-A3B-FP8（MoE 35B 总参 / 3B 激活，部署在卡3，端口 10006）。

单方案报告见 ``methods/qwen4_35b_a3b_fp8/README.md``；
部署参数取自服务日志（权重 / KV 池 / max-model-len），不是论文数字。
"""

from __future__ import annotations

from sota_real_llm_local_best.common import ModelSpec

NAME = "qwen4_35b_a3b_fp8"

SPEC = ModelSpec(
    name="Qwen4-35B-A3B-FP8",
    served_name="model_chat_qwen4",
    port=10006,
    gpu="卡3",
    weights_gb=39.0,
    kv_tokens=3_806_474,
    ctx_len=1048576,
    note="MoE 35B 总参 / 3B 激活（40 层 / 10 层 full-attn）+ 20B ngram 嵌入（CPU）+ 1 层 MTP，KV FP8，max-num-seqs 16",
)
