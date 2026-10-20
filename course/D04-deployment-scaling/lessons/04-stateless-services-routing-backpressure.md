---
id: D04-L04
title: "Scalable Agent Services: Externalized State, Model Routing and Backpressure"
subtopics: [D4.7, D4.8, D4.9]
minutes: 45
---
# Scalable Agent Services: Externalized State, Model Routing and Backpressure

> After this lesson you can design the agent tier so any replica can serve any step, send each LLM call to the cheapest model that can handle it, and keep bursty agent traffic from collapsing the model tier.

## Scope and prerequisites

**Prerequisites:** Workflow persistence, concurrency and serving bottlenecks. Preparatory readings: [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](../../D01-agent-architecture/lessons/05-graph-orchestration-and-durable-agents.md); [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](02-inference-metrics-and-batching.md).

**Official study-guide objective references:** 1.8, 4.1, 4.4, 4.5, 8.5. **Local course tags:** D4.7, D4.8, D4.9. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Reference architecture
2. Stateless agent services with externalized state
3. Session affinity: an optimization, not a crutch
4. Multi-model routing and cascades
5. Rate limiting, backpressure and queueing

## Problem and design context

An agent service is not a single inference call. One user request can fan out into 5–20 model calls, several tool calls, and minutes of wall-clock time. Three properties then decide whether it scales:
- **Where state lives.** If conversation history, plans and checkpoints live in a pod's memory, you can't scale in, roll out, or survive a crash without losing sessions.
- **Which model answers each call.** If every step goes to the largest model, cost and latency scale with steps × big-model price.
- **What happens at overload.** Agents amplify load: one burst of user requests becomes a much larger burst of LLM calls, and naive retries multiply it again. Without limits and bounded queues, latency rises for everyone and the system tips over.

## Reference architecture

```mermaid
flowchart LR
  U[Clients] --> G[API gateway<br/>authN, per-tenant token-rate limits,<br/>429 / 503 + Retry-After]
  G --> A1[Agent pod 1<br/>stateless]
  G --> A2[Agent pod N<br/>stateless]
  A1 & A2 <--> S[(State store<br/>Redis: sessions, short-term memory, locks<br/>Postgres: checkpoints, audit, long-term)]
  A1 & A2 --> R{Model router /<br/>cascade}
  R --> SM[Small-model NIM pool]
  R --> LM[Large-model NIM pool]
  A1 & A2 --> T[Tools / MCP servers]
  A1 & A2 -. async long jobs .-> Q[(Job queue)] --> W[Worker pods pull at capacity]
```

## Stateless agent services with externalized state
A **stateless** agent pod keeps nothing between requests that it can't rebuild from the store. Each step:
1. **Load** session state (messages, plan, scratchpad, tool results) by `session_id` from the store.
2. **Run** one step (LLM call → tool call).
3. **Persist** the new state (a checkpoint) *before* acknowledging, with a version check to prevent lost updates.

What goes where:
- **Redis (or similar)** for hot, short-lived state: session transcript, working memory, rate-limit counters, distributed locks. Use TTLs.
- **Postgres or another durable store** for checkpoints of long-running/HITL workflows, audit trails and long-term memory.
- **Object storage** for large artifacts (files, reports). Keep references in state, not blobs.

Benefits: any pod can resume any session, which enables HPA scale-in, rolling and canary deploys, and crash recovery from the last checkpoint. Two correctness details matter:
- **Idempotency for side effects.** A step may be retried after a crash between "tool executed" and "checkpoint saved". Pass an idempotency key (e.g., `session_id:step_no`) to side-effecting tools so the retry does not double-book or double-charge.
- **Concurrent writers.** Two requests for the same session can land on two pods. Use optimistic concurrency (a version field, compare-and-set) or a per-session lock.

## Session affinity: an optimization, not a crutch
**Sticky sessions** (routing a session to the same pod) are tempting. They let pods cache state in memory, and on the *model* tier they raise prefix-cache hit rates, because the same replica already holds that conversation's KV blocks. But affinity used as a *correctness* requirement brings back every problem of in-memory state: uneven load, blocked scale-in, and lost sessions when the pod dies.

