"""Lab 2 (D7.1, D7.6, D7.9, D7.4) - A production-minded NIM client.

What an agent platform needs from its model client, beyond `chat.completions.create`:

* **Readiness gating** - a NIM container downloads/loads its profile before it can serve.
  Poll ``GET /v1/health/ready`` (200 = ready) with capped exponential backoff and a deadline
  instead of sending traffic to a warming container. ``/v1/health/live`` only says the
  process is up (use it for liveness probes, not for routing traffic).
* **Model/adapter discovery** - ``GET /v1/models`` lists the base model *and* every LoRA
  adapter NIM loaded from ``NIM_PEFT_SOURCE``. A request selects an adapter simply by putting
  the adapter's name in the ``model`` field.
* **Guided decoding** - NIM constrains output to a JSON schema with ``guided_json``.
  Early NIM for LLMs releases read it from an ``nvext`` object
  (``extra_body={"nvext": {"guided_json": schema}}``); later 1.x releases take it at the top
  level (``extra_body={"guided_json": schema}``). The client supports both styles.
* **Reasoning toggles** - Nemotron reasoning is switched per request, but the *mechanism*
  differs by model generation (system-prompt phrase vs chat-template flag). Encode it once.
* **Transient-error retries** - retry 429/503 with backoff; never retry 4xx caller errors.
* **Reranking** - the NeMo Retriever reranking NIM answers ``POST /v1/ranking`` with
  ``{"rankings": [{"index", "logit"}]}``; map indices back to passages.

The HTTP layer is a tiny `Transport` protocol so tests use `nim_fakes.FakeNIM` offline.
"""
from __future__ import annotations

import json
import os
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

from nim_fakes import FakeClock, FakeNIM, HTTPResponse  # noqa: F401  (re-exported for tests/demo)

RETRYABLE = {429, 500, 502, 503, 504}

# How reasoning is switched on/off, per model family (check each model card on build.nvidia.com):
#   Llama Nemotron v1 (Nano 8B / Super 49B / Ultra 253B): system prompt "detailed thinking on|off"
#   Llama Nemotron v1.5 and Nemotron Nano 9B v2: "/think" or "/no_think" in the system prompt
#   Nemotron 3 family: chat-template flag chat_template_kwargs={"enable_thinking": bool}
REASONING_CONTROLS: dict[str, tuple[str, Any, Any]] = {
    "llama-nemotron-v1": ("system", "detailed thinking on", "detailed thinking off"),
    "nemotron-think-tags": ("system", "/think", "/no_think"),
    "nemotron-3": ("chat_template_kwargs", {"enable_thinking": True}, {"enable_thinking": False}),
}


class Transport(Protocol):
    def request(self, method: str, path: str, body: Any = None,
                timeout: float | None = None) -> HTTPResponse: ...


class NIMNotReady(TimeoutError):
    pass


class NIMError(RuntimeError):
    def __init__(self, status: int, body: Any):
        super().__init__(f"NIM returned HTTP {status}: {body}")
        self.status = status


class UnknownModel(LookupError):
    pass


class SchemaViolation(ValueError):
    pass


@dataclass
class ModelInfo:
    id: str
    root: str | None

    @property
    def is_adapter(self) -> bool:
        return self.root is not None and self.root != self.id


@dataclass
class ChatResult:
    content: str
    model: str
    parsed: Any = None
    usage: dict[str, int] = field(default_factory=dict)
    attempts: int = 1


def validate_against_schema(obj: Any, schema: dict) -> None:
    """Minimal JSON-schema check (type=object, required, primitive property types, enum)."""
    types = {"string": str, "integer": int, "number": (int, float), "boolean": bool,
             "object": dict, "array": list}
    if schema.get("type") == "object" and not isinstance(obj, dict):
        raise SchemaViolation(f"expected object, got {type(obj).__name__}")
    for key in schema.get("required", []):
        if key not in obj:
            raise SchemaViolation(f"missing required field {key!r}")
    for key, sub in schema.get("properties", {}).items():
        if key in obj:
            t = sub.get("type")
            if t in types and not isinstance(obj[key], types[t]):
                raise SchemaViolation(f"{key!r} should be {t}")
            if "enum" in sub and obj[key] not in sub["enum"]:
                raise SchemaViolation(f"{key!r}={obj[key]!r} not in {sub['enum']}")


