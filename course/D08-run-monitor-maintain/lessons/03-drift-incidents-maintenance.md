---
id: D08-L03
title: "Drift, Incident Response, Feedback Loops and Regression Evals"
subtopics: [D8.3, D8.4, D8.7, D8.8, D8.11]
minutes: 40
---
# Drift, Incident Response, Feedback Loops and Regression Evals

> After this lesson you can decide which kind of drift you are looking at and how to detect it, which lever to pull during an agent incident (kill switch, feature flag or rollback), how to keep tools working when upstream APIs change, and how to turn production failures and model upgrades into evaluations that stop the same regression from shipping twice.

## Scope and prerequisites

**Prerequisites:** Release bundles, regression suites and SLOs. Preparatory readings: [D04-L05 · Shipping Safely and Cheaply: Rollouts, Cost Models and Air-Gapped Deployment](../../D04-deployment-scaling/lessons/05-rollouts-cost-and-constrained-environments.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](../../D03-evaluation-tuning/lessons/03-eval-suites-ci-and-nat-profiler.md); [D08-L02 · Production Metrics, SLO Alerting, Runaway Detection and Capacity](02-metrics-slos-alerting-capacity.md).

**Official study-guide objective references:** 3.3, 4.2, 8.3, 8.4, 10.2. **Local course tags:** D8.3, D8.4, D8.7, D8.8, D8.11. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Four kinds of drift (D8.3)
2. Incident response levers (D8.4)
3. Incident runbook template for agent failures
4. Dependency failures and schema drift (D8.8)
5. Feedback loops and eval debt (D8.7)
6. Scheduled regression evals after model upgrades (D8.11)

## Problem and design context

An agent that passed its evals at launch degrades without any code change. Users start asking about a new product. The hosted model behind an alias gets a new snapshot. A CRM vendor renames a field. The knowledge base goes stale. None of this throws an exception. Operating an agent means detecting these changes, having **pre-built levers** to contain damage within minutes, and closing the loop so every production failure becomes a test. The exam checks whether you pick the least destructive effective lever and whether you know that drift and feedback are maintenance work, not only a monitoring feature.

## Four kinds of drift (D8.3)

| Drift | What changes | How to detect | Typical response |
|---|---|---|---|
| **Input / topic drift** | Distribution of user intents, languages or entities | PSI or Jensen-Shannon over intent/topic labels (from the router or a classifier); embedding-centroid distance; rate of "unknown" intents; clustering of new queries | Ticket: extend eval set with new intents, update routing, add tools/docs |
| **Model version drift** | The model behind an endpoint or alias, NIM image, quantization or profile | Record `gen_ai.response.model` and image digest on spans; alert when it changes without a deploy record; canary evals | Pin versions; run regression evals; roll back the pin |
| **Retrieval / corpus drift** | Documents added, edited or deleted; stale index; embedding model changed | Index freshness lag; retrieval score distribution (top-1 score, % empty); citation hit rate; doc-age of cited sources | Incremental re-index; full re-embed on embedding-model change; delete propagation |
| **Behaviour / output drift** | Agent's own behaviour: tool-mix, steps/task, refusal rate, answer length | Compare distributions of trace-derived metrics week over week | Investigate cause: usually one of the three above, or a prompt/tool change |

**Concept drift** is the policy-level cousin: the right answer changed (a new refund policy) while inputs look the same. Only labelled evaluation catches it. That is why scheduled evals need **golden answers that are themselves kept up to date**.

**PSI** (Population Stability Index) compares a baseline distribution *e* with a current one *a* over bins or categories:

```text
PSI = Σ_i (a_i − e_i) · ln(a_i / e_i)        (clip proportions at a small ε so unseen bins don't divide by zero)
```

A widely used rule of thumb, which comes from credit-risk modelling and is not a standard: below 0.1 is stable, 0.1–0.25 is moderate, above 0.25 is significant. Calibrate it on your own week-to-week noise. Drift is a **leading indicator**. It creates a ticket to investigate and extend the evals. It is not a page, because quality may still be fine.

## Incident response levers (D8.4)
Mitigate first, diagnose second. Prefer levers that are **pre-built, tested, fast and reversible**:

