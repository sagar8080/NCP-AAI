"""Offline stand-ins for a running NIM, used by the lab tests and the offline demo.

FakeClock      - deterministic clock + sleep so polling/backoff tests take 0 s.
FakeNIM        - an in-memory "HTTP server" that answers the NIM endpoints the lab uses:
                 GET  /v1/health/ready   503 until `ready_after` polls have happened, then 200
                 GET  /v1/health/live    200
                 GET  /v1/models         base model + LoRA adapters (adapter `root` = base model)
                 POST /v1/chat/completions   OpenAI-shaped reply built by `chat_handler(payload)`
                 POST /v1/ranking        reranking-NIM-shaped reply {"rankings": [{"index", "logit"}]}
Every request is recorded in `.requests` so tests can assert on paths and payloads.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class HTTPResponse:
    status: int
    body: Any = None


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def default_chat_handler(payload: dict) -> str:
    """Echo-ish reply; returns JSON when a schema was requested so guided_json paths work."""
    schema = payload.get("guided_json") or payload.get("nvext", {}).get("guided_json")
    if schema:
        return json.dumps({k: ("ok" if v.get("type") == "string" else 1)
                           for k, v in schema.get("properties", {}).items()})
    return "Hello from FakeNIM"


@dataclass
class FakeNIM:
    base_model: str = "meta/llama-3.1-8b-instruct"
    adapters: list[str] = field(default_factory=lambda: ["llama3-8b-claims-lora", "llama3-8b-billing-lora"])
    ready_after: int = 0                   # number of 503s before /v1/health/ready returns 200
    connection_errors: int = 0             # first N requests raise ConnectionError (container not listening yet)
    chat_failures: list[int] = field(default_factory=list)   # statuses returned before a chat succeeds
    chat_handler: Callable[[dict], str] = default_chat_handler
    rank_scores: dict[str, float] = field(default_factory=dict)  # passage text -> logit
    requests: list[tuple[str, str, Any]] = field(default_factory=list)
    _ready_polls: int = 0

    # the Transport protocol --------------------------------------------------
    def request(self, method: str, path: str, body: Any = None, timeout: float | None = None) -> HTTPResponse:
        self.requests.append((method, path, body))
        if self.connection_errors > 0:
            self.connection_errors -= 1
            raise ConnectionError("connection refused")
        if (method, path) == ("GET", "/v1/health/ready"):
            self._ready_polls += 1
            if self._ready_polls <= self.ready_after:
                return HTTPResponse(503, {"object": "health-response", "message": "Service is not ready"})
            return HTTPResponse(200, {"object": "health-response", "message": "Service is ready."})
        if (method, path) == ("GET", "/v1/health/live"):
            return HTTPResponse(200, {"object": "health-response", "message": "Service is live."})
        if (method, path) == ("GET", "/v1/models"):
            data = [{"id": self.base_model, "object": "model", "root": self.base_model, "owned_by": "system"}]
            data += [{"id": a, "object": "model", "root": self.base_model, "parent": None, "owned_by": "system"}
                     for a in self.adapters]
            return HTTPResponse(200, {"object": "list", "data": data})
        if (method, path) == ("POST", "/v1/chat/completions"):
            if self.chat_failures:
                return HTTPResponse(self.chat_failures.pop(0), {"error": "transient"})
            known = {self.base_model, *self.adapters}
            if body.get("model") not in known:
                return HTTPResponse(404, {"error": f"model {body.get('model')} not found"})
            content = self.chat_handler(body)
            return HTTPResponse(200, {
                "id": "chatcmpl-fake", "object": "chat.completion", "model": body["model"],
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": content}}],
                "usage": {"prompt_tokens": 42, "completion_tokens": 7, "total_tokens": 49}})
        if (method, path) == ("POST", "/v1/ranking"):
            texts = [p["text"] for p in body["passages"]]
            scores = [self.rank_scores.get(t, 0.0) for t in texts]
            order = sorted(range(len(texts)), key=lambda i: -scores[i])
            return HTTPResponse(200, {"rankings": [{"index": i, "logit": scores[i]} for i in order]})
        return HTTPResponse(404, {"error": f"no route {method} {path}"})