class NIMClient:
    def __init__(self, transport: Transport, *, guided_style: str = "top_level",
                 sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic,
                 max_retries: int = 3, backoff_base_s: float = 0.5,
                 rng: random.Random | None = None):
        if guided_style not in ("top_level", "nvext"):
            raise ValueError("guided_style must be 'top_level' or 'nvext'")
        self.t = transport
        self.guided_style = guided_style
        self.sleep, self.clock = sleep, clock
        self.max_retries, self.backoff_base_s = max_retries, backoff_base_s
        self.rng = rng or random.Random(0)

    # ------------------------------------------------------------------ TODO 1
    def wait_until_ready(self, timeout_s: float = 600.0, initial_poll_s: float = 1.0,
                         max_poll_s: float = 15.0) -> float:
        """Poll /v1/health/ready until HTTP 200. Returns seconds waited.

        Connection errors count as "not ready" (the server may not be listening yet).
        Poll interval doubles each time, capped at max_poll_s. Raise NIMNotReady when the
        next sleep would cross the deadline.
        """
        start = self.clock()
        poll = initial_poll_s
        while True:
            try:
                if self.t.request("GET", "/v1/health/ready", timeout=5).status == 200:
                    return self.clock() - start
            except ConnectionError:
                pass
            if self.clock() - start + poll > timeout_s:
                raise NIMNotReady(f"NIM not ready after {self.clock() - start:.0f}s")
            self.sleep(poll)
            poll = min(poll * 2, max_poll_s)

    # ------------------------------------------------------------------ TODO 2
    def list_models(self) -> list[ModelInfo]:
        """GET /v1/models -> ModelInfo list (LoRA adapters have root = base model)."""
        r = self.t.request("GET", "/v1/models")
        if r.status != 200:
            raise NIMError(r.status, r.body)
        return [ModelInfo(m["id"], m.get("root")) for m in r.body["data"]]

    def resolve_model(self, adapter: str | None = None, *, strict: bool = True) -> str:
        """Model name to put in the request.

        adapter=None -> the base model. A known adapter -> its name (that is how NIM selects
        a LoRA). Unknown adapter -> UnknownModel when strict, else fall back to the base model.
        """
        models = self.list_models()
        base = next((m.id for m in models if not m.is_adapter), None)
        if adapter is None:
            if base is None:
                raise UnknownModel("no base model listed")
            return base
        if any(m.id == adapter for m in models):
            return adapter
        if strict or base is None:
            raise UnknownModel(f"adapter {adapter!r} not loaded; available: {[m.id for m in models]}")
        return base

    # ------------------------------------------------------------------ TODO 3
    def build_chat_payload(self, model: str, messages: list[dict], *, schema: dict | None = None,
                           reasoning: bool | None = None, family: str | None = None,
                           **params: Any) -> dict:
        """OpenAI-compatible body plus NIM extensions.

        * schema -> guided_json, nested under "nvext" or at top level per self.guided_style
          (never response_format={"type": "json_object"}: that allows *any* JSON).
        * reasoning on/off -> the family's mechanism from REASONING_CONTROLS. For system-prompt
          families the control phrase becomes the whole system prompt and any previous system
          instructions move to the front of the first user message.
        """
        msgs = [dict(m) for m in messages]
        payload: dict[str, Any] = {"model": model, "messages": msgs, **params}
        if schema is not None:
            if self.guided_style == "nvext":
                payload.setdefault("nvext", {})["guided_json"] = schema
            else:
                payload["guided_json"] = schema
        if reasoning is not None:
            if family not in REASONING_CONTROLS:
                raise ValueError(f"unknown reasoning family {family!r}; see REASONING_CONTROLS")
            where, on, off = REASONING_CONTROLS[family]
            ctrl = on if reasoning else off
            if where == "system":
                old = [m for m in msgs if m["role"] == "system"]
                rest = [m for m in msgs if m["role"] != "system"]
                if old:
                    first_user = next((m for m in rest if m["role"] == "user"), None)
                    prefix = "\n".join(m["content"] for m in old)
                    if first_user is not None:
                        first_user["content"] = f"{prefix}\n\n{first_user['content']}"
                payload["messages"] = [{"role": "system", "content": ctrl}] + rest
            else:
                payload["chat_template_kwargs"] = dict(ctrl)
        return payload

    # ------------------------------------------------------------------ TODO 4
    def chat(self, model: str, messages: list[dict], *, schema: dict | None = None,
             reasoning: bool | None = None, family: str | None = None, **params: Any) -> ChatResult:
        """POST /v1/chat/completions with retries on RETRYABLE statuses only.

        Backoff: backoff_base_s * 2**attempt plus up to 10% jitter. Non-retryable errors raise
        NIMError immediately. With a schema, the content is parsed and validated.
        """
        payload = self.build_chat_payload(model, messages, schema=schema, reasoning=reasoning,
                                          family=family, **params)
        attempt = 0
        while True:
            r = self.t.request("POST", "/v1/chat/completions", payload)
            if r.status == 200:
                break
            if r.status not in RETRYABLE or attempt >= self.max_retries:
                raise NIMError(r.status, r.body)
            delay = self.backoff_base_s * (2 ** attempt)
            self.sleep(delay + self.rng.uniform(0, 0.1 * delay))
            attempt += 1
        content = r.body["choices"][0]["message"]["content"] or ""
        parsed = None
        if schema is not None:
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError as e:
                raise SchemaViolation(f"not JSON: {content[:80]!r}") from e
            validate_against_schema(parsed, schema)
        return ChatResult(content, r.body.get("model", model), parsed, r.body.get("usage", {}), attempt + 1)

    # ------------------------------------------------------------------ TODO 5
    def rerank(self, query: str, passages: list[str], model: str, top_n: int | None = None
               ) -> list[tuple[int, float, str]]:
        """POST /v1/ranking -> [(passage_index, logit, passage_text)] best first, top_n kept."""
        body = {"model": model, "query": {"text": query},
                "passages": [{"text": p} for p in passages], "truncate": "END"}
        r = self.t.request("POST", "/v1/ranking", body)
        if r.status != 200:
            raise NIMError(r.status, r.body)
        ranked = sorted(r.body["rankings"], key=lambda x: -x["logit"])
        out = [(x["index"], x["logit"], passages[x["index"]]) for x in ranked]
        return out[:top_n] if top_n else out


