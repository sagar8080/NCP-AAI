---
id: D02-LAB02
title: "Resilient tool executor: backoff, idempotency, circuit breaker, fallback, budgets"
subtopics: [D2.4, D2.10]
minutes: 55
live: optional
---
# Lab 2 · Resilient tool executor: backoff, idempotency, circuit breaker, fallback, budgets

## Goal

Build the reliability layer every production agent needs, and make it testable by injecting time (`sleep`, `clock`) and randomness (`rng`). The layer has five parts:

- **Exponential backoff with full jitter**, and a classifier that retries only transient errors.
- A **circuit breaker** (CLOSED → OPEN → HALF_OPEN) that fails fast during outages.
- **Idempotency keys** so a retried or model-re-issued `create_refund` refunds once.
- A **fallback LLM** that takes over on *availability* failures only.
- A **budget guard** that stops a runaway loop on max steps, token budget, wall-clock deadline or cancellation.

## Exam mapping

- D2.4: which errors to retry (429/5xx/timeouts, not 400/401/403/404/422), why jitter prevents thundering herds, why retries of non-idempotent writes need idempotency keys, what the breaker's HALF_OPEN state is for, and when a fallback model is appropriate.
- D2.10: max-iterations alone doesn't bound cost (tokens per step grow). Deadlines and cancellation are separate guards, and a graceful stop returns a reason rather than crashing.

## Setup

```bash
cd course && pip install -r labs_common/requirements.txt
cd D02-agent-development/labs/lab02_resilient_executor
```

## Steps

1. **TODO 1, `backoff_delays`**: one delay per retry, `Uniform(0, min(cap, base·2^i))`.
2. **TODO 2, `is_retryable`**: `TimeoutError`, `ConnectionError`, or a `ToolError` whose status is in `RETRYABLE_STATUS`. Everything else is not retryable.
3. **TODO 3a–c, `CircuitBreaker`**: implement `allow` (OPEN → HALF_OPEN after `cooldown`), `record_success` (→ CLOSED, reset) and `record_failure` (→ OPEN at the threshold, or immediately when a HALF_OPEN probe fails).
4. **TODO 4, `make_idempotency_key`**: hash `run_id`, the tool name and **canonical** JSON of the arguments (sorted keys; `50.0` → `50`).
5. **TODO 5, `ResilientCaller.call`**: return the stored result for a known idempotency key *without* calling the dependency. Raise `CircuitOpenError` if the breaker refuses. Retry retryable errors with the jittered delays through the injected `sleep`. Record one breaker failure when the call finally fails (or on a non-retryable error). On success, record it and store the result under the key.
6. **TODO 6, `FallbackLLM.chat`**: call the primary through the caller. On `CircuitOpenError`, or a retryable error that survived retries, use the fallback and log it in `served_by`. Re-raise non-retryable errors.
7. **TODO 7a–b, `BudgetGuard`**: `charge` adds one step and the token usage. `check` raises `BudgetExceeded` with reason `cancelled`, `max_steps`, `max_tokens` or `deadline`. `guarded_loop` (provided) turns that into a graceful `(None, reason)`.

## Run & grade

```bash
cd course
LAB_TARGET=starter python -m pytest D02-agent-development/labs/lab02_resilient_executor
python -m pytest D02-agent-development/labs/lab02_resilient_executor
cd D02-agent-development/labs/lab02_resilient_executor && PYTHONPATH=../../.. python solution.py
```

The demo prints a jittered delay schedule, a refund that survives two 503s and is **not** duplicated when re-issued with `amount: 50.0`, a CRM breaker tripping to OPEN and failing fast, a fallback serving a request when the primary endpoint is down, and a runaway tool loop stopped by the token budget.

## Live mode

With `NVIDIA_API_KEY` (or `NIM_BASE_URL`) set, the demo's fallback model is a real NIM endpoint while the primary is a simulated outage:

```bash
export NVIDIA_API_KEY=nvapi-...
PYTHONPATH=../../.. python solution.py
```

To see real retry behaviour, point `NIM_BASE_URL` at a port where nothing listens (connection errors are retryable) and wrap `get_llm().chat` in `ResilientCaller`. Watch the attempts and the delays. Compare with NeMo Agent Toolkit's own `num_retries` / `retry_on_status_codes` on its `nim` LLM config, and remember to retry at **one** layer only.

## Checkpoints

1. Why does the caller record *one* breaker failure per exhausted call instead of one per attempt? What changes if you count per attempt?
2. The idempotency store here is a `dict`. What breaks when the agent service runs on three replicas behind a load balancer?
3. Why must `FallbackLLM` not fall back on a 400 "context length exceeded"? What should happen instead?
4. In `test_budget_guard…`, why does the token budget trip after 4 calls while max-steps would have allowed 50?

## Stretch goals

- Honour a `Retry-After` value on 429 errors (add a `retry_after` attribute to `ToolError`) instead of the computed delay.
- Add a *total* retry-time budget (for example 10 s) on top of the attempt count.
- Implement "decorrelated jitter" (`delay = min(cap, uniform(base, prev*3))`) and compare the spread with full jitter over 1,000 simulated clients.
- Translate your settings into NeMo Agent Toolkit middleware YAML (`_type: circuit_breaker` with `failure_threshold`/`cooldown_period`, `_type: timeout`). See Lesson 5.
