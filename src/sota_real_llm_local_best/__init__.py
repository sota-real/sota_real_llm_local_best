"""sota_real_llm_local_best：本地部署大模型（OpenAI 兼容服务）的成效与吞吐评测台。

口径：两模型（Qwen3.8-27B-FP8 / Qwen4-35B-A3B-FP8）各自单实例部署，
在同一套题库与同一套压测参数上测「问答效果 + 吞吐 / 延迟 / 长上下文」。

目录与工作流约定见 AGENTS.md；结论见 README.md。
"""

__version__ = "0.1.0"
