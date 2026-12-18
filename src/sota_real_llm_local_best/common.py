"""评测公共层：服务描述 + 流式计时调用封装。

各模型的部署参数不写在这里，写在 ``methods/<name>/adapter.py`` 的 ``SPEC`` 里。
"""

import time
from dataclasses import dataclass

from openai import AsyncOpenAI


@dataclass(frozen=True)
class ModelSpec:
    """一个待评测服务的静态信息（部署参数见各服务 compose）。"""

    name: str  # 报告展示名
    served_name: str  # 服务端 served-model-name
    port: int
    gpu: str
    weights_gb: float  # 日志实测权重占用
    kv_tokens: int  # 日志实测 KV 池 token 容量
    ctx_len: int  # 服务的 max-model-len
    note: str


MODES: list[tuple[str, bool]] = [("非思考", False), ("思考", True)]


@dataclass
class ChatResult:
    ok: bool
    ttft: float = 0.0  # 首 token 延迟（秒，思考/正文任一先到为准）
    latency: float = 0.0  # 端到端耗时（秒）
    prompt_tokens: int = 0
    completion_tokens: int = 0
    text: str = ""
    reasoning: str = ""
    reasoning_tokens: int = 0
    finish_reason: str = ""
    error: str = ""


def make_client(spec: ModelSpec) -> AsyncOpenAI:
    return AsyncOpenAI(
        base_url=f"http://127.0.0.1:{spec.port}/v1",
        api_key="EMPTY",
        timeout=900.0,
    )


async def chat(
    client: AsyncOpenAI,
    spec: ModelSpec,
    messages: list[dict],
    max_tokens: int = 256,
    temperature: float = 0.0,
    thinking: bool = False,
) -> ChatResult:
    """流式发起一次对话，记录 TTFT / 端到端延迟 / token 用量。"""
    t0 = time.perf_counter()
    ttft = 0.0
    chunks: list[str] = []
    reas: list[str] = []
    prompt_tokens = completion_tokens = reasoning_tokens = 0
    finish_reason = ""
    try:
        stream = await client.chat.completions.create(
            model=spec.served_name,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True,
            stream_options={"include_usage": True},
            extra_body={"chat_template_kwargs": {"enable_thinking": thinking}},
        )
        async for chunk in stream:
            if chunk.usage is not None:
                prompt_tokens = chunk.usage.prompt_tokens
                completion_tokens = chunk.usage.completion_tokens
                details = getattr(chunk.usage, "completion_tokens_details", None)
                reasoning_tokens = getattr(details, "reasoning_tokens", 0) or 0
            if not chunk.choices:
                continue
            choice = chunk.choices[0]
            if choice.finish_reason:
                finish_reason = choice.finish_reason
            delta = choice.delta
            if delta is None:
                continue
            # vLLM 不同版本把思考内容放在 reasoning 或 reasoning_content
            think = getattr(delta, "reasoning", None) or getattr(delta, "reasoning_content", None)
            if think:
                if ttft == 0.0:
                    ttft = time.perf_counter() - t0
                reas.append(think)
            content = getattr(delta, "content", None)
            if content:
                if ttft == 0.0:
                    ttft = time.perf_counter() - t0
                chunks.append(content)
        latency = time.perf_counter() - t0
        return ChatResult(
            ok=True,
            ttft=ttft or latency,
            latency=latency,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens or len(chunks),
            text="".join(chunks),
            reasoning="".join(reas),
            reasoning_tokens=reasoning_tokens,
            finish_reason=finish_reason,
        )
    except Exception as e:  # noqa: BLE001 - 压测时任何异常都记为失败请求
        return ChatResult(ok=False, latency=time.perf_counter() - t0, error=f"{type(e).__name__}: {e}")