Rule: **the agent tier must be correct without affinity.** Use affinity (consistent hashing on `session_id`, or a KV-aware router) only as a performance hint at the model tier, and make sure it degrades gracefully when a replica disappears. Long-lived streaming connections (SSE/WebSocket) pin a client to a pod for the connection's lifetime; the *session state* must still be external so a reconnect can land anywhere.

## Multi-model routing and cascades
Most agent steps don't need the frontier model. Extracting tool arguments, classifying intent, summarizing a tool result or reformatting JSON are easy. Planning, multi-hop reasoning and final synthesis may be hard.

| Pattern | Decision made | Extra cost | Best for |
|---|---|---|---|
| **Static per-step assignment** | At design time (planner = large, extractor = small) | None | Agents with well-defined step types |
| **Router** (rules, classifier, embedding similarity, small LLM) | **Before** any generation, from the input | A classifier call (cheap) | Mixed traffic where difficulty is predictable from the prompt |
| **Cascade** | **After** the small model answers, from a verifier/confidence | The failed small call's cost and latency on escalations | Difficulty that only shows in the output (schema fails, tests fail, low confidence) |
| **Fallback** | After an *error* (timeout, 5xx, rate limit) | Retry latency | Availability, not quality |

The cascade pays off only when escalations are rare enough. With small-call cost `c_s`, large-call cost `c_L` and escalation rate `p`:

```text
cascade cost = c_s + p · c_L  <  c_L   ⇔   p < 1 − c_s / c_L
e.g. c_s = 0.1 · c_L  →  profitable only while fewer than 90 % of requests escalate
latency: escalated requests pay BOTH calls, so watch p95 when p grows
```
The escalation signal matters most. Self-reported confidence is weak and poorly calibrated. Prefer **verifiers**: JSON schema validation of tool calls, unit tests for code, groundedness checks against retrieved passages, or a reward/judge model. Calibrate thresholds on labelled traffic.