| Lever | Blast radius | Speed | Use for |
|---|---|---|---|
| **Kill switch (global)**: agent off, static fallback or human queue | Everything | Seconds (runtime flag) | Harmful actions, data leak, unbounded spend |
| **Degrade mode**: disable autonomous tools/writes, answer-only or read-only | Actions only | Seconds | Runaway loops, wrong actions, suspicious tool use |
| **Per-tool feature flag** | One tool | Seconds | Dependency broken or tool misbehaving |
| **Per-tenant / per-cohort flag** | One customer or segment | Seconds | Tenant-specific data or abuse issues |
| **Rollback of a versioned component** (prompt, model pin, tool schema, retriever index) | The changed component | Minutes | Regression after a release |
| **Traffic shift** (canary → 0%, blue/green back) | New version's traffic | Minutes | Regression visible only in the new version |
| **Rate limit / spend cap** | Over-consuming callers | Seconds | Cost anomaly, abuse |

Principles:
- **Version everything that changes behaviour together.** Prompt template, model/NIM version, tool schemas and descriptions, guardrail config, retriever index and embedding model form a **release bundle** with one ID. The bundle ID goes on every span. Then a rollback is one step, and "what changed?" has an answer.
- **Flags are read at request time** from a flag service or config store. A kill switch that requires a redeploy is not a kill switch.
- **Test the levers** in game days. The first use of a kill switch should not happen during a real incident.
- **Audit every flip** (who, when, why). Rolling back means re-activating the previous version, not deleting the bad one: keep it for the postmortem.
- **Freeze evidence.** Keep traces of the bad version (tail sampling on error helps) before rolling back.

## Incident runbook template for agent failures
```markdown
## Runbook: <agent name> – <alert name>
Owner: <team / on-call rotation>   Severity guide: SEV1 harmful action / data exposure · SEV2 SLO fast-burn · SEV3 degraded
Dashboards: <SLO dashboard> · <agent behaviour> · <NIM capacity>   Trace search: <link filtered to service + error>

### 1. Triage (≤ 5 min)
- [ ] What is the user impact? (task-success SLI, escalations, harmful/irreversible actions taken?)
- [ ] Classify with the infra / dependency / model table:
      LLM endpoint 5xx/429/queue ↑ → INFRA · one tool's spans erroring → DEPENDENCY · all 200 but wrong → MODEL/AGENT
- [ ] What changed? release-bundle ID on failing spans vs last good; deploy log; flag audit; upstream status pages
- [ ] Pull 3–5 failing traces; note the earliest deviating span (RCA classes: tool error, bad retrieval, wrong tool/plan, loop, grounding)

### 2. Mitigate (least destructive effective lever)
- [ ] Harmful/irreversible actions or data exposure → GLOBAL KILL SWITCH `<flag>` or DEGRADE `autonomous_tools=false`
- [ ] Runaway loop / cost spike → DEGRADE + tighten spend cap `<gateway setting>`
- [ ] Dependency broken → disable `tool:<name>` flag; enable fallback path / message
- [ ] Regression after release → shift canary to 0% or roll back `<component>` to `<previous bundle ID>`
- [ ] Infra saturation → scale NIM replicas / shed load / fail over; do NOT roll back prompts
- [ ] Record every action with timestamp in the incident channel (flag audit is not a substitute)

### 3. Verify
- [ ] Short-window burn rate below threshold; guard-stop rate and cost/task back to baseline
- [ ] Spot-check new traces end to end

### 4. Communicate
- [ ] Status update: impact, mitigation, next update time; notify affected tenants if actions were taken on their data

### 5. Follow-up (within <N> business days)
- [ ] Blameless postmortem: timeline, root cause (earliest fault), why detection/levers did/didn't work
- [ ] Add the failing cases to the regression eval set (with expected behaviour) → closes the eval debt
- [ ] Add/adjust the alert or guard that would have caught it earlier; add contract test if dependency-related
- [ ] Remediation owner + date for each action item
```

## Dependency failures and schema drift (D8.8)
Tools wrap APIs that you do not control. Typical breakages: a renamed or removed field, a changed enum, a new required parameter, auth or scope changes, rate-limit changes, a deprecated endpoint, and changes in an MCP server's advertised tool list or descriptions. They often fail **silently**: the API returns 200 with a different shape, and the model improvises over it.

Defences:
- **Validate tool outputs** against a schema (for example pydantic) at the adapter boundary. A schema violation becomes a typed error (`error.type=ToolSchemaMismatch`) instead of garbage in the context.
- **Pin API versions** where the provider supports it, and track deprecation notices.
- **Contract tests in CI and on a schedule:** synthetic calls to each tool with known inputs, asserting the response shape. They catch upstream changes before users do.
- **Synthetic probes in production:** a canary agent task per critical tool every few minutes, alerting on failure.
- **Circuit breaker + fallback:** after N failures, stop calling the tool for a cool-down and route to a fallback (cached data, another tool, or a clear "can't do that right now").
- **Treat third-party tool/MCP metadata changes as releases:** diff the tool list and descriptions on each connection, and require review before a changed description reaches the model. This also matters for safety (tool poisoning, D9).

