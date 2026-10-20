---
id: D02-L03
title: "Resilient Tool Execution and Loop Guards"
subtopics: [D2.4, D2.10]
minutes: 40
---
# Resilient Tool Execution and Loop Guards

> After this lesson you can decide which failures to retry and how (exponential backoff with jitter), when a write needs an idempotency key, when a circuit breaker or fallback model is the right tool, and how to bound an agent run with timeouts, cancellation, max-iterations and token/cost budgets.

## Scope and prerequisites

**Prerequisites:** Tool invocation, validation and side-effect classification. Preparatory readings: [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](01-function-calling-and-tool-prompts.md); [D02-L02 · Structured Output, Guided Decoding and Validation](02-structured-output-and-validation.md).

**Official study-guide objective references:** 2.4, 2.5. **Local course tags:** D2.4, D2.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Classify before you retry
2. Exponential backoff with jitter
3. Idempotency keys
4. Circuit breaker
5. Fallback models
6. Loop guards: timeouts, cancellation, iterations, budgets
7. Streaming

## Problem and design context

An agent run is a chain of network calls: LLM, tools, LLM, tools. If each call succeeds 99% of the time, a 20-call run succeeds only about 82% of the time. Agents also add two failure modes that plain services rarely have. A model can **retry a side effect on its own** (it re-issues `create_refund` because it didn't "see" the first result). And the loop can **run away**, spending tokens with no progress. Resilience engineering for agents means solid classic patterns (retries, idempotency, circuit breakers, fallbacks) plus hard guards on the loop (timeouts, cancellation, iteration and budget caps). The exam probes the details: which errors are retryable, why jitter matters, why retries without idempotency are dangerous, and what a circuit breaker's half-open state is for.

## Classify before you retry

| Failure | Retry? | Why |
|---|---|---|
| HTTP 429 (rate limited) | Yes, with backoff; honour `Retry-After` if present | Transient capacity limit |
| HTTP 500/502/503/504, connection reset, read timeout | Yes, bounded | Usually transient |
| HTTP 400/422 (bad request, validation) | **No** | Same input fails again. Return the error to the model so it can fix the arguments |
| HTTP 401/403 | **No** | Credentials or permission problem. Retrying can lock accounts |
| HTTP 404 | Usually no | The resource doesn't exist. Tell the model |
| Business error ("insufficient funds") | No | It's an answer, not a fault |
| Timeout on a **non-idempotent write** | Only with an idempotency key | The first attempt may have succeeded |

## Exponential backoff with jitter

Retry delays grow geometrically, `base · 2^attempt`, capped at `cap`. Without **jitter**, every client that failed at the same moment retries at the same moment, and the synchronized "thundering herd" knocks the recovering service over again. "Full jitter" draws each delay uniformly from `[0, min(cap, base·2^attempt)]`, which spreads retries out and has been shown to reduce total work under contention.

```text
attempt:        0        1         2           3
no jitter:   |--1s--|---2s---|-----4s-----|--------8s--------|   all clients in lockstep
full jitter: |r∈[0,1)| r∈[0,2) | r∈[0,4)   | r∈[0,8)          |   clients spread out
```

```python
import random

def backoff_delays(max_retries: int, base: float = 0.5, cap: float = 8.0,
                   rng: random.Random | None = None) -> list[float]:
    rng = rng or random.Random()
    return [rng.uniform(0, min(cap, base * 2 ** i)) for i in range(max_retries)]
```

Keep the retry budget small (2–5 attempts) and bound the total elapsed time. Retries multiply load, and an agent step's latency budget is finite. Retry at **one** layer only. If the HTTP client, the tool wrapper and the agent framework each retry 3 times, one failing call becomes 27 requests.

## Idempotency keys

A write is **idempotent** if repeating it has the same effect as doing it once. `PUT /orders/A1/status=shipped` is idempotent. `POST /refunds` is not. Two sources of duplicates exist in agents:

1. **Transport retries**: the request succeeded but the response was lost (a timeout), so the client retries.
2. **Model re-issue**: the LLM calls the same write tool again, because a long history hid the first result or a replan repeated the step.

An **idempotency key** is a client-generated unique token sent with the write. The server (or your tool wrapper) stores `key → result`, and a repeated key returns the stored result without re-executing. Derive the key from **what makes the operation the same**, for example `hash(run_id, tool_name, canonical_json(args))`. Then transport retries *and* a model re-issue of the identical call within the run deduplicate, while a genuinely new request gets a new key. Store keys with a TTL. Keys can only cover what you can compare: if the model changes an argument ("amount": 50 → 50.0), canonicalize before hashing.

## Circuit breaker

Retries help with brief blips. They make sustained outages worse. A **circuit breaker** wraps a dependency and tracks failures:

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> OPEN: consecutive failures >= threshold
    OPEN --> HALF_OPEN: cooldown elapsed
    HALF_OPEN --> CLOSED: probe succeeds
    HALF_OPEN --> OPEN: probe fails
    OPEN --> OPEN: call rejected immediately (fail fast)
```

- **CLOSED**: calls pass. Failures are counted.
- **OPEN**: calls fail **immediately** without touching the dependency. This protects the dependency, saves latency and gives the agent a fast, clear signal ("service unavailable, use an alternative or tell the user").
- **HALF_OPEN**: after a cooldown, let a limited probe through. On success close the breaker, on failure re-open it.

For an agent, the breaker's fast failure is an *observation*. The model can switch to another tool or answer with partial information, where a hanging retry would burn the step's time budget.

## Fallback models

LLM calls fail too: rate limits, endpoint outages, context-length errors. A **fallback chain** routes to an alternative when the primary is unavailable, for example a self-hosted NIM first, then a hosted endpoint or a smaller model. Design rules:

- Fall back on *availability* errors (5xx, timeouts, open breaker), **not** on 400s. A malformed request fails everywhere.
- The fallback must support the features the step uses (tool calling, guided decoding, context length). Otherwise it fails differently.
- Log which model served each step. Quality differs, so evaluation and tracing must record the actual model (D8).
- Context-length errors call for *compaction* (Lesson 4) or a longer-context model, not a retry.

## Loop guards: timeouts, cancellation, iterations, budgets

```text
          ┌─────────────── run deadline (wall clock, e.g. 60 s) ────────────────┐
 request ─▶ step 1: LLM(timeout 20s) → tools(timeout 10s each) → step 2 … step N ─▶ answer
          │  checks before each step: cancelled? steps < max? tokens < budget?   │
          │                           cost < budget? deadline not passed?        │
          └──────────────── on breach: stop, return best partial + reason ──────┘
```

- **Per-call timeouts** on every LLM and tool call. A missing timeout is how one hung socket stalls a whole run.
- **Run deadline**: a wall-clock budget for the whole task. Per-call timeouts alone don't bound total time.
- **Max iterations / max tool calls**: the classic guard against ReAct loops that repeat the same call. Also detect *no progress*, such as the same tool with the same args twice in a row.
- **Token and cost budgets**: sum `usage.prompt_tokens + completion_tokens` per step. Prompt tokens grow with history, so cost per step rises over the run.
- **Cancellation**: the user closes the tab or an upstream supervisor aborts. Propagate a cancel signal (for example `asyncio` task cancellation or a shared event) so in-flight LLM streams and tool calls stop. Otherwise you keep paying for work nobody will read. Cancellation must not leave half-done writes. Make writes atomic or compensatable.
- **Graceful stop**: when a guard trips, return a clear partial result ("I checked X and Y; Z timed out"), not an exception and not silence. A common pattern gives the model one final `tool_choice: "none"` turn to summarize.

## Streaming

Streaming (`stream=True`, server-sent events) sends tokens as they are generated. It improves *perceived* latency (time to first token) and enables progress UX (D10). For agents:

- You can stream the **final answer** to the user while intermediate steps run unstreamed, or stream step events ("calling get_order…").
- Tool-call arguments arrive as **fragments** across chunks. Accumulate them by call index/ID and parse only when the stream finishes.
- Streaming doesn't reduce total generation time or cost. Timeouts must cover the whole stream, not just the first byte.
- Cancelling a stream (closing the connection) is how you stop generation early and stop paying for tokens.

## Implementation walkthrough

A composed tool caller: breaker check → idempotency cache → retry with jittered backoff → record outcome.

```python
class ResilientCaller:
    def __init__(self, breaker, store, max_retries=3, sleep=time.sleep, rng=None):
        self.breaker, self.store, self.max_retries = breaker, store, max_retries
        self.sleep, self.rng = sleep, rng or random.Random()

    def call(self, fn, args: dict, *, idempotency_key: str | None = None):
        if idempotency_key and idempotency_key in self.store:       # replay: no side effect
            return self.store[idempotency_key]
        if not self.breaker.allow():
            raise CircuitOpenError("dependency unavailable; try an alternative")
        delays = backoff_delays(self.max_retries, rng=self.rng)
        for attempt in range(self.max_retries + 1):
            try:
                result = fn(**args)
            except Exception as e:
                if not is_retryable(e) or attempt == self.max_retries:
                    self.breaker.record_failure()
                    raise
                self.sleep(delays[attempt])
                continue
            self.breaker.record_success()
            if idempotency_key:
                self.store[idempotency_key] = result
            return result
```

Design notes:

- `sleep` and `rng` are injected so the logic is testable without real waiting (Lab 2 does exactly this).
- The breaker records *one* failure per exhausted call, not per attempt. Counting per attempt trips breakers too eagerly. Either convention works if you are consistent about it.
- The idempotency store must be shared by every worker that can execute the tool (Redis or a database, D4.7), not held in process memory, or a retry landing on another replica duplicates the write.

A budget guard for the loop:

```python
@dataclass
class BudgetGuard:
    max_steps: int = 8
    max_tokens: int = 20_000
    deadline_s: float = 60.0
    clock: Callable[[], float] = time.monotonic
    cancelled: threading.Event = field(default_factory=threading.Event)

    def start(self): self.t0, self.steps, self.tokens = self.clock(), 0, 0
    def charge(self, usage: dict):
        self.steps += 1
        self.tokens += usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0)
    def check(self):
        if self.cancelled.is_set():           raise BudgetExceeded("cancelled")
        if self.steps >= self.max_steps:      raise BudgetExceeded("max_steps")
        if self.tokens >= self.max_tokens:    raise BudgetExceeded("max_tokens")
        if self.clock() - self.t0 > self.deadline_s: raise BudgetExceeded("deadline")
