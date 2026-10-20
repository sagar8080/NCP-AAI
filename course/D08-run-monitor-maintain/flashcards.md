---
id: cards-D08
domain: D8
title: "D8 Flashcards"
---

### C1
- subtopic: D8.1
- tags: nvidia

**Q:** In NeMo Agent Toolkit, what produces the per-LLM-call and per-tool-call spans you see in a trace backend?

**A:** The `IntermediateStepManager` publishes `IntermediateStep` events (function start/end, LLM calls, tool calls) to a reactive stream. Span exporters turn them into nested spans under the workflow's root span, one trace per run, with no changes to workflow code.

### C2
- subtopic: D8.1
- tags: nvidia

**Q:** Where do you configure tracing in a NeMo Agent Toolkit workflow, and can you send to more than one backend?

**A:** Under `general.telemetry.tracing` in the workflow YAML. Each named entry has its own `_type` (for example `phoenix`, `otelcollector`, `weave`, `file`). Several exporters can run at the same time, and they process events asynchronously, off the request's hot path.

### C3
- subtopic: D8.1
- tags: trade-off

**Q:** Head-based vs tail-based trace sampling: which one keeps every failed or slow agent run?

**A:** Tail-based sampling. The decision is made after the trace completes (usually in the collector), so policies can keep all errors and slow traces plus a small baseline. Head sampling decides at the start, before anyone knows whether the run will fail, so rare failures get dropped at the same rate as successes.

### C4
- subtopic: D8.1
- tags: nvidia

**Q:** How does NeMo Agent Toolkit link a child workflow's trace to its caller when the child is called over HTTP?

**A:** The caller sends `workflow-parent-id` (and optionally `workflow-parent-name`) headers to the child's endpoint. The child's root step is then emitted under that parent. For programmatic runs, `session.run(parent_id=..., parent_name=...)` does the same.

### C5
- subtopic: D8.2
- tags: definition

**Q:** Define "task success rate" for an agent, and why HTTP success rate is not a substitute.

**A:** It is the share of tasks whose intended outcome was actually achieved, checked by a verifier, an outcome signal or a sampled judge. A run can return HTTP 200 with a wrong or incomplete answer, so transport success says nothing about task success.

### C6
- subtopic: D8.2
- tags: nvidia

**Q:** Which NeMo Agent Toolkit capability gives per-step latency and token usage for a workflow over a dataset, before you have production dashboards?

**A:** The profiler that runs with `nat eval`. It collects token usage and timing for each LLM and tool step and highlights bottlenecks. It is an offline tool for datasets, so it complements production tracing rather than replacing it.

### C7
- subtopic: D8.2
- tags: trap

**Q:** Why is the mean of steps-per-task a weak regression signal?

**A:** A release that sends 5% of tasks into 3× longer runs barely moves the mean. Watch the distribution instead: p95/p99 or a histogram, segmented by workflow and release version.

### C8
- subtopic: D8.2
- tags: concept

**Q:** How should tool error rate be broken down to be actionable?

**A:** By tool, by tool version, and by error class: transport or timeout, upstream 4xx/5xx, schema-validation failure, and invalid arguments from the model. Each class has a different owner and a different fix.

### C9
- subtopic: D8.3
- tags: definition

**Q:** Name the three drift types an agent operator watches.

**A:** 1. Input or topic drift: users ask new kinds of things. 2. Model-version drift: the model behind an endpoint or alias changes. 3. Retrieval-corpus drift: the knowledge base goes stale, gains new content or loses documents. Each needs its own detector.

### C10
- subtopic: D8.3
- tags: trap

**Q:** Why can the label distribution of an intent classifier miss brand-new user intents?

**A:** A closed-set classifier forces every query into an existing label, so new intents show up disguised as old ones. Embedding-based out-of-distribution rates (distance to the reference clusters) or clustering of unmatched queries reveal them.

### C11
- subtopic: D8.3
- tags: concept

**Q:** Which retrieval signals flag corpus drift or a stale index?

**A:** A falling top-k similarity score, a rising share of queries with no chunk above the relevance threshold, and an index freshness lag (age of the oldest source change not yet indexed). Reconciling document counts between source and index also helps.

### C12
- subtopic: D8.4
- tags: concept

**Q:** Kill switch vs feature flag vs rollback: what does each one do?

**A:** A kill switch disables a capability or the whole agent immediately, with no known-good fallback needed. A feature flag toggles or routes behaviour at runtime without a redeploy. A rollback returns to a previous versioned bundle of prompt, tools, model pin and config.

### C13
- subtopic: D8.4
- tags: trap

**Q:** Why must a kill switch be enforced outside the LLM?

**A:** A misbehaving agent cannot be trusted to obey its own prompt. Enforce the switch in the orchestrator or tool gateway (checking a flag before each action, revoking credentials) so it works whatever the model decides.