## Feedback loops and eval debt (D8.7)
Production is the best source of test cases. **Eval debt** is the backlog of real failure modes you have seen in production but not yet encoded in your evaluation suite. While it grows, every release can silently reintroduce them.

```mermaid
flowchart LR
  U["User 👍/👎, correction,<br/>escalation to human"] -->|trace_id attached| Q[Triage queue]
  M["Monitors: guard stops,<br/>tool errors, low retrieval score"] --> Q
  Q --> L["Label: expected answer / trajectory,<br/>RCA class, severity"]
  L --> G[("Golden + regression<br/>eval sets (versioned)")]
  G --> CI["CI eval gate +<br/>scheduled regression runs"]
  CI --> R["Release bundle<br/>(prompt/model/tools)"]
  R --> U
```

Practical points:
- **Attach the trace ID to every feedback event.** A thumbs-down without the trace cannot be diagnosed.
- **Feedback is biased and sparse.** Few users click, unhappy users click more, and a thumbs-up does not prove correctness. Combine explicit signals (thumbs, corrections) with implicit ones (escalation, rephrasing the same question, abandoning the task) and with a sampled LLM-judge or human review of *unrated* traffic.
- **Escalations are the richest signal.** The human agent's resolution is a labelled answer. Capture it.
- **Deduplicate and cluster** before adding to the eval set so one noisy user does not dominate. Redact PII and check consent and retention before production text becomes a test fixture (D8.5, D9.5).
- **Track eval-debt metrics:** open triaged failures not yet in the suite, and time from production failure to regression test.

## Scheduled regression evals after model upgrades (D8.11)
Run evals **on events** and **on a schedule**:

