---
id: D08-L02
title: "Production Metrics, SLO Alerting, Runaway Detection and Capacity"
subtopics: [D8.2, D8.6, D8.9, D8.12]
minutes: 40
---
# Production Metrics, SLO Alerting, Runaway Detection and Capacity

> After this lesson you can choose the metrics that show whether an agent is doing its job, write alerts that page for the right reasons, tell an infrastructure failure from a model failure, stop runaway loops and cost spikes, and read GPU/KV-cache/queue signals to know when the serving layer is the bottleneck.

## Scope and prerequisites

**Prerequisites:** Traces, latency distributions and capacity signals. Preparatory readings: [D08-L01 · Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis](01-tracing-redaction-rca.md); [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](../../D04-deployment-scaling/lessons/02-inference-metrics-and-batching.md).

**Official study-guide objective references:** 4.3, 8.1, 8.2, 8.5. **Local course tags:** D8.2, D8.6, D8.9, D8.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The four metric layers
2. Definitions that get the denominators right (D8.2)
3. SLIs, SLOs, error budgets and burn rate (D8.6)
4. Infra failure or model failure?
5. Runaway loops and cost anomalies (D8.9)
6. Capacity monitoring for self-hosted models (D8.12)

## Problem and design context

An agent can return HTTP 200 on every request and still fail half of its tasks. It can pass every eval and then burn a month's token budget in a weekend because a tool started returning something the model retries forever. Classic service monitoring (uptime, error rate, CPU) sees neither. Agent monitoring needs four layers of metrics, alerting on user-facing **outcomes**, and guards that act *during* a run rather than on tomorrow's dashboard.

## The four metric layers
```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ 1 OUTCOME     task success rate · escalation/hand-off rate · user feedback     │  ← SLOs live here
├──────────────────────────────────────────────────────────────────────────────┤
│ 2 AGENT       steps/task · tool calls/task · tool error rate · retries ·      │
│               loop/budget-stop rate · tokens/task · cost/task · e2e latency     │
├──────────────────────────────────────────────────────────────────────────────┤
│ 3 MODEL       input/output tokens per call · TTFT · inter-token latency ·      │
│               finish_reason=length rate · parse/validation failures             │
├──────────────────────────────────────────────────────────────────────────────┤
│ 4 PLATFORM    requests running/waiting (queue depth) · KV-cache utilization ·   │
│               GPU utilization/memory · 429/5xx · pod restarts                    │  ← capacity lives here
└──────────────────────────────────────────────────────────────────────────────┘
```
Alert mainly on layer 1 (the symptom users feel). Use layers 2–4 to diagnose and to catch problems early.

## Definitions that get the denominators right (D8.2)

| Metric | Definition | Pitfall |
|---|---|---|
| Task success rate | successful tasks ÷ tasks | "Success" needs an explicit definition: task-completion signal, no escalation, no user retry within N minutes, or a sampled LLM-judge/human label. HTTP 200 is not success. |
| Tool error rate | failed tool calls ÷ **tool calls** | Dividing by runs hides a tool that fails 1 time in 3 in runs that call it 5 times. Break it down **per tool**. |
| Steps per task | LLM turns (or tool calls) per task; watch p50 **and p99** | The mean hides the long tail where the loops are. |
| Tokens per task | Σ (input + output) tokens over all LLM calls in the task | Input tokens usually dominate because the history is re-sent every step, and they grow roughly with the square of the step count. |
| Cost per task | Σ tokens × price, or GPU-hours × rate ÷ tasks for self-hosted NIM | Report **cost per successful task** too: failed runs cost money and deliver nothing. |
| End-to-end latency | Wall-clock from request to final answer, as **p50/p95/p99** | The average hides the long tail. For streaming UIs, add time to first visible token. |
| Escalation rate | tasks handed to a human ÷ tasks | Rising escalation with steady "success" usually means the success definition is too loose. |