## Rate limiting, backpressure and queueing
- **What to limit.** Requests per minute *and* **tokens** per minute (one agent request can be 40k tokens) *and* concurrent in-flight requests, per tenant and globally.
- **Token bucket.** A capacity *B* (burst) refills at rate *r*. Well-behaved bursts are allowed, sustained excess is not. A leaky bucket smooths output to a constant rate. Fixed windows are simple but allow 2× bursts at window edges.
- **Bounded queues.** A queue in front of a saturated server only adds latency. Past a small depth, reject early (fail fast) so accepted requests still meet the SLO. That is **backpressure**: telling upstream to slow down instead of absorbing unbounded work.
- **Status codes.** **429 Too Many Requests** means *this client* exceeded its quota. **503 Service Unavailable** means the *service* is saturated. Both should carry **Retry-After**.
- **Client behaviour.** Exponential backoff **with jitter**, honouring Retry-After, with a retry budget. Synchronized retries without jitter create retry storms.
- **Agent-level budgets.** Max steps, max tokens and a deadline per task, propagated into every call (don't start a 30 s LLM call with 2 s of deadline left). These cap the amplification factor.
- **Priorities and async.** Shed batch/offline work before interactive work. Move long agent jobs to a queue with pull-based workers: workers take work only when they have capacity, which is backpressure by construction. Scale workers on queue lag.

## Implementation walkthrough

### Stateless step with Redis and optimistic concurrency
```python
import json, redis
r = redis.Redis(host="redis", decode_responses=True)

def run_step(session_id: str, user_msg: str, llm, tools) -> str:
    key = f"sess:{session_id}"
    with r.pipeline() as p:
        while True:
            try:
                p.watch(key)                                   # optimistic lock
                state = json.loads(p.get(key) or '{"v":0,"messages":[]}')
                state["messages"].append({"role": "user", "content": user_msg})
                reply = llm.chat(state["messages"], tools=tools)   # pure function of state
                state["messages"].append(reply.to_message())
                state["v"] += 1
                p.multi()
                p.set(key, json.dumps(state), ex=3600)         # TTL for hot session state
                p.execute()                                     # fails if someone else wrote
                return reply.content or ""
            except redis.WatchError:
                continue                                       # reload and retry
```
In practice you would not re-run the LLM on a conflict. Take a per-session lock, or queue per session, when steps are expensive. The point is that the pod holds nothing.

### Routing per step in NeMo Agent Toolkit
NeMo Agent Toolkit workflows declare several models under `llms:`, and each agent or function refers to one by name. That makes static per-step assignment a config change:
```yaml
llms:
  planner_llm:
    _type: nim
    model_name: meta/llama-3.3-70b-instruct
  worker_llm:
    _type: nim
    model_name: meta/llama-3.1-8b-instruct
workflow:
  _type: react_agent
  llm_name: planner_llm
  tool_names: [search, summarize]   # defined under functions: (omitted); a function that
                                    # calls an LLM names worker_llm via its own llm_name
```
Serve the workflow with `nat serve` behind the gateway, and scale that service independently of the NIM pools it calls.

### Admission control at the edge
```python
bucket = tenant_buckets[tenant]                  # rate r tokens/s, burst B
if len(queue) >= MAX_QUEUE:
    return 503, {"Retry-After": est_drain_seconds()}    # saturated: shed load
ok, wait = bucket.try_take(estimated_tokens(req))       # prompt + max_tokens × expected steps
if not ok:
    return 429, {"Retry-After": ceil(wait)}             # this tenant is over quota
queue.put(req); return 202
```
Lab 3 implements this admission controller, a token bucket with an injectable clock, and a small→large cascade that counts the failed small call's cost.

## NVIDIA implementation
- **NIM** endpoints are OpenAI-compatible, so routers, gateways and cascades can swap models by changing `base_url`/`model` without code changes. NIM reports its own backlog (`num_requests_waiting`) and KV pressure (`gpu_cache_usage_perc`) for autoscaling and load-aware routing.
- **NVIDIA AI Blueprint: LLM Router** is an OpenAI-API-compliant proxy (a drop-in replacement for OpenAI-based apps). It classifies each prompt, by task or by complexity, using the NeMo Curator Prompt Task and Complexity Classifier, and forwards it to the configured model for that class. It is a router in the table's sense: it decides before generation.
- **NeMo Agent Toolkit** supports multiple named `llms` per workflow (per-step model assignment) and exposes workflows as services with `nat serve`.
- **NVIDIA Dynamo** adds KV-cache-aware routing across inference workers: the principled form of "affinity" at the model tier, sending a request to the worker that already holds its prefix while balancing load.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Stateless pods + Redis/DB state | Always for production agent tiers | Never skip; at most cache locally as a read-through | +1–2 ms store round-trip per step; enables autoscaling and safe deploys |
| Sticky sessions (agent tier) | Only as a cache optimization with external state as source of truth | As the only copy of session state | Uneven load; blocks scale-in |
| Prefix/KV-aware routing (model tier) | Long shared prefixes, multi-turn sessions | Tiny prompts; very few replicas | ↓ TTFT and prefill cost |
| Router before generation | Difficulty predictable from the input; tight latency | Difficulty only visible in the output | Classifier cost only |
| Cascade with verifier | Mostly easy traffic; cheap reliable verifier | Escalation rate high (> 1 − c_s/c_L) or strict p95 | Escalations pay both calls |
| Token-bucket per tenant (tokens) | Multi-tenant, noisy neighbours | — | Negligible |
| Bounded queue + 503 | Interactive SLOs | Pure batch where waiting is fine (use a job queue) | Protects p95 of accepted work |
| Async job queue + pull workers | Long-running agents, batch evals | Sub-second interactive steps | Latency tolerance for throughput and robustness |

## Exam distinctions
- **"Use sticky sessions so the agent can keep conversation memory in the pod."** This breaks scale-in, deploys and crash recovery. Externalize state; affinity is only a performance hint.
- **"Stateless means the agent has no memory."** Stateless *pods*, stateful *system*: memory lives in the store and is loaded per step.
- **"A cascade is always cheaper than always using the large model."** Only when the escalation rate is below `1 − c_s/c_L`, and escalated requests have higher latency.
- **"Retry immediately on 429/503."** Honour Retry-After and use exponential backoff with jitter; synchronized retries amplify overload.
- **"An unbounded queue guarantees no request is lost."** It guarantees every request is late. Bound the queue and shed or defer.
- **"Rate-limit agents on requests per minute."** Tokens drive GPU cost; a single agent request can be 100× another. Limit tokens and concurrency too.
- **"Fallback and cascade are the same."** A fallback reacts to errors or unavailability; a cascade reacts to answer quality.

## Technical self-assessment
1. During a rolling deploy, users lose their conversation mid-task. The agent pods use sticky sessions. What is the root cause and fix?
<details><summary>Answer</summary>Session state lives only in pod memory, so a terminated pod takes it along. Externalize state (Redis/DB checkpoint per step, keyed by session), make pods stateless, and keep affinity only as an optional cache hint.</details>

2. A cascade uses a small model at 1/5 the cost of the large one. Monitoring shows 85 % of requests escalate. Keep it?
<details><summary>Answer</summary>No. Break-even is p &lt; 1 − 0.2 = 0.8, so at 0.85 the cascade costs more than always using the large model, and escalated requests also pay extra latency. Switch to a pre-generation router, improve the small model, or send that traffic class straight to the large model.</details>

3. One tenant's batch evaluation job saturates the shared NIM pool and interactive users see 20 s TTFT. Name two controls.
<details><summary>Answer</summary>A per-tenant token-rate limit (token bucket returning 429 + Retry-After), and priority-aware admission: a bounded interactive queue, with batch work moved to an async job queue whose pull-based workers are shed first or capped in concurrency.</details>

## Applied exam analysis

**Existing course bank Q26 · D4.7.** A team moves all chat generation to NIM and removes its conversation database, assuming the NIM model cache retains each user’s history. What must be restored?

- **A.** Only a larger downloaded model cache
- **B.** Only additional tensor-parallel ranks
- **C.** Only a longer NIM readiness timeout
- **D.** An authorized application conversation/state store

**Answer: D.** NIM provides model inference and implementation-specific caching. The application must load, authorize, and persist conversational state explicitly.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/).