# --------------------------------------------------------------------------- live transport
class UrllibTransport:
    """Stdlib HTTP transport for live mode (a local NIM, or build.nvidia.com with a key)."""

    def __init__(self, base_url: str, api_key: str | None = None):
        self.base = base_url.rstrip("/")
        if self.base.endswith("/v1"):
            self.base = self.base[:-3]
        self.api_key = api_key

    def request(self, method, path, body=None, timeout=None):
        import urllib.error
        import urllib.request
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urllib.request.urlopen(req, timeout=timeout or 60) as resp:
                raw = resp.read().decode()
                return HTTPResponse(resp.status, json.loads(raw) if raw.startswith(("{", "[")) else raw)
        except urllib.error.HTTPError as e:
            return HTTPResponse(e.code, e.read().decode()[:500])
        except urllib.error.URLError as e:
            raise ConnectionError(str(e)) from e


# --------------------------------------------------------------------------- demo
TRIAGE_SCHEMA = {
    "type": "object",
    "properties": {"intent": {"type": "string", "enum": ["claim_status", "billing", "other"]},
                   "priority": {"type": "integer"}},
    "required": ["intent", "priority"],
}


def _demo_offline() -> None:
    clock = FakeClock()
    nim = FakeNIM(ready_after=3, chat_failures=[503],
                  chat_handler=lambda p: json.dumps({"intent": "claim_status", "priority": 2}),
                  rank_scores={"Claims are paid within 30 days.": 7.1, "Our office is in Austin.": -4.0})
    client = NIMClient(nim, guided_style="nvext", sleep=clock.sleep, clock=clock.clock)
    waited = client.wait_until_ready()
    print(f"ready after {waited:.0f}s (poll sleeps {clock.sleeps})")
    print("models:", [(m.id, "adapter" if m.is_adapter else "base") for m in client.list_models()])
    model = client.resolve_model("llama3-8b-claims-lora")
    res = client.chat(model, [{"role": "system", "content": "Classify the request."},
                              {"role": "user", "content": "Where is my claim 123?"}],
                      schema=TRIAGE_SCHEMA, reasoning=False, family="llama-nemotron-v1", temperature=0)
    sent = nim.requests[-1][2]
    print(f"chat via {model}: parsed={res.parsed} attempts={res.attempts}")
    print(f"  system prompt sent: {sent['messages'][0]['content']!r}; nvext={list(sent['nvext'])}")
    for idx, logit, text in client.rerank("when are claims paid?",
                                          ["Our office is in Austin.", "Claims are paid within 30 days."],
                                          model="nvidia/llama-nemotron-rerank-1b-v2", top_n=1):
        print(f"rerank top-1: #{idx} logit={logit} {text!r}")


def _demo_live() -> None:
    base = os.getenv("NIM_BASE_URL", "https://integrate.api.nvidia.com/v1")
    client = NIMClient(UrllibTransport(base, os.getenv("NVIDIA_API_KEY")), guided_style="top_level")
    if base.startswith("http://"):                       # self-hosted NIM: gate on readiness
        print(f"ready after {client.wait_until_ready(timeout_s=900):.0f}s")
    model = os.getenv("NIM_MODEL", "meta/llama-3.3-70b-instruct")
    res = client.chat(model, [{"role": "user", "content": "Where is my claim 123? Classify it."}],
                      schema=TRIAGE_SCHEMA, temperature=0, max_tokens=100)
    print("live guided_json result:", res.parsed)


if __name__ == "__main__":
    from labs_common.llm import live_mode
    _demo_live() if live_mode() else _demo_offline()