## SLIs, SLOs, error budgets and burn rate (D8.6)
- **SLI**: a ratio of good events to all events, for example "tasks completed without error or escalation" or "tasks answered within 30 s".
- **SLO**: the target for the SLI over a window, for example 99% over 30 days. The **error budget** is 1 − SLO, here 1% of tasks.
- **Burn rate**: observed error ratio ÷ budget ratio. A burn rate of 1 spends exactly the budget over the window. At 14.4 you spend 2% of a 30-day budget in one hour.
- **Multi-window, multi-burn-rate alerts** (Google SRE workbook): page when both a long and a short window exceed the rate. The long window proves the problem is significant, the short window proves it is still happening, so the alert clears soon after a fix. The workbook's recommended starting points:

| Budget consumed | Long window | Short window | Burn rate | Action |
|---|---|---|---|---|
| 2% | 1 h | 5 min | 14.4 | page |
| 5% | 6 h | 30 min | 6 | page |
| 10% | 3 days | 6 h | 1 | ticket |

**Page on symptoms, ticket on causes.** Pages are for conditions that are user-visible, urgent and actionable: SLO burn, a runaway cost spike, a dependency hard-down. Drift, a slowly rising token count or one noisy tool are **tickets**. Each page should link to a dashboard, an example trace, and a runbook.

## Infra failure or model failure?
The first triage question in any agent incident decides who gets paged and which lever is safe to pull.

| Signal | Infra / platform | Dependency (tool/API) | Model / agent behaviour |
|---|---|---|---|
| HTTP status | 5xx, 429, timeouts, connection resets from the **LLM endpoint** | 4xx/5xx or schema errors from a **tool's** API | 200 everywhere |
| Scope | all tasks, all prompts, often all agents on the same NIM | tasks that use that tool | specific intents, often after a prompt/model/tool change |
| Platform metrics | queue depth ↑, KV cache near full, TTFT ↑, pods restarting | normal | normal |
| Trace pattern | LLM spans error or are slow | `execute_tool X` spans error | spans succeed, but wrong tool, bad plan or ungrounded answer |
| Right lever | scale, shed load, fail over, rate-limit | disable or pin the tool, fix the adapter, circuit breaker | roll back prompt/model/tool version, kill switch |
| Wrong lever | rolling back the prompt | retraining the model | adding GPUs |

## Runaway loops and cost anomalies (D8.9)
Agents are **cost amplifiers**: one request can trigger dozens of LLM calls. The usual loop mechanisms:
- the same tool called with the same arguments because the observation is unhelpful (empty result, opaque error)
- A→B→A→B oscillation between two tools or two agents (ping-pong handoffs)
- self-critique or reflection loops with no convergence criterion
- a context that keeps growing, so every step costs more than the one before

Defend at two layers:
1. **In-run guards** that stop the run: a max-steps or max-tool-calls limit, a per-task token budget, a wall-clock timeout, a repeated-signature detector (same tool plus the same argument hash N times inside a window), and a per-tool retry cap. When a guard trips, return a graceful partial answer or hand off, record `stop_reason` on the agent span, and count it as a metric.
2. **Fleet-level detectors** that alert: the p99 of steps or tokens per task, the budget-stop rate, and a **cost-anomaly** detector on cost per task or cost per tenant per hour. Use a robust baseline (median and MAD, modified z-score = 0.6745·(x − median)/MAD, flag above about 3.5). A mean-and-standard-deviation baseline gets inflated by past incidents and then misses the next one. Add hard **spend caps** per tenant or API key at the gateway as the last line of defence.

## Capacity monitoring for self-hosted models (D8.12)
The serving layer is shared by every agent step, so capacity trouble shows up everywhere at once.
- **Queue depth** (requests waiting) is the earliest saturation signal. When it rises, TTFT rises: requests wait before prefill.
- **Requests running** is concurrency in the batch. It is a good autoscaling signal for LLM servers, better than CPU.
- **KV-cache utilization.** When the cache is nearly full, the server cannot admit more sequences, so requests queue or get pre-empted. Long agent contexts and parallel tool fan-out fill the cache fast.
- **GPU utilization** (DCGM `DCGM_FI_DEV_GPU_UTIL`) says the GPU is *busy*, not that it is *saturated* or efficient. A GPU at 100% can still have headroom in batching. Use it with queue depth and KV-cache usage, never alone. Framebuffer memory (`DCGM_FI_DEV_FB_USED`) reads nearly full on LLM servers by design, because the KV cache pre-allocates it.
- **Latency split.** Rising TTFT points to queueing or long prompts (prefill). Rising inter-token latency (ITL/TPOT) points to decode contention from large batches. See D4 for the serving mechanics.
- **Plan in LLM calls per second**, not user requests per second: user req/s × LLM calls per task. A prompt change that takes a task from 4 to 5 LLM calls (one added reflection step) raises GPU demand by 25%, with the same user traffic.