| Trigger | Why |
|---|---|
| Model or NIM version change (including a hosted alias you don't control) | Different model, different tool-calling and formatting behaviour |
| Prompt, tool schema/description, guardrail config change | Direct behaviour change |
| Retriever change: embedding model, chunking, re-index | Retrieval quality shifts; embedding-model change requires full re-embedding |
| Nightly/weekly on a fixed schedule | Catches silent upstream changes (hosted models, external APIs, corpus edits) and concept drift |

Make the evaluation decisive:
- **Compare against the pinned baseline on the same dataset**, with task success, trajectory/tool-call accuracy, groundedness, cost and latency per task. A quality gain that doubles tokens per task may still be a regression.
- **Account for variance.** Run each case k times and look at pass^k, the probability that all k attempts succeed, for reliability. Use confidence intervals or a paired test on small sets (D3.12). Do not ship on a 2-point swing over 50 cases.
- **Gate on thresholds** agreed in advance (for example no drop in any critical category, no more than N% cost increase). An automated gate that blocks the rollout beats a report someone may read.
- **Canary after the offline gate:** shadow or canary traffic with online metrics, then promote. Offline evals miss the long tail of real inputs.

## Automated improvement without automatic promotion

Automation can construct a candidate; promotion requires evidence. Keep the **feedback dataset**, **labels**, **training/tuning configuration**, **model or adapter**, **prompt/tool contracts**, and **evaluation results** versioned together. Otherwise a score improvement cannot be attributed to a reproducible change.

```mermaid
flowchart LR
  Feedback["Production failures + structured feedback"] --> Labels["Adjudication + data/version checks"]
  Labels --> Candidate["Tuning or retraining candidate"]
  Candidate --> Offline["Held-out task, safety and slice evaluation"]
  Offline --> Gate{"Required gates pass?"}
  Gate -->|no| Diagnose["Retain baseline; diagnose regression"]
  Gate -->|yes| Canary["Bounded canary + SLO monitoring"]
  Canary --> Release["Promote compatible release bundle"]
  Canary --> Rollback["Rollback on stop condition"]
```

Distinguish three interventions. **Configuration tuning** changes thresholds, routing or budgets. **Prompt/workflow changes** change instructions or control flow. **Retraining/fine-tuning** changes model parameters. An API schema regression calls for an adapter repair, not retraining; corpus drift may require ingestion/index repair; a stable behavioral gap may justify training after simpler interventions are evaluated.

Feedback loops create selection bias if only escalated or dissatisfied cases are collected. Preserve representative usage alongside hard cases, keep held-out data out of tuning, and inspect safety/tenant slices independently of the mean. A schedule that automatically retrains and deploys without these gates can repeatedly reproduce label errors or regressions at production scale.

## Implementation walkthrough

**Topic drift with PSI** is implemented in Lab 2 (`psi()`, with an ε floor for unseen intents). Compute it over the router's intent label on each trace, so no raw user text is needed.

**Kill switch and rollback read at request time:**
```python
bundle = flags.get("support_agent.bundle")            # e.g. "2026-09-18.3" → prompt v7, model pin, tool schemas
if not flags.enabled("support_agent.enabled"):
    return handoff_to_human(request, reason="agent disabled")          # global kill switch
tools = [t for t in bundle.tools if flags.enabled(f"tool.{t.name}")]  # per-tool flags
if not flags.enabled("support_agent.autonomous_actions"):
    tools = [t for t in tools if t.side_effect == "read"]              # degrade mode
```

**Tool output contract at the adapter boundary:**
```python
from pydantic import BaseModel, ValidationError

class Invoice(BaseModel):
    invoice_id: str
    amount_cents: int
    status: str

def get_invoice(invoice_id: str) -> dict:
    raw = crm.get(f"/v2/invoices/{invoice_id}").json()
    try:
        return Invoice.model_validate(raw).model_dump()
    except ValidationError as e:     # upstream changed shape: fail loudly, typed, traceable
        raise ToolSchemaMismatch("crm.invoices.v2", str(e)) from e
```

**Scheduled regression eval with NeMo Agent Toolkit:**
```bash
# nightly job (CI scheduler / Kubernetes CronJob); the config pins the model and dataset versions
nat eval --config_file configs/support_agent_eval.yml
# then compare the evaluator outputs in the configured output_dir against the stored baseline and fail the job on regression
```

## NVIDIA implementation
- **`nat eval`** runs a workflow over a dataset with configured evaluators (for example RAGAS metrics such as answer accuracy and groundedness, and a `trajectory` evaluator). Adding a `profiler` section records per-step tokens and latency. That makes it a natural body for the scheduled regression job above, with quality, cost and latency compared against the baseline in one run.
- **Feedback capture:** with the Weave exporter and the `WeaveFastAPIPluginWorker` front end, a NAT server exposes a **`/feedback`** endpoint that takes an `observability_trace_id` and a reaction (👍/👎) and attaches it to the trace. That is the trace-linked feedback the loop needs. Users can be attributed via `trace_user_*` context metadata.
- **NVIDIA Data Flywheel Blueprint** (deprecated in April 2026 and kept for reference; the pattern still applies): NAT's `data_flywheel_elasticsearch` tracing exporter sends production LLM calls (scoped by `client_id` and a `workload_id` per registered function) to Elasticsearch. The blueprint then uses them to evaluate and fine-tune smaller candidate models that could replace the current one. The same traces also feed regression evals, so the PII and retention rules from Lesson 1 apply.
- **NeMo Evaluator** (a NeMo microservice) and **NeMo Customizer** cover evaluation and fine-tuning at platform level (D3/D7). In D8 terms they are what a model-upgrade decision runs through before the pin changes.
- **Version pinning on NIM:** self-hosted NIM containers are pinned by image tag or digest and model profile, so a model change is an explicit deploy that you can roll back. Hosted API-catalog models are convenient, but record `gen_ai.response.model` so you notice when the backend changes.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost/latency |
|---|---|---|---|
| Global kill switch | Harmful or irreversible actions, data exposure | A narrower lever contains the issue (it turns off all value) | Instant; availability hit |
| Degrade to read-only / no-tools | Runaway loops, wrong actions, while you diagnose | The agent's value is entirely in actions and a human queue exists | Instant; partial service |
| Per-tool flag | One dependency broken | The failure is in the model's use of many tools | Instant; agent must handle the missing tool |
| Rollback of release bundle | Regression tied to a release | Cause is infra or upstream (rollback won't help) | Minutes; needs pinned versions |
| Topic PSI on intent labels | Cheap, interpretable input drift | Intent labels are unreliable or too coarse | Negligible |
| Embedding-distribution drift | No labels; subtle shifts | You need to explain *what* shifted to stakeholders | Embedding compute per sample |
| Event-triggered regression eval | Every behaviour-changing release | — (always) | Eval compute per release |
| Scheduled eval (nightly/weekly) | Hosted models, external APIs, changing corpus | Fully pinned, air-gapped stack with no external change (less frequent is fine) | Recurring eval cost |

## Exam distinctions
- *"Drift detected, so roll back."* There may be nothing to roll back: users changed, not your system. Drift means investigate, extend evals, and update routing or corpus.
- *"We pinned the model name, so no model drift."* A hosted **alias** can move. Pin to a versioned identifier or image digest and record `gen_ai.response.model`.
- *"Changed the embedding model; new documents use it from now on."* Old and new vectors are not comparable. **Re-embed the whole corpus** (build a new index and cut over).
- *"Kill switch = redeploy the previous container."* A kill switch is a **runtime flag** that works in seconds. Redeploy is a rollback, and it is slower.
- *"Roll back the model"* when only the prompt changed. Roll back the **component that changed**, which is only practical if prompt, model and tools are versioned as a bundle.
- *"Thumbs-down rate is our quality metric."* It is sparse and biased. Use it to *find* failures, not to *measure* quality. Measure with labelled evals.
- *"The upstream API returned 200, so the tool worked."* Silent schema changes return 200. Validate outputs at the adapter.
- *"Run the regression eval once after the upgrade; it passed."* Single runs on small sets are noisy. Use repeats (pass^k) and a pre-agreed gate, then canary.

## Technical self-assessment
1. Two weeks after launch, weekly PSI on router intents is 0.31, driven by a new "subscription pause" intent, while task success is steady at 96%. What do you do?
<details><summary>Answer</summary>Open a ticket, not a page. Drift is significant, but users are not yet visibly affected. Sample traces of the new intent, check how the agent handles them (routing, tools, docs), add labelled cases for the intent to the eval set, add docs or tools if needed, and re-baseline PSI after the change ships. Rolling back is pointless because nothing in your system changed.</details>

2. After an upstream CRM vendor update, `get_invoice` returns HTTP 200 but `amount` is now nested under `totals`. The agent tells customers their balance is $0. Which lever do you pull first, and what prevents a repeat?
<details><summary>Answer</summary>First disable the `get_invoice` tool flag (or switch the agent to a clear "can't retrieve invoices right now" path or a human hand-off) so wrong balances stop. That is a dependency failure, so do not roll back the prompt or model. Prevention: validate tool outputs against a schema at the adapter (the 200 becomes a typed error), run scheduled contract tests and synthetic probes against the CRM, pin the API version, and add the case to the regression set.</details>

3. The platform team upgrades the NIM behind your agent to a newer model version. What must happen before and after the new pin serves all traffic?
<details><summary>Answer</summary>Before: run the regression eval suite (for example with `nat eval`) against the new version on the same dataset as the pinned baseline, covering task success, trajectory/tool-call accuracy, groundedness, cost and latency per task, with repeated runs and pre-agreed gates. After passing: canary or shadow a slice of traffic with online SLO metrics and burn-rate alerts, keep the previous pin ready for rollback, and record the version on spans so any regression can be attributed.</details>

## Applied exam analysis

**Existing course bank Q26 · D8.3.** A telecom's support agent routes queries with a closed-set intent classifier (12 labels). After a competitor launched eSIM-only plans, many customers began asking about eSIM transfers, an intent the agent was never designed for. The label distribution looks normal, yet complaints rose. Which drift detector would have surfaced the new intent?

- **A.** Out-of-distribution rate of query embeddings versus reference clusters, then cluster the outliers
- **B.** Monitor the intent classifier's predicted-label distribution daily with a chi-square test against the baseline
- **C.** Monitor average query length in tokens against the baseline
- **D.** Monitor the classifier's average softmax confidence for the top label

**Answer: A.** A closed-set classifier forces eSIM questions into existing labels, so the label distribution can look unchanged. Measuring how far new query embeddings lie from the reference data, and clustering the outliers, exposes an emerging intent even when no label captures it.

- **B:** The whole problem is that new intents are hidden inside existing labels, so the label distribution barely shifts.
- **C:** eSIM questions need not differ in length.
- **D:** Classifiers are often confidently wrong on unseen inputs, so softmax confidence is an unreliable out-of-distribution signal.

## References
- Google SRE Workbook, Incident Response: https://sre.google/workbook/incident-response/
- Google SRE Book, Postmortem Culture: https://sre.google/sre-book/postmortem-culture/
- NeMo Agent Toolkit, Evaluate workflows (`nat eval`): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/evaluate.md
- NeMo Agent Toolkit, API server endpoints (`/feedback`): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/reference/rest-api/api-server-endpoints.md
- NeMo Agent Toolkit, Observing with Data Flywheel: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/run-workflows/observe/observe-workflow-with-data-flywheel.md
- NVIDIA Data Flywheel Blueprint: https://github.com/NVIDIA-AI-Blueprints/data-flywheel
- OpenTelemetry GenAI conventions (`gen_ai.response.model`): https://github.com/open-telemetry/semantic-conventions-genai
- τ-bench (pass^k reliability metric), Yao et al. 2024: https://arxiv.org/abs/2406.12045
- Pydantic validation: https://docs.pydantic.dev/latest/concepts/models/
- Model Context Protocol specification (tools, list-changed notifications): https://modelcontextprotocol.io/specification
