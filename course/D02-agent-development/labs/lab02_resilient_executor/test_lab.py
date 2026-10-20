from labs_common.testing import load_target
lab = load_target(__file__)

import random

import pytest

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, tool_result_message


def test_full_jitter_delays_are_bounded_capped_and_spread():
    rng = random.Random(0)
    delays = lab.backoff_delays(6, base=0.5, cap=4.0, rng=rng)
    assert len(delays) == 6
    for i, d in enumerate(delays):
        assert 0.0 <= d <= min(4.0, 0.5 * 2 ** i)          # exponential ceiling, capped
    # jitter: two clients that failed together must not retry in lockstep
    a = lab.backoff_delays(4, rng=random.Random(1))
    b = lab.backoff_delays(4, rng=random.Random(2))
    assert a != b
    many = [lab.backoff_delays(3, rng=random.Random(s))[2] for s in range(50)]
    assert len({round(x, 3) for x in many}) > 25               # not a fixed schedule


def test_retry_classification():
    assert lab.is_retryable(lab.ToolError(429))
    assert lab.is_retryable(lab.ToolError(503))
    assert lab.is_retryable(TimeoutError())
    for status in (400, 401, 403, 404, 422):
        assert not lab.is_retryable(lab.ToolError(status))
    assert not lab.is_retryable(ValueError("bug"))


def test_retries_transient_then_succeeds_but_never_retries_400():
    slept = []
    caller = lab.ResilientCaller(max_retries=3, sleep=slept.append, rng=random.Random(3))
    api = lab.FlakyPaymentsAPI(failures=2)
    out = caller.call(api.refund, {"order_id": "A1", "amount": 10})
    assert out["amount"] == 10 and caller.attempts == 3 and len(slept) == 2

    calls = []

    def bad_request():
        calls.append(1)
        raise lab.ToolError(400, "amount must be positive")

    caller2 = lab.ResilientCaller(max_retries=3, sleep=slept.append)
    with pytest.raises(lab.ToolError):
        caller2.call(bad_request, {})
    assert len(calls) == 1                                     # deterministic error: no retry


def test_idempotency_key_prevents_duplicate_side_effects():
    api = lab.FlakyPaymentsAPI(failures=0)
    caller = lab.ResilientCaller(sleep=lambda s: None)
    k1 = lab.make_idempotency_key("run-1", "create_refund", {"order_id": "A1", "amount": 50})
    k2 = lab.make_idempotency_key("run-1", "create_refund", {"amount": 50.0, "order_id": "A1"})
    k3 = lab.make_idempotency_key("run-1", "create_refund", {"order_id": "A1", "amount": 60})
    assert k1 == k2 and k1 != k3                               # canonical: order + 50 vs 50.0
    assert k1 != lab.make_idempotency_key("run-2", "create_refund", {"order_id": "A1", "amount": 50})
    r1 = caller.call(api.refund, {"order_id": "A1", "amount": 50}, idempotency_key=k1)
    r2 = caller.call(api.refund, {"order_id": "A1", "amount": 50.0}, idempotency_key=k2)
    assert r1 == r2 and api.refunds_issued == 1
    caller.call(api.refund, {"order_id": "A1", "amount": 60}, idempotency_key=k3)
    assert api.refunds_issued == 2


def test_circuit_breaker_opens_fails_fast_half_opens_and_recovers():
    now = [0.0]
    br = lab.CircuitBreaker(failure_threshold=2, cooldown=30.0, clock=lambda: now[0])
    caller = lab.ResilientCaller(breaker=br, max_retries=0, sleep=lambda s: None)
    hits = []

    def down():
        hits.append(1)
        raise lab.ToolError(503)

    for _ in range(2):
        with pytest.raises(lab.ToolError):
            caller.call(down, {})
    assert br.state == br.OPEN
    with pytest.raises(lab.CircuitOpenError):
        caller.call(down, {})
    assert len(hits) == 2                                      # OPEN: dependency not touched

    now[0] = 31.0                                              # cooldown elapsed -> one probe
    with pytest.raises(lab.ToolError):
        caller.call(down, {})
    assert br.state == br.OPEN and len(hits) == 3              # failed probe re-opens

    now[0] = 62.0
    assert caller.call(lambda: "ok", {}) == "ok"
    assert br.state == br.CLOSED and br.failures == 0


def test_fallback_on_availability_errors_only():
    class Down:
        def chat(self, messages, tools=None, **kw):
            raise lab.ToolError(503)

    class BadRequest:
        def chat(self, messages, tools=None, **kw):
            raise lab.ToolError(400, "context too long")

    backup = ScriptedLLM(["from backup"], loop=True)
    fb = lab.FallbackLLM(Down(), backup, lab.ResilientCaller(max_retries=1, sleep=lambda s: None))
    assert fb.chat([{"role": "user", "content": "hi"}]).content == "from backup"
    assert fb.served_by == ["fallback"]

    fb2 = lab.FallbackLLM(BadRequest(), backup, lab.ResilientCaller(sleep=lambda s: None))
    with pytest.raises(lab.ToolError):
        fb2.chat([{"role": "user", "content": "hi"}])          # 400 would fail on any model


def test_budget_guard_stops_runaway_loop_on_steps_tokens_deadline_and_cancel():
    def spin(messages, tools_):  # fresh reply each call (ScriptedLLM fills in usage per reply)
        return LLMReply(tool_calls=[ToolCall("search", {"q": "same"})])

    def tools(reply):
        return [tool_result_message(c, "no results") for c in reply.tool_calls]

    llm = ScriptedLLM([spin], loop=True, tokens_per_call=(100, 10))
    ans, reason = lab.guarded_loop(llm, [{"role": "user", "content": "x"}],
                                   lab.BudgetGuard(max_steps=4, max_tokens=10**9), tools)
    assert (ans, reason) == (None, "max_steps") and len(llm.calls) == 4

    llm = ScriptedLLM([spin], loop=True, tokens_per_call=(3000, 200))
    _, reason = lab.guarded_loop(llm, [{"role": "user", "content": "x"}],
                                 lab.BudgetGuard(max_steps=50, max_tokens=10_000), tools)
    assert reason == "max_tokens" and len(llm.calls) == 4      # 4 * 3200 >= 10_000

    now = [0.0]

    def slow_tools(reply):
        now[0] += 25.0
        return tools(reply)

    llm = ScriptedLLM([spin], loop=True)
    _, reason = lab.guarded_loop(llm, [{"role": "user", "content": "x"}],
                                 lab.BudgetGuard(max_steps=50, deadline_s=60, clock=lambda: now[0]),
                                 slow_tools)
    assert reason == "deadline" and len(llm.calls) == 3

    g = lab.BudgetGuard()
    g.cancelled.set()
    llm = ScriptedLLM(["never"])
    _, reason = lab.guarded_loop(llm, [{"role": "user", "content": "x"}], g, tools)
    assert reason == "cancelled" and llm.calls == []