## Implementation walkthrough

### Emitting agent metrics (Prometheus client)
```python
from prometheus_client import Counter, Histogram

TASKS = Counter("agent_tasks_total", "Agent tasks", ["agent", "outcome"])          # outcome=success|failure|escalated
TOOL_CALLS = Counter("agent_tool_calls_total", "Tool calls", ["agent", "tool", "status"])
STEPS = Histogram("agent_steps_per_task", "LLM turns per task", ["agent"], buckets=[1, 2, 4, 8, 12, 16, 24, 32])
TOKENS = Histogram("agent_tokens_per_task", "Tokens per task", ["agent"], buckets=[1e3, 4e3, 16e3, 64e3, 256e3])
STOPS = Counter("agent_guard_stops_total", "Runs stopped by a guard", ["agent", "reason"])  # max_steps|token_budget|repeat

def record(task):   # called once per finished task, values rolled up from its trace
    TASKS.labels(task.agent, task.outcome).inc()
    STEPS.labels(task.agent).observe(task.steps)
    TOKENS.labels(task.agent).observe(task.input_tokens + task.output_tokens)
    if task.stop_reason != "final_answer":
        STOPS.labels(task.agent, task.stop_reason).inc()
```
Keep labels **low-cardinality** (agent, tool, outcome, reason). Never use user ID, trace ID or prompt text as a metric label. Those belong on traces.

### Alert rules (Prometheus)
```yaml
groups:
- name: agent-slo
  rules:
  - record: agent:task_error_ratio:rate1h
    expr: sum(rate(agent_tasks_total{outcome!="success"}[1h])) / sum(rate(agent_tasks_total[1h]))
  - record: agent:task_error_ratio:rate5m
    expr: sum(rate(agent_tasks_total{outcome!="success"}[5m])) / sum(rate(agent_tasks_total[5m]))
  - alert: AgentTaskSuccessFastBurn            # SLO 99% -> budget 0.01
    expr: agent:task_error_ratio:rate1h > (14.4 * 0.01) and agent:task_error_ratio:rate5m > (14.4 * 0.01)
    labels: { severity: page }
    annotations: { runbook: "https://runbooks.internal/agent-task-failure", summary: "Task-success SLO burning 14x" }

- name: agent-behaviour
  rules:
  - alert: AgentToolErrorRateHigh
    expr: |
      sum by (tool) (rate(agent_tool_calls_total{status="error"}[10m]))
        / sum by (tool) (rate(agent_tool_calls_total[10m])) > 0.10
    for: 10m
    labels: { severity: page }
  - alert: AgentRunawayLoops
    expr: sum(rate(agent_guard_stops_total{reason=~"max_steps|repeat"}[15m])) / sum(rate(agent_tasks_total[15m])) > 0.05
    for: 15m
    labels: { severity: page }
  - alert: AgentTokensPerTaskP99High
    expr: histogram_quantile(0.99, sum by (le) (rate(agent_tokens_per_task_bucket[1h]))) > 64000
    for: 1h
    labels: { severity: ticket }

- name: nim-capacity
  rules:
  - alert: NIMKVCacheSaturated
    expr: avg by (service) (gpu_cache_usage_perc) > 0.9     # NIM 1.x name; NIM 2.x: vllm:kv_cache_usage_perc
    for: 10m
    labels: { severity: page }
  - alert: NIMTTFTp95High
    expr: histogram_quantile(0.95, sum by (le, service) (rate(time_to_first_token_seconds_bucket[5m]))) > 2
    for: 10m
    labels: { severity: ticket }
```
The `for:` clause means the condition must hold for that long before the alert fires, which suppresses one-scrape blips. The burn-rate pair does the same job more precisely.

