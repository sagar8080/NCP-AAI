---
id: D08
domain: D8
title: "Run, Monitor, and Maintain"
weight: 5
hours: 5
---
# D8 · Run, Monitor, and Maintain

## Domain structure: Observability, reliability and maintenance

**Prerequisites:** Distributed execution; evaluation gates; release bundles.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Telemetry | OpenTelemetry traces/spans; context propagation; sampling; redaction | Reconstruct causality without treating overlapping durations as sequential. |
| Reliability metrics | Task success; tool errors; cost/success; SLIs; SLOs; error budgets; burn rate | Choose actionable signals and distinguish model failures from infrastructure failures. |
| Operational diagnosis | Input/model/corpus/dependency drift; schema changes; runaway loops | Trace changed behavior to its upstream mechanism. |
| Continuous improvement | Kill switches; rollback; feedback adjudication; regression; versioning | Contain harm, verify recovery and promote updates only after evaluation. |

```mermaid
flowchart TD
  Run["Versioned production runs"] --> Telemetry["Metrics + logs + correlated spans"]
  Telemetry --> Detect["SLO burn / anomalies / quality slices"]
  Detect --> Contain["Feature gate / coherent rollback"]
  Contain --> RCA["Causal diagnosis"]
  RCA --> Regression["Adjudicated regression case"]
  Regression --> Candidate["Tune or repair candidate"]
  Candidate --> Gate["Held-out evaluation + rollout gate"]
  Gate --> Run
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=11). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 8.1 | [D08-L02 · Production Metrics, SLO Alerting, Runaway Detection and Capacity](lessons/02-metrics-slos-alerting-capacity.md) |
| 8.2 | [D08-L01 · Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis](lessons/01-tracing-redaction-rca.md); [D08-L02 · Production Metrics, SLO Alerting, Runaway Detection and Capacity](lessons/02-metrics-slos-alerting-capacity.md) |
| 8.3 | [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](../D03-evaluation-tuning/lessons/03-eval-suites-ci-and-nat-profiler.md); [D08-L03 · Drift, Incident Response, Feedback Loops and Regression Evals](lessons/03-drift-incidents-maintenance.md) |
| 8.4 | [D08-L03 · Drift, Incident Response, Feedback Loops and Regression Evals](lessons/03-drift-incidents-maintenance.md); [D07-L04 · NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC](../D07-nvidia-platform/lessons/04-nemo-microservices-riva-enterprise.md) |
| 8.5 | [D08-L02 · Production Metrics, SLO Alerting, Runaway Detection and Capacity](lessons/02-metrics-slos-alerting-capacity.md); [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](../D04-deployment-scaling/lessons/04-stateless-services-routing-backpressure.md); [D10-L03 · Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX](../D10-human-ai-oversight/lessons/03-calibrated-trust-explainability-voice.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D8.1, D8.5, D8.10 | [D08-L01 · Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis](lessons/01-tracing-redaction-rca.md) |
| D8.2, D8.6, D8.9, D8.12 | [D08-L02 · Production Metrics, SLO Alerting, Runaway Detection and Capacity](lessons/02-metrics-slos-alerting-capacity.md) |
| D8.3, D8.4, D8.7, D8.8, D8.11 | [D08-L03 · Drift, Incident Response, Feedback Loops and Regression Evals](lessons/03-drift-incidents-maintenance.md) |

## Learning objectives

- Instrument an agent so every LLM call, tool call and agent turn is a span with tokens, latency, model and error type, and propagate the trace across agents with `traceparent` or NAT's `workflow-parent-id` (D8.1)
- Configure NeMo Agent Toolkit `general.telemetry` logging and tracing exporters (Phoenix, OTel Collector, file, Weave…) and explain how its intermediate-step event stream feeds them (D8.1, D8.5)
- Keep prompts and tool I/O out of telemetry by default, redact before export, and set retention and access rules for traces that do carry content (D8.5)
- Define task success, tool-error rate, steps, tokens and cost per task, and p95 latency with the correct denominators, and build SLOs with multi-window burn-rate alerts (D8.2, D8.6)
- Tell infra, dependency and model failures apart from metrics and traces, and choose the lever that fits each (D8.6, D8.8, D8.4)
- Stop runaway loops in the run (step, token and repeat guards) and detect cost anomalies across the fleet with robust statistics (D8.9)
- Read NIM and GPU capacity signals (queue depth, KV-cache utilization, TTFT/ITL, GPU utilization) and pick the right autoscaling metric (D8.12)
- Detect input, model-version, retrieval-corpus and behaviour drift (for example PSI over intents) and respond without over-reacting (D8.3)
- Run an agent incident with a runbook: kill switch, degrade mode, per-tool flags and release-bundle rollback, followed by a postmortem that closes the eval debt (D8.4, D8.7)
- Operate the feedback loop and scheduled or event-triggered regression evals after model, prompt, tool or index changes (D8.7, D8.11)
- Root-cause a failed trace by finding the earliest deviating span: wrong tool, bad retrieval, tool error, bad plan or loop (D8.10)

## Lessons and reading order

1. [Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis](lessons/01-tracing-redaction-rca.md), 40 min (D8.1, D8.5, D8.10)
2. [Production Metrics, SLO Alerting, Runaway Detection and Capacity](lessons/02-metrics-slos-alerting-capacity.md), 40 min (D8.2, D8.6, D8.9, D8.12)
3. [Drift, Incident Response, Feedback Loops and Regression Evals](lessons/03-drift-incidents-maintenance.md), 40 min (D8.3, D8.4, D8.7, D8.8, D8.11). Includes the incident runbook template.

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Agent Toolkit, Observe Workflows (`general.telemetry`, exporters, cross-workflow tracing): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/run-workflows/observe/observe.md
- NeMo Agent Toolkit, Profiler and `nat eval`: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/profiler.md
- NeMo Agent Toolkit, Evaluate: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/evaluate.md
- NeMo Agent Toolkit, ReAct agent options (`max_tool_calls`, retry limits): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/react-agent/react-agent.md
- NVIDIA NIM Operator (NIMService metrics, ServiceMonitor, HPA samples): https://github.com/NVIDIA/k8s-nim-operator
- NVIDIA nim-deploy (Helm charts, monitoring and autoscaling examples): https://github.com/NVIDIA/nim-deploy
- NVIDIA DCGM exporter: https://github.com/NVIDIA/dcgm-exporter
- NVIDIA Data Flywheel Blueprint (deprecated April 2026, kept for reference): https://github.com/NVIDIA-AI-Blueprints/data-flywheel
- OpenTelemetry GenAI semantic conventions: https://github.com/open-telemetry/semantic-conventions-genai
- W3C Trace Context: https://www.w3.org/TR/trace-context/
- Google SRE Workbook, Alerting on SLOs: https://sre.google/workbook/alerting-on-slos/
