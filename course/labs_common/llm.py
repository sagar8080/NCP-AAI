"""Shared model clients for every NCP-AAI lab.

Two back-ends behind one tiny interface:

* **NIM / NVIDIA API catalog** (real model). Any OpenAI-compatible NVIDIA endpoint:
  - hosted:     NIM_BASE_URL=https://integrate.api.nvidia.com/v1 (default) + NVIDIA_API_KEY from build.nvidia.com
  - self-hosted NIM: NIM_BASE_URL=http://localhost:8000/v1 (no key needed by default)
* **Offline fakes** (deterministic, no network) so every lab's tests run anywhere:
  - ScriptedLLM   – replays a script of replies / callables and records every call
  - HashEmbedder  – bag-of-words hashing embedder (cosine similarity works, quality is toy-level)

Labs import only from here:

    from labs_common.llm import LLMReply, ToolCall, ScriptedLLM, get_llm, get_embedder
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Protocol, Sequence, Union

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"
DEFAULT_CHAT_MODEL = "meta/llama-3.3-70b-instruct"      # any chat model from build.nvidia.com works
DEFAULT_EMBED_MODEL = "nvidia/nv-embedqa-e5-v5"          # asymmetric: needs input_type query|passage


# --------------------------------------------------------------------------- types
@dataclass
class ToolCall:
    name: str
    arguments: dict[str, Any]
    id: str = "call_0"


@dataclass
class LLMReply:
    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: dict[str, int] = field(default_factory=dict)   # prompt_tokens / completion_tokens when known

    def to_message(self) -> dict[str, Any]:
        """Assistant message in OpenAI chat format (append this to the history)."""
        msg: dict[str, Any] = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            msg["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)}}
                for tc in self.tool_calls
            ]
        return msg


def tool_result_message(call: ToolCall, result: Any) -> dict[str, Any]:
    """Tool message in OpenAI chat format."""
    content = result if isinstance(result, str) else json.dumps(result)
    return {"role": "tool", "tool_call_id": call.id, "content": content}


class LLM(Protocol):
    def chat(self, messages: list[dict[str, Any]], tools: list[dict] | None = None,
             **kwargs: Any) -> LLMReply: ...


# --------------------------------------------------------------------------- offline fake
ScriptStep = Union[LLMReply, str, Callable[[list[dict], list[dict] | None], LLMReply]]


class ScriptedLLM:
    """Deterministic fake. Each chat() consumes the next script step.

    A step can be an LLMReply, a plain string (-> text reply) or a callable
    (messages, tools) -> LLMReply for replies that depend on the conversation.
    Every call is recorded in `.calls` so tests can assert on prompts/tools.
    """

    def __init__(self, script: Iterable[ScriptStep], *, loop: bool = False,
                 tokens_per_call: tuple[int, int] = (100, 20)):
        self.script = list(script)
        self.loop = loop
        self.tokens_per_call = tokens_per_call
        self.calls: list[dict[str, Any]] = []

    def chat(self, messages, tools=None, **kwargs) -> LLMReply:
        i = len(self.calls)
        self.calls.append({"messages": [dict(m) for m in messages], "tools": tools, "kwargs": kwargs})
        if i >= len(self.script):
            if not self.loop or not self.script:
                raise RuntimeError(f"ScriptedLLM: script exhausted after {len(self.script)} calls")
            step = self.script[i % len(self.script)]
        else:
            step = self.script[i]
        reply = step(messages, tools) if callable(step) else step
        if isinstance(reply, str):
            reply = LLMReply(content=reply)
        if not reply.usage:
            p, c = self.tokens_per_call
            reply.usage = {"prompt_tokens": p, "completion_tokens": c}
        return reply


# --------------------------------------------------------------------------- real model
class NIMClient:
    """OpenAI-compatible client for NVIDIA-hosted or self-hosted NIM endpoints."""

    def __init__(self, model: str | None = None, base_url: str | None = None,
                 api_key: str | None = None):
        try:
            from openai import OpenAI
        except ImportError as e:  # pragma: no cover
            raise SystemExit("pip install openai  (see course/labs_common/requirements.txt)") from e
        self.model = model or os.getenv("NIM_MODEL", DEFAULT_CHAT_MODEL)
        base_url = base_url or os.getenv("NIM_BASE_URL", DEFAULT_BASE_URL)
        api_key = api_key or os.getenv("NVIDIA_API_KEY") or "not-needed-for-local-nim"
        self._client = OpenAI(base_url=base_url, api_key=api_key)

    def chat(self, messages, tools=None, **kwargs) -> LLMReply:
        params: dict[str, Any] = {"model": self.model, "messages": messages,
                                  "temperature": kwargs.pop("temperature", 0.0)}
        if tools:
            params["tools"] = tools
            params["tool_choice"] = kwargs.pop("tool_choice", "auto")
        params.update(kwargs)  # e.g. max_tokens, extra_body={"nvext": {"guided_json": schema}}
        r = self._client.chat.completions.create(**params)
        m = r.choices[0].message
        calls = [ToolCall(name=tc.function.name,
                          arguments=json.loads(tc.function.arguments or "{}"), id=tc.id)
                 for tc in (m.tool_calls or [])]
        usage = {"prompt_tokens": r.usage.prompt_tokens,
                 "completion_tokens": r.usage.completion_tokens} if r.usage else {}
        return LLMReply(content=m.content, tool_calls=calls, usage=usage)


def live_mode() -> bool:
    """True when a real endpoint is configured (API key present or a local NIM URL set)."""
    return bool(os.getenv("NVIDIA_API_KEY")) or os.getenv("NIM_BASE_URL", "").startswith("http://")


def get_llm(model: str | None = None) -> NIMClient:
    if not live_mode():
        raise SystemExit(
            "No endpoint configured. Either export NVIDIA_API_KEY=nvapi-... (build.nvidia.com) "
            "or NIM_BASE_URL=http://localhost:8000/v1 for a self-hosted NIM. "
            "Tests run offline with ScriptedLLM and need neither.")
    return NIMClient(model=model)


# --------------------------------------------------------------------------- embeddings
_TOKEN = re.compile(r"[a-z0-9]+")


class HashEmbedder:
    """Offline embedder: hashed bag-of-words (+ bigrams), L2-normalised. Symmetric; ignores input_type."""

    def __init__(self, dim: int = 256):
        self.dim = dim

    def embed(self, texts: Sequence[str], input_type: str = "passage") -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * self.dim
            toks = _TOKEN.findall(t.lower())
            for tok in toks + [a + "_" + b for a, b in zip(toks, toks[1:])]:
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
                v[h % self.dim] += 1.0 if (h >> 8) & 1 else -1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


class NIMEmbedder:
    """NVIDIA embedding NIM. Asymmetric models REQUIRE input_type='query' or 'passage'."""

    def __init__(self, model: str | None = None):
        from openai import OpenAI
        self.model = model or os.getenv("NIM_EMBED_MODEL", DEFAULT_EMBED_MODEL)
        self._client = OpenAI(base_url=os.getenv("NIM_BASE_URL", DEFAULT_BASE_URL),
                              api_key=os.getenv("NVIDIA_API_KEY") or "not-needed-for-local-nim")

    def embed(self, texts: Sequence[str], input_type: str = "passage") -> list[list[float]]:
        r = self._client.embeddings.create(model=self.model, input=list(texts),
                                           extra_body={"input_type": input_type, "truncate": "END"})
        return [d.embedding for d in r.data]


def get_embedder():
    return NIMEmbedder() if live_mode() else HashEmbedder()


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    da = math.sqrt(sum(x * x for x in a)) or 1.0
    db = math.sqrt(sum(y * y for y in b)) or 1.0
    return num / (da * db)