## NVIDIA implementation
- **NIM metrics.** NIM for LLMs exposes Prometheus metrics at **`/v1/metrics`**, next to the `/v1/health/ready` and `/v1/health/live` probes. The NIM for LLMs 1.x docs and NVIDIA's deployment examples use series such as `num_requests_running`, `num_requests_waiting`, `gpu_cache_usage_perc` (KV-cache utilization), `time_to_first_token_seconds`, `time_per_output_token_seconds`, `prompt_tokens_total`, `generation_tokens_total`, `request_success_total` and `request_failure_total`. NIM 2.x passes the vLLM backend's native metrics through unchanged, so the same signals carry a `vllm:` prefix (for example `vllm:num_requests_waiting`, `vllm:kv_cache_usage_perc`, `vllm:time_to_first_token_seconds`). Exact names vary by NIM version and backend, so check your container's `/v1/metrics` output. Triton-based NIMs expose `nv_inference_*` series, for example `nv_inference_queue_duration_us` and `nv_inference_pending_request_count`.
- **GPU telemetry.** The **DCGM exporter** provides `DCGM_FI_DEV_GPU_UTIL`, `DCGM_FI_DEV_FB_USED`/`FB_FREE`, power, temperature and XID errors. XID errors are hardware or driver faults, which makes them an unambiguous *infra* signal.
- **NIM Operator.** A `NIMService` can enable `metrics.serviceMonitor` for the Prometheus Operator and `scale.hpa` for autoscaling on NIM metrics. NVIDIA's sample HPA scales on `gpu_cache_usage_perc`, which is a KV-cache signal, not CPU. NVIDIA's EKS Helm example scales on `num_requests_running`.
- **NeMo Agent Toolkit guards.** `react_agent` has `max_tool_calls` (default 15), `tool_call_max_retries` and `parse_agent_response_max_retries`, which the docs describe as preventing infinite tool-call and hallucination loops. `tool_calling_agent` has `max_iterations` (default 15). Treat these as your in-run guards and alert on how often they trip.
- **NAT profiler.** `nat eval` with `eval.general.profiler` (`compute_llm_metrics`, `bottleneck_analysis`, `concurrency_spike_analysis`, `workflow_runtime_forecast`, `token_uniqueness_forecast`, `prompt_caching_prefixes`) produces per-step token and latency statistics, including p90/p95/p99 confidence intervals in `inference_optimization.json`. Use it before launch to set realistic SLOs and capacity numbers, and after a change to see which step got slower.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost/latency |
|---|---|---|---|
| Static threshold alert (`error_ratio > 5% for 10m`) | Simple services, clear hard limits (spend cap) | Traffic is spiky or low-volume, which causes noisy pages | Trivial |
| Multi-window burn-rate on an SLO | User-facing outcome SLIs with enough volume | Very low traffic (a few tasks per hour): use longer windows or synthetic probes | Needs recording rules; best signal-to-noise |
| In-run guard (max steps, token budget, repeat detector) | Always, for any autonomous loop | Never skip it; tune the limits from profiler p99 | Negligible; may cut off rare long legitimate tasks |
| Robust anomaly detection (median/MAD) on cost/task | Spend protection, per-tenant abuse | History too short (under 10 points); seasonality not modelled | Cheap; add seasonality for weekly patterns |
| Autoscale NIM on queue or KV-cache metrics | GPU-backed LLM serving | CPU-bound components; cold-start longer than the burst | Scale-up is slow (model load), so keep headroom |
| Autoscale on CPU/GPU utilization | Rarely right for LLMs | Almost always, because it misses batching headroom and queueing | Misleading signal |

## Exam distinctions
- *"The endpoint returned 200, so the task succeeded."* Task success needs a **task-level** definition. HTTP success is a platform SLI.
- *"Tool error rate = failed runs ÷ runs."* Use failed **tool calls** ÷ tool calls, per tool. Otherwise a flaky tool hides inside retries that eventually succeed.
- *"GPU utilization at 95%, so we're at capacity."* Utilization means busy, not saturated. **Queue depth, KV-cache usage and TTFT** show saturation, and NIM autoscaling examples scale on those.
- *"Page on input drift."* Drift is a **ticket**: nobody can fix it at 3 a.m., and it may not hurt users yet. Page on SLO burn.
- *"Latency SLOs should use the average."* Use **p95/p99**. Agent latency is heavy-tailed because of step count.
- *"Answer quality dropped at the same moment as the 503s, so roll back the prompt."* A burst of **infra** errors (5xx, 429, timeouts on the LLM endpoint, queue up) calls for capacity action. Rolling back a prompt changes nothing and destroys the evidence.
- *"`max_iterations` protects the budget."* A step cap bounds *steps*, not *tokens*: a few huge-context steps can still blow the budget. Add a token budget and a spend cap.
- *"Use trace IDs as metric labels to link metrics to traces."* That creates unbounded cardinality. Link through **exemplars** or logs instead.