```

## NVIDIA implementation

- **NeMo Agent Toolkit LLM clients** include a retry mixin. The `nim` and `openai` LLM configs accept `do_auto_retry` (default true), `num_retries` (default 5, documented as the maximum total number of attempts including the first call), `retry_on_status_codes` (default 429, 500, 502, 503, 504) and `retry_on_errors` (error substrings). 4xx client errors other than 429 are not retried by default.
- **NeMo Agent Toolkit middleware** wraps functions (and, for dynamic middleware, LLM calls) declaratively. Built-in middleware includes `_type: timeout` (`timeout`, optional `timeout_message`, enforced across a whole stream rather than per chunk) and `_type: circuit_breaker` (`failure_threshold`, `cooldown_period`, `half_open_success_threshold`, `probe_timeout`, `circuit_breaker_message`) with CLOSED/OPEN/HALF_OPEN states. You declare middleware in a top-level `middleware:` section and attach it with `middleware: [name, ...]` on a function or function group (Lesson 5 shows the YAML).
- **Agent loop caps**: `react_agent` has `max_tool_calls` (default 15), `tool_call_max_retries` and `parse_agent_response_max_retries`. `tool_calling_agent` has `max_iterations` (default 15) and `handle_tool_errors`. The `mcp_client` function group has `tool_call_timeout` and reconnect settings with backoff (`reconnect_initial_backoff`, `reconnect_max_backoff`, `reconnect_max_attempts`).
- **NIM** endpoints are OpenAI-compatible, so they return standard HTTP status codes (including 429 when rate-limited on hosted endpoints) and support `stream=True`. Your retry classification works unchanged.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Retry + exponential backoff + jitter | Transient 429/5xx/timeouts on idempotent calls | 4xx validation/auth errors; non-idempotent writes without keys | Adds tail latency; multiplies load if layered |
| Idempotency key | Any write that may be retried or re-issued by the model | Pure reads (unnecessary) | Key store (shared, TTL) |
| Circuit breaker | Dependency may suffer sustained outages; you have an alternative or can degrade | Single call per run with no alternative (just fail) | Near zero; fast failure reduces latency |
| Fallback model | Availability SLO over a single endpoint | Fallback lacks required features; quality drop unacceptable without disclosure | Double configuration and evaluation |
| Per-call timeout | Always | Never omit | None |
| Max iterations / tool calls | Always, sized from observed trajectories (p99 steps + margin) | Too tight (cuts legitimate long tasks) | None |
| Token/cost budget | Multi-tenant or pay-per-token deployments | Nothing; at least alert | Needs usage accounting |
| Streaming | User-facing answers; long generations; progress UX | Machine-to-machine steps that parse whole outputs | Same tokens; better TTFT |

## Exam distinctions

- **"Retry every failure three times."** Don't retry 400/401/403/422. They fail deterministically, and auth retries can lock accounts. Return validation errors to the model instead.
- **"Exponential backoff is enough."** Without jitter, clients retry in lockstep and cause thundering herds.
- **"Retries are safe because the tool is called with the same arguments."** For a non-idempotent write, a timed-out attempt may already have succeeded. You need an idempotency key.
- **"A circuit breaker retries more intelligently."** It does the opposite: it *stops* calling a failing dependency and fails fast. HALF_OPEN lets a probe through to test recovery.
- **"Fall back to another model on any error."** Fall back on availability errors only. Bad requests and context-length errors need a fix, not a different model.
- **"Max-iterations alone bounds cost."** Prompt tokens grow each step, and one step can be huge. Add token/cost budgets and a wall-clock deadline.
- **"Streaming reduces cost and total latency."** It improves time-to-first-token and UX. The total tokens and generation time are unchanged.
- **"Retrying at every layer increases reliability."** Layered retries multiply attempts (3×3×3 = 27) and amplify outages. Retry at one layer.

## Technical self-assessment

1. A `create_refund` call times out after 10 s. The payments API has no idempotency support. What should the agent runtime do?
   <details><summary>Answer</summary>Don't blindly retry. First check whether the refund happened (read back by a client reference or order ID). Otherwise wrap the tool with your own idempotency record keyed by `(run_id, tool, canonical args)`, and prefer an API or wrapper that accepts a client-supplied reference. If the outcome stays unknown, escalate to a human rather than risk a double refund.</details>
2. During an outage of a CRM tool, each agent run waits 3 × 20 s on retries before failing, and threads pile up. Which pattern fixes this, and what does the agent see?
   <details><summary>Answer</summary>A circuit breaker around the CRM tool. After the failure threshold it opens and rejects calls immediately, and the agent receives a fast "CRM unavailable" observation it can work around. After the cooldown, a half-open probe tests recovery.</details>
3. An agent's cost per run spikes although the max-iterations cap (10) is never hit. What is the likely cause and the missing guard?
   <details><summary>Answer</summary>The token count per step grows (long tool outputs accumulating in history), so cost scales with history length rather than step count. Add a token/cost budget per run and compact tool outputs (Lesson 4).</details>

## Applied exam analysis

**Existing course bank Q5 · D2.4.** A tool client retries failed calls up to 4 times with exponential backoff: base delay 1 s, multiplier 2, no cap. It uses "full jitter", which draws each actual delay uniformly between 0 and the computed delay. Ignoring the duration of the calls themselves, what is the maximum total backoff wait, and what does full jitter contribute?

- **A.** 15 s maximum (1 + 2 + 4 + 8). Jitter spreads retries out so clients don't hit the recovering service in synchronized waves
- **B.** 8 s maximum (the last delay only). Jitter raises the maximum so that slow services get more time to recover
- **C.** 31 s maximum (1 + 2 + 4 + 8 + 16). Jitter makes the total wait deterministic so that it can be budgeted
- **D.** 15 s maximum (1 + 2 + 4 + 8). Jitter gives each client a unique retry slot, so collisions between clients cannot happen

**Answer: A.** Four retries wait 1, 2, 4 and 8 s at most, 15 s in total. Full jitter can only shorten each wait, so the maximum stays at 15 s. Its purpose is to desynchronize clients so that retries don't arrive as a thundering herd.

- **B:** Waits add up across retries. Jitter as described can only lower each delay, never raise it.
- **C:** That counts a fifth retry. Jitter also makes waits random, not deterministic.
- **D:** The arithmetic is right, but jitter lowers the probability of collisions. It does not assign unique slots or guarantee zero collisions.

## References

- NeMo Agent Toolkit, Middleware (timeout, circuit breaker): https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/middleware.html
- NeMo Agent Toolkit, MCP client configuration (timeouts and reconnect backoff): https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html
- NeMo Agent Toolkit, Tool Calling Agent (`max_iterations`, `handle_tool_errors`): https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/tool-calling-agent/index.html
- AWS Architecture Blog, "Exponential Backoff And Jitter": https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
- Martin Fowler, "CircuitBreaker": https://martinfowler.com/bliki/CircuitBreaker.html
- Stripe API, Idempotent requests: https://docs.stripe.com/api/idempotent_requests
- IETF draft, The Idempotency-Key HTTP Header Field: https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/