### C14
- subtopic: D8.4
- tags: trade-off

**Q:** Why can rolling back an agent release fail even when the old image is still available?

**A:** State. If the new version wrote memory, checkpoints or DB rows in a new schema, the old code may not read them. Keep state schemas backward-compatible, or make migrations reversible, and roll back the whole bundle as one versioned unit.

### C15
- subtopic: D8.4
- tags: concept

**Q:** Your primary hosted LLM is failing and you changed nothing. What is the right runtime lever?

**A:** A routing flag that fails over to a fallback model that has already been evaluated, with degraded-mode messaging if needed. There is nothing of yours to roll back, and a kill switch is disproportionate when a safe alternative exists.

### C16
- subtopic: D8.5
- tags: nvidia

**Q:** What PII redaction does the NeMo Agent Toolkit Weave exporter offer?

**A:** Setting `redact_pii: true` redacts PII entities (Presidio-based) before traces are sent. `redact_pii_fields` limits which entity types are redacted, and `redact_keys` adds sensitive keys beyond the defaults (`api_key`, `auth_headers`, `authorization`).

### C17
- subtopic: D8.5
- tags: trade-off

**Q:** Regex vs NER-based PII redaction for agent logs?

**A:** Regex is precise and cheap for structured identifiers such as card numbers, emails and phone numbers, but misses names and addresses in free text. NER catches those at higher cost and with some false positives. Production pipelines combine both and audit redaction recall on samples.

### C18
- subtopic: D8.5
- tags: concept

**Q:** How can you join a user's traces across sessions without storing the raw user ID?

**A:** Pseudonymize it with a keyed hash (HMAC) whose key lives in a secrets manager. The value is stable, so joins still work, but it cannot be reversed without the key. A plain unsalted hash of an email can be brute-forced.

### C19
- subtopic: D8.5
- tags: concept

**Q:** What does a sensible retention design for agent telemetry look like?

**A:** Tier it. Keep full-fidelity traces with content for a short window, under restricted access. Keep redacted traces or metadata longer, and aggregated metrics longest. Index content by user pseudonym so erasure requests can be honoured.

### C20
- subtopic: D8.6
- tags: concept

**Q:** Why use multi-window burn-rate alerts on an SLO?

**A:** Pairing a long window with a short one (for example 1 h and 5 min) pages only when the error budget is burning fast *and* is still burning now. That removes flapping on brief spikes but still catches sustained breaches quickly.

### C21
- subtopic: D8.6
- tags: trap

**Q:** p95 latency doubled, while per-call LLM latency and tool latency are unchanged. Infra or model?

**A:** Most likely model or prompt behaviour. If each call is as fast as before, the run is making more calls (more steps per task). Infra problems show up as slower individual spans, rising queue time or 5xx errors.

### C22
- subtopic: D8.6
- tags: concept

**Q:** What should page an on-call engineer, and what should only create a ticket?

**A:** Page on user-facing SLO burn: task success, availability, end-to-end latency. Cause-level signals (GPU at 85%, one failed eval case, higher daily tokens) go to dashboards or tickets. Paging on causes creates noise without telling you users are hurt.

### C23
- subtopic: D8.7
- tags: nvidia

**Q:** How can thumbs-up/down feedback be tied to the exact trace it rates in a NeMo Agent Toolkit deployment?

**A:** With Weave tracing and the Weave FastAPI plugin worker, the API server exposes `/feedback`, which takes an `observability_trace_id` and a reaction. Linking ratings to traces lets you pull the full trajectory of every thumbs-down. Use implicit signals too (rephrasing, abandonment, escalation), because explicit ratings are sparse.

### C24
- subtopic: D8.7
- tags: definition

**Q:** What is "eval debt"?

**A:** It is the backlog of known production failures that have not yet been turned into labelled eval cases. Until they are, fixes are not protected by regression tests and old bugs can quietly return.

### C25
- subtopic: D8.7
- tags: trap

**Q:** You add every reported failure to the eval set and tune until it passes. What goes wrong?

**A:** You overfit to the suite. The score rises while production quality stays flat. Keep a held-out split of failure-derived cases that is never used for tuning, and report on that split.

### C26
- subtopic: D8.8
- tags: concept

**Q:** An upstream API moves to v2. How do you keep the agent's behaviour stable?

**A:** Keep the tool's LLM-facing name, description and schema unchanged, and update only the adapter that maps to v2. Test it with contract tests and the regression suite. Changing the LLM-facing schema changes tool-selection and argument behaviour.

### C27
- subtopic: D8.8
- tags: trade-off

**Q:** A slow upstream (CRM p99 of 20 s) is starving every tool. What patterns contain it?

**A:** Per-dependency timeouts, bulkheads (a separate concurrency pool per dependency) and a circuit breaker that fails fast with a structured "unavailable" result. Without them, one slow dependency ties up the shared workers and takes down unrelated tools.

### C28
- subtopic: D8.8
- tags: nvidia

**Q:** A third-party MCP server can change its tool list or descriptions without warning. How do you detect that?

**A:** Pin the server version or image digest. Snapshot the tools and schemas it advertises, then diff that snapshot against the approved one at startup or on a schedule. On a mismatch, alert and fail closed. NeMo Agent Toolkit can consume MCP tools, so the same control applies there.

### C29
- subtopic: D8.9
- tags: concept

**Q:** What is the cheapest reliable signature of a runaway agent loop?

**A:** The same tool called with identical (or near-identical) arguments N times within one run, or identical consecutive observations. Detect it in the orchestrator and stop the run or force a replan. Use it together with max-iteration and per-run token budgets.

### C30
- subtopic: D8.9
- tags: trap

**Q:** Total spend spiked 4×, but tokens per task are normal. What is the likely cause, and what catches it?

**A:** Volume, not per-task behaviour, for example one tenant's script hammering the API. Per-tenant or per-key usage attribution with anomaly alerts and quotas catches and contains it. Per-run budgets will not trip.

### C31
- subtopic: D8.9
- tags: concept

**Q:** Why baseline cost anomalies per workflow rather than with one global threshold?

**A:** Workflows differ by orders of magnitude in tokens per task. A global threshold either misses spikes in cheap workflows or fires constantly on expensive ones. Use per-workflow trailing baselines, for example the trailing 7-day p99.

### C32
- subtopic: D8.10
- tags: concept

**Q:** In a trace, how do you tell a *bad plan* from a *bad execution*?

**A:** Bad plan: the planner's output omits or misorders a required step, and the executor faithfully carries out what it was given. Bad execution: the plan is correct but a step picks the wrong tool, passes bad arguments or mishandles a result.

### C33
- subtopic: D8.10
- tags: concept

**Q:** A retrieval span shows filter `region=EU` for a UK user, and the right document was never returned. Where does the root cause sit?

**A:** In retrieval, specifically the metadata filter or the query construction, not in generation or the index contents. Fix how the filter value is derived and add a test case for it.

### C34
- subtopic: D8.10
- tags: trade-off

**Q:** How do you find the dominant failure mode across thousands of failed traces?

**A:** Define a failure taxonomy (wrong tool, bad arguments, bad retrieval, bad plan, generation, infra). Classify a sample of traces, for example with an LLM judge and human spot checks for calibration, then rank the modes by frequency × impact (a Pareto view) before fixing anything.

### C35
- subtopic: D8.11
- tags: nvidia

**Q:** Why rerun regression evals when a NIM container is updated even though the model name is the same?

**A:** The update can change the inference engine, runtime or selected optimized profile (for example precision or backend), and any of these can shift outputs, tool-call formatting or latency. Treat it like a model change.

### C36
- subtopic: D8.11
- tags: trap

**Q:** You upgrade the agent model and the LLM-as-judge model together, and the eval score drops. What can you conclude?

**A:** Nothing reliable, because the comparison is confounded. Pin the judge model and rubric (and the dataset) when comparing candidates, and change one variable at a time.

### C37
- subtopic: D8.11
- tags: concept

**Q:** What must a scheduled nightly regression run do about side-effecting tools?

**A:** Stub them, mock them or point them at a sandbox. An eval must never send email, place orders or write to production systems. Record-and-replay fixtures also keep runs reproducible.

### C38
- subtopic: D8.12
- tags: nvidia

**Q:** Which Prometheus metrics does NIM for LLMs expose for capacity, and where?

**A:** At `/v1/metrics` on the NIM service port. NIM 1.x: `gpu_cache_usage_perc` (KV-cache usage, 1 = 100%), `num_requests_running`, `num_requests_waiting`, and histograms such as `time_to_first_token_seconds`. NIM 2.x passes vLLM's metrics through with a `vllm:` prefix (e.g. `vllm:kv_cache_usage_perc`).

### C39
- subtopic: D8.12
- tags: trap

**Q:** GPU framebuffer memory on a NIM pod reads about 95%. Is the pod saturated?

**A:** Not necessarily. The inference engine preallocates most GPU memory for the KV cache at startup, so memory used is high even at idle. Judge saturation by KV-cache usage, queue depth (waiting requests) and TTFT.

### C40
- subtopic: D8.12
- tags: nvidia

**Q:** Where do GPU-level utilization, memory and health metrics usually come from in a Kubernetes NIM deployment?

**A:** From the NVIDIA DCGM exporter (installed by the GPU Operator), scraped by Prometheus. Pair these device metrics with the NIM's own serving metrics: KV-cache usage, running and waiting requests, TTFT.