## Technical self-assessment
1. Your task-success SLO is 99% over 30 days. Over the last hour 20% of tasks failed, and over the last 5 minutes 1% failed. Should the fast-burn alert (14.4×, 1 h/5 min) page?
<details><summary>Answer</summary>No. The 1-hour burn rate is 0.20/0.01 = 20, but the 5-minute burn rate is 0.01/0.01 = 1, below 14.4. The problem has stopped (for example a fix was deployed), and the short window exists exactly to prevent paging for an incident that has already recovered. The budget spent still shows on the SLO dashboard.</details>

2. After a traffic increase, TTFT p95 on the NIM rose from 0.4 s to 3 s, inter-token latency is flat, GPU utilization reads 97% as it did before, and `gpu_cache_usage_perc` is near 1.0. Is this a model problem, and what do you scale on?
<details><summary>Answer</summary>It is a platform capacity problem, not a model problem. The KV cache is full, so new requests queue before prefill, which is why TTFT rose while ITL stayed flat. GPU utilization was already high, so it does not discriminate. Scale out (more NIM replicas) or cut context length and concurrency, and drive the HPA from KV-cache or queue metrics (as in the NIM Operator sample) rather than GPU or CPU utilization.</details>

3. A tenant's cost per task jumped 6× in an hour while task success is unchanged. Traces show the same `lookup_invoice` call with identical arguments repeated about 10 times per task before the agent answers. Which two controls should have caught this, and at which layer?
<details><summary>Answer</summary>In the run: a repeated-signature guard (same tool plus the same argument hash N times in a window) and a per-task token budget should have stopped each run. At fleet level: a cost-per-task anomaly detector (robust median/MAD z-score) per tenant, plus the guard-stop-rate alert, should have paged. A per-tenant spend cap at the gateway is the backstop. Then diagnose why the result did not satisfy the model; that is usually an ambiguous tool output.</details>

## Applied exam analysis

**Existing course bank Q24 · D8.2.** A NIM-backed workflow has good model throughput but poor completed-task throughput. Which NVIDIA tool can expose redundant LLM/tool steps in the workflow?

- **A.** The NIM profile list alone
- **B.** NeMo Agent Toolkit profiler
- **C.** The NIM readiness endpoint alone
- **D.** The NGC container catalog alone

**Answer: B.** Toolkit profiles the composition above inference. Its per-step data can reveal repeated calls that serving-only metrics miss.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Compatibility listings do not trace executed task steps.
- **C:** Readiness does not measure workflow step count.
- **D:** Artifact discovery does not observe live workflows.

## References
- Google SRE Workbook, Alerting on SLOs (multi-window, multi-burn-rate): https://sre.google/workbook/alerting-on-slos/
- Google SRE Book, Monitoring Distributed Systems (symptoms vs causes): https://sre.google/sre-book/monitoring-distributed-systems/
- Prometheus alerting rules: https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/
- Prometheus metric and label naming (cardinality): https://prometheus.io/docs/practices/naming/
- OpenTelemetry GenAI metrics (`gen_ai.client.operation.duration`, token usage): https://github.com/open-telemetry/semantic-conventions-genai
- NVIDIA NIM Operator (NIMService metrics and HPA samples): https://github.com/NVIDIA/k8s-nim-operator
- NVIDIA nim-deploy (Helm, monitoring and autoscaling examples): https://github.com/NVIDIA/nim-deploy
- NVIDIA DCGM exporter: https://github.com/NVIDIA/dcgm-exporter
- NeMo Agent Toolkit ReAct agent options (`max_tool_calls`, retries): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/react-agent/react-agent.md
- NeMo Agent Toolkit profiler: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/profiler.md
- Iglewicz & Hoaglin modified z-score (NIST handbook, outliers): https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm
