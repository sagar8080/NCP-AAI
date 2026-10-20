"""Lab 2 (solution): resilient tool/LLM execution.

Exponential backoff with full jitter, retryable-error classification, a circuit breaker,
idempotency keys for writes, a fallback LLM, and a budget guard (steps / tokens / deadline /
cancellation) for the agent loop.

All time is injected (`sleep`, `clock`) so behaviour is testable without waiting.
Run the demo:  cd course/D02-agent-development/labs/lab02_resilient_executor && python solution.py
"""
from __future__ import annotations

import hashlib
import json
import random
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, get_llm, live_mode, tool_result_message


# --------------------------------------------------------------------------- errors
class ToolError(Exception):
    """An error carrying an HTTP-like status code (429, 503, 400, ...)."""

    def __init__(self, status: int, message: str = ""):
        super().__init__(f"{status} {message}".strip())
        self.status = status


class CircuitOpenError(Exception):
    """Raised immediately (without calling the dependency) while the breaker is OPEN."""


class BudgetExceeded(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


# --------------------------------------------------------------------------- backoff
def backoff_delays(max_retries: int, base: float = 0.5, cap: float = 8.0,
                   rng: random.Random | None = None) -> list[float]:
    """Step 1: 'full jitter' delays: delay_i ~ Uniform(0, min(cap, base * 2**i)).

    Returns one delay per retry (the first attempt has no delay).
    """
    rng = rng or random.Random()
    return [rng.uniform(0.0, min(cap, base * (2 ** i))) for i in range(max_retries)]


def is_retryable(exc: BaseException) -> bool:
    """Step 2: retry transient failures only.

    Retry: TimeoutError, ConnectionError, ToolError with status in RETRYABLE_STATUS.
    Never retry: 400/401/403/404/422 and any other exception (bugs, validation errors).
    """
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True
    if isinstance(exc, ToolError):
        return exc.status in RETRYABLE_STATUS
    return False


# --------------------------------------------------------------------------- circuit breaker
class CircuitBreaker:
    CLOSED, OPEN, HALF_OPEN = "closed", "open", "half_open"

    def __init__(self, failure_threshold: int = 3, cooldown: float = 30.0,
                 clock: Callable[[], float] = time.monotonic):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown
        self.clock = clock
        self.state = self.CLOSED
        self.failures = 0
        self.opened_at = 0.0

    def allow(self) -> bool:
        """Step 3a: may a call go through right now?

        CLOSED -> yes. OPEN -> no, unless `cooldown` has elapsed: then move to HALF_OPEN and
        allow one probe. HALF_OPEN -> yes (the probe).
        """
        if self.state == self.OPEN:
            if self.clock() - self.opened_at >= self.cooldown:
                self.state = self.HALF_OPEN
                return True
            return False
        return True

    def record_success(self) -> None:
        """Step 3b: success closes the breaker and resets the failure count."""
        self.state = self.CLOSED
        self.failures = 0

    def record_failure(self) -> None:
        """Step 3c: count a failure; trip to OPEN at the threshold, or immediately from HALF_OPEN."""
        self.failures += 1
        if self.state == self.HALF_OPEN or self.failures >= self.failure_threshold:
            self.state = self.OPEN
            self.opened_at = self.clock()


# --------------------------------------------------------------------------- idempotency
def make_idempotency_key(run_id: str, tool_name: str, args: dict[str, Any]) -> str:
    """Step 4a: stable key for 'the same operation': run id + tool + canonical JSON of args.

    Canonicalise: sorted keys, no whitespace differences, floats that are integral -> int
    (so {"amount": 50} and {"amount": 50.0} map to the same key).
    """
    def canon(v: Any) -> Any:
        if isinstance(v, float) and v.is_integer():
            return int(v)
        if isinstance(v, dict):
            return {k: canon(v[k]) for k in sorted(v)}
        if isinstance(v, list):
            return [canon(x) for x in v]
        return v

    blob = json.dumps({"run": run_id, "tool": tool_name, "args": canon(args)},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:32]


# --------------------------------------------------------------------------- resilient caller
@dataclass
class ResilientCaller:
    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)
    max_retries: int = 3
    base: float = 0.5
    cap: float = 8.0
    sleep: Callable[[float], None] = time.sleep
    rng: random.Random = field(default_factory=random.Random)
    store: dict[str, Any] = field(default_factory=dict)   # idempotency store (use Redis/DB in prod)
    attempts: int = 0                                       # total dependency invocations (observability)

    def call(self, fn: Callable[..., Any], args: dict[str, Any], *,
             idempotency_key: str | None = None) -> Any:
        """Step 5: breaker check -> idempotency replay -> call with retries -> record outcome.

        * a stored result for `idempotency_key` is returned WITHOUT calling fn (or the breaker)
        * breaker OPEN -> raise CircuitOpenError without calling fn
        * retry only `is_retryable` errors, sleeping backoff_delays(...)[attempt] between tries
        * after the final failed attempt (or a non-retryable error): breaker.record_failure(), re-raise
        * on success: breaker.record_success(), store the result under the key, return it
        """
        if idempotency_key is not None and idempotency_key in self.store:
            return self.store[idempotency_key]
        if not self.breaker.allow():
            raise CircuitOpenError("dependency unavailable (circuit open); use an alternative")
        delays = backoff_delays(self.max_retries, self.base, self.cap, self.rng)
        for attempt in range(self.max_retries + 1):
            self.attempts += 1
            try:
                result = fn(**args)
            except Exception as exc:  # noqa: BLE001
                if not is_retryable(exc) or attempt == self.max_retries:
                    self.breaker.record_failure()
                    raise
                self.sleep(delays[attempt])
                continue
            self.breaker.record_success()
            if idempotency_key is not None:
                self.store[idempotency_key] = result
            return result
        raise AssertionError("unreachable")


# --------------------------------------------------------------------------- fallback LLM
class FallbackLLM:
    """Primary model behind a breaker + retries; fall back on AVAILABILITY failures only."""

    def __init__(self, primary: Any, fallback: Any, caller: ResilientCaller):
        self.primary, self.fallback, self.caller = primary, fallback, caller
        self.served_by: list[str] = []          # which model served each call (log it!)

    def chat(self, messages: list[dict], tools: list[dict] | None = None, **kw: Any) -> LLMReply:
        """Step 6: try primary through `caller`; on CircuitOpenError or a retryable error that
        survived the retries, use the fallback. Non-retryable errors (e.g. 400) propagate:
        a malformed request fails on every model.
        """
        try:
            reply = self.caller.call(lambda: self.primary.chat(messages, tools=tools, **kw), {})
            self.served_by.append("primary")
            return reply
        except CircuitOpenError:
            pass
        except Exception as exc:  # noqa: BLE001
            if not is_retryable(exc):
                raise
        self.served_by.append("fallback")
        return self.fallback.chat(messages, tools=tools, **kw)


# --------------------------------------------------------------------------- budget guard
@dataclass
class BudgetGuard:
    max_steps: int = 8
    max_tokens: int = 20_000
    deadline_s: float = 60.0
    clock: Callable[[], float] = time.monotonic
    cancelled: threading.Event = field(default_factory=threading.Event)
    steps: int = 0
    tokens: int = 0
    t0: float | None = None

    def start(self) -> None:
        self.t0, self.steps, self.tokens = self.clock(), 0, 0

    def charge(self, usage: dict[str, int]) -> None:
        """Step 7a: one LLM step happened; add its prompt + completion tokens."""
        self.steps += 1
        self.tokens += usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0)

    def check(self) -> None:
        """Step 7b: raise BudgetExceeded(reason) BEFORE the next step if any limit is hit.

        Order: "cancelled", "max_steps", "max_tokens", "deadline".
        """
        if self.t0 is None:
            self.start()
        if self.cancelled.is_set():
            raise BudgetExceeded("cancelled")
        if self.steps >= self.max_steps:
            raise BudgetExceeded("max_steps")
        if self.tokens >= self.max_tokens:
            raise BudgetExceeded("max_tokens")
        if self.clock() - self.t0 > self.deadline_s:
            raise BudgetExceeded("deadline")


def guarded_loop(llm: Any, messages: list[dict], guard: BudgetGuard,
                 on_tool_calls: Callable[[LLMReply], list[dict]]) -> tuple[str | None, str]:
    """A minimal agent loop that consults the guard before every LLM call.

    Returns (answer, stop_reason). On a budget breach it returns (None, reason) -- a graceful
    stop the caller can turn into a partial answer -- instead of raising to the user.
    """
    guard.start()
    while True:
        try:
            guard.check()
        except BudgetExceeded as b:
            return None, b.reason
        reply = llm.chat(messages)
        guard.charge(reply.usage)
        messages.append(reply.to_message())
        if not reply.tool_calls:
            return reply.content, "answered"
        messages.extend(on_tool_calls(reply))


# --------------------------------------------------------------------------- demo
class FlakyPaymentsAPI:
    """Fails with 503 twice, then succeeds. Counts real side effects."""

    def __init__(self, failures: int = 2):
        self.failures_left = failures
        self.refunds_issued = 0

    def refund(self, order_id: str, amount: float) -> dict[str, Any]:
        if self.failures_left > 0:
            self.failures_left -= 1
            raise ToolError(503, "payments backend unavailable")
        self.refunds_issued += 1
        return {"refund_id": f"R-{order_id}-{self.refunds_issued}", "amount": amount}


if __name__ == "__main__":
    rng = random.Random(7)
    print("full-jitter delays (base 0.5, cap 8):", [round(d, 2) for d in backoff_delays(5, rng=rng)])

    slept: list[float] = []
    api = FlakyPaymentsAPI()
    caller = ResilientCaller(sleep=slept.append, rng=random.Random(1))
    key = make_idempotency_key("run-42", "create_refund", {"order_id": "A17", "amount": 50})
    r1 = caller.call(api.refund, {"order_id": "A17", "amount": 50}, idempotency_key=key)
    # the model re-issues the same refund later in the run (amount now 50.0): no double refund
    key2 = make_idempotency_key("run-42", "create_refund", {"amount": 50.0, "order_id": "A17"})
    r2 = caller.call(api.refund, {"order_id": "A17", "amount": 50.0}, idempotency_key=key2)
    print(f"refund={r1} replayed={r2 == r1} refunds_issued={api.refunds_issued} "
          f"attempts={caller.attempts} slept={[round(s, 2) for s in slept]}")

    t = [0.0]
    breaker = CircuitBreaker(failure_threshold=2, cooldown=30, clock=lambda: t[0])
    down = ResilientCaller(breaker=breaker, max_retries=1, sleep=lambda s: None)

    def crm_down() -> None:
        raise ToolError(503, "crm down")

    for i in range(4):
        try:
            down.call(crm_down, {})
        except (ToolError, CircuitOpenError) as e:
            print(f"crm call {i}: {type(e).__name__} state={breaker.state} attempts={down.attempts}")

    class DownLLM:
        def chat(self, messages, tools=None, **kw):
            raise ToolError(503, "primary NIM endpoint unavailable")

    primary = DownLLM()
    backup = ScriptedLLM(["Answer from the fallback model."], loop=True)
    if live_mode():
        backup = get_llm()
    fb = FallbackLLM(primary, backup, ResilientCaller(max_retries=1, sleep=lambda s: None))
    print("fallback:", fb.chat([{"role": "user", "content": "Say hello in five words."}]).content,
          fb.served_by)

    spin = ScriptedLLM([LLMReply(tool_calls=[ToolCall("search", {"q": "same"})])], loop=True,
                       tokens_per_call=(3000, 200))
    answer, reason = guarded_loop(spin, [{"role": "user", "content": "find it"}],
                                  BudgetGuard(max_steps=10, max_tokens=10_000),
                                  lambda r: [tool_result_message(c, "no results") for c in r.tool_calls])
    print(f"runaway loop stopped: reason={reason} after {len(spin.calls)} LLM calls")