- **A:** Cached model files are not conversation records.
- **B:** Parallelism does not provide durable session ownership.
- **C:** Readiness does not persist conversation state.

## References
- NVIDIA AI Blueprint, LLM Router: https://github.com/NVIDIA-AI-Blueprints/llm-router
- Deploying the NVIDIA AI Blueprint for cost-efficient LLM routing (blog): https://developer.nvidia.com/blog/deploying-the-nvidia-ai-blueprint-for-cost-efficient-llm-routing/
- NeMo Agent Toolkit (GitHub): https://github.com/NVIDIA/NeMo-Agent-Toolkit
- NVIDIA Dynamo, KV-cache-aware routing: https://docs.nvidia.com/dynamo/user-guides/kv-cache-aware-routing
- NIM for LLMs, observability / metrics: https://docs.nvidia.com/nim/large-language-models/1.12.0/observability.html
- RFC 9110, HTTP semantics (429 via RFC 6585, 503, Retry-After): https://www.rfc-editor.org/rfc/rfc9110 and https://www.rfc-editor.org/rfc/rfc6585
- AWS Architecture Blog, "Exponential Backoff and Jitter": https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
- Chen et al., "FrugalGPT" (LLM cascades): https://arxiv.org/abs/2305.05176
- LangGraph persistence (checkpointers): https://docs.langchain.com/oss/python/langgraph/persistence
