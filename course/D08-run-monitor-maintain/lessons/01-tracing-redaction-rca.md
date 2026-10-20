---
id: D08-L01
title: "Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis"
subtopics: [D8.1, D8.5, D8.10]
minutes: 40
---
# Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis

> After this lesson you can decide what to put on each span of an agent run, how to keep one trace across several agents, what content you may record and where to redact it, and how to read a failed trace to find its root cause rather than its symptom.

## Scope and prerequisites

**Prerequisites:** Run identity, tool lifecycle and distributed calls. Preparatory readings: [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](../../D01-agent-architecture/lessons/05-graph-orchestration-and-durable-agents.md); [D02-L03 · Resilient Tool Execution and Loop Guards](../../D02-agent-development/lessons/03-resilient-execution-and-loop-guards.md).

**Official study-guide objective references:** 8.2, 9.1, 10.3. **Local course tags:** D8.1, D8.5, D8.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Traces, spans and context
2. What goes on an agent span: the OpenTelemetry GenAI conventions
3. Metrics, logs, traces: which one answers which question
4. Sampling
5. Telemetry is user data: redaction and retention (D8.5)
6. Root-cause analysis from traces (D8.10)

## Problem and design context

A single user request to an agent becomes a tree of work: a planner call, three tool calls, a retrieval, a delegated sub-agent with its own LLM calls, then a final answer. Each step is non-deterministic and may be retried. When the answer is wrong, a flat log with 40 lines from four services does not tell you *which step* went wrong. A trace does, because it keeps the causal structure (which call happened inside which) and the per-step numbers (tokens, latency, error type).

The exam tests this in three ways:
- **Instrumentation.** What goes on an LLM span compared with a tool span, and how a trace ID survives a hop between agents.
- **Data handling.** Prompts and tool arguments are user data. Capturing them is opt-in, they are redacted before export, and they have a retention period.
- **Diagnosis.** Given a trace, name the earliest faulty step: wrong tool, bad retrieval, tool error, bad plan, or loop.

## Traces, spans and context
- **Trace.** Everything done for one request. It is identified by a 128-bit **trace ID** (32 hex chars) that every span in the request shares.
- **Span.** One timed operation. It has a 64-bit **span ID**, a **parent span ID** (none for the root), a name, a kind, start/end timestamps, **attributes** (key/value), **events** (timestamped annotations such as an exception or a retry), and a **status** (`UNSET`, `OK`, `ERROR`).
- **Span context.** The small part that crosses process boundaries: trace ID, span ID and trace flags (for example *sampled*). Only the context is propagated, never the span object.
- **Propagation.** The sender serializes the context into a carrier, usually HTTP headers. The receiver extracts it and starts its spans as children. The W3C Trace Context standard defines the `traceparent` header:

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             │  └──────── trace-id (32 hex) ───────┘ └ parent-id ──┘ └ flags (01 = sampled)
             version
```

If the sub-agent is called over HTTP, A2A, MCP over HTTP, or a message queue, the header (or a message attribute) must travel with the call. Otherwise the sub-agent starts a **new trace** and you lose the link. That is the most common reason "the trace stops at the supervisor".

```mermaid
flowchart TD
  A["invoke_agent supervisor<br/>trace 4bf9…, root"] --> B["chat nemotron<br/>in=812 out=64 tokens"]
  A --> C["execute_tool ask_research<br/>gen_ai.tool.call.id=call_1"]
  C -- "HTTP + traceparent" --> D["invoke_agent research_agent<br/>(other service, same trace ID)"]
  D --> E["chat nemotron"]
  D --> F["execute_tool search_docs → retrieval<br/>num_docs=0, top_score=0.00"]
  D --> G["chat nemotron<br/>answer without evidence"]
  A --> H["chat nemotron<br/>final answer"]
  style F fill:#fdd
```

## What goes on an agent span: the OpenTelemetry GenAI conventions
OpenTelemetry has **GenAI semantic conventions**: standard span names and attribute keys for model calls, tool calls and agents. They are still marked *Development*, so names can change. They now live in their own repository (`open-telemetry/semantic-conventions-genai`). The parts worth knowing:

| Span | Name pattern | Key attributes |
|---|---|---|
| Model inference | `{gen_ai.operation.name} {gen_ai.request.model}`, e.g. `chat meta/llama-3.3-70b-instruct` | `gen_ai.operation.name` (`chat`, `text_completion`…), `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons`, `gen_ai.request.temperature`/`max_tokens`, `error.type` |
| Tool call | `execute_tool {gen_ai.tool.name}` (kind `INTERNAL`) | `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.type`, `error.type`; opt-in `gen_ai.tool.call.arguments` / `gen_ai.tool.call.result` |
| Agent | `invoke_agent {gen_ai.agent.name}` | `gen_ai.agent.name`, `gen_ai.conversation.id` |
| Workflow | `invoke_workflow {gen_ai.workflow.name}` | groups a multi-agent run |

Two details the exam likes:
1. **`gen_ai.response.model` can differ from `gen_ai.request.model`.** A hosted alias can resolve to a new snapshot. Recording the response model is how you detect *model version drift* (Lesson 3).
2. **Content is opt-in.** `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.system_instructions`, `gen_ai.tool.definitions` and the tool arguments/results are all at requirement level *Opt-In*, and the conventions warn that they are likely to contain sensitive data and PII. Token counts, model names, latency and error types are safe by default. Prompts are not.

## Metrics, logs, traces: which one answers which question

| Signal | Answers | Agent example |
|---|---|---|
| Metrics | "Is something wrong, and how much?" (cheap, aggregated, alertable) | tool-error rate, tokens per task, p95 latency |
| Traces | "Where in this request did it go wrong?" | the empty retrieval inside the sub-agent |
| Logs / events | "What exactly was said or returned?" | the redacted tool response body |

Alert on metrics, diagnose with traces, and confirm with the content (logs or opt-in span attributes). Linking them by `trace_id`, written into every log line and stored with every feedback record, lets you jump from a dashboard spike to an example trace.

## Sampling
Agent traces are large: dozens of spans, and kilobytes of content when capture is on. There are three sampling options:
- **Head sampling** decides at the root, for example "keep 10%", and propagates the decision in the `traceparent` flags. It is cheap, but it drops most failures.
- **Tail sampling** decides after the trace completes, usually in an OpenTelemetry Collector: keep 100% of error traces, slow traces and traces with negative feedback, plus a small sample of the rest. It fits agents best because the rare bad runs are what you need.
- **Keep everything** works at low volume or for regulated audit, and costs the most in storage.

## Telemetry is user data: redaction and retention (D8.5)
Treat prompts, retrieved passages, tool arguments and tool results as personal data by default:
- **Minimize first.** Do not capture content you will not use. Metrics and IDs usually suffice. Turn content capture on for a sampled subset or for a time-boxed debug window.
- **Redact at the source, before export.** Do it in the process (an exporter processor or middleware), so that raw PII never leaves the service or reaches a third-party backend. A redaction step in the Collector is a useful second layer, not the first. Use **typed placeholders** (`[REDACTED:EMAIL]`) so traces stay debuggable. Use a keyed hash (HMAC) when you need to correlate the same value across spans without storing it. A plain unsalted hash of a phone number can be reversed by brute force.
- **Scrub secrets separately.** API keys, bearer tokens and `Authorization` headers must never appear in traces, whatever the PII policy says.
- **Retention tiers.** Keep raw content for a short period set by policy, and keep aggregated metrics and redacted traces longer. Evaluation datasets built from production traces need their own consent and retention decision.
- **Erasure and access.** If traces hold user data, a deletion request covers the trace store too. Index traces by user or conversation ID so you can find and delete them. Restrict who can read content-bearing traces, and log that access.
- **Framework verbosity.** Many agent frameworks have a `verbose` switch that prints full prompts and tool I/O to logs. Leave it off in production.

## Root-cause analysis from traces (D8.10)

**Procedure.** Start at the failed outcome, then walk the span tree *in time order* and find the **earliest span whose output deviates from what a correct run would produce**. Later anomalies (retries, loops, a step-budget stop, a hallucinated answer) are usually consequences. If you have a successful trace for the same task type, compare the two tool sequences: the first point where they differ is often the answer.

| Failure class | What the trace shows | Typical root cause | First fix |
|---|---|---|---|
| **Tool error** | `execute_tool` span `status=ERROR`, `error.type` = timeout, 4xx or 5xx | dependency down, contract changed, bad arguments | retry/backoff, circuit breaker, schema fix, tool flag off |
| **Bad retrieval** | retrieval span with 0 docs or low top score; LLM answers anyway | query rewrite poor, index stale, filter too strict, embedding mismatch | fix the query or index, add "no evidence, so abstain" |
| **Wrong tool / bad plan** | valid tool call, but the wrong tool for the intent, or steps in the wrong order | tool descriptions overlap, router misclassified, planner prompt | sharpen descriptions, add few-shot examples, constrain the plan |
| **Hallucinated tool/args** | tool name not in schema, or arguments fail validation | model or prompt, tool list too long | guided decoding, validation, smaller tool set |
| **Loop** | same tool with identical args repeated; `max_steps` stop; tokens per step climbing | no progress detection, tool result not understood, missing stop condition | loop guard, better observation formatting |
| **Reasoning / grounding** | tools and retrieval fine, final LLM span contradicts evidence | model capability, prompt, context too long | prompt, model choice, citation enforcement |
| **Infra** | LLM span timeouts, 429/503, TTFT spike across *all* traces | NIM saturated, GPU/KV cache pressure | capacity (Lesson 2), not prompt changes |

Aggregate the classes over many failed traces ("42% bad retrieval this week") to decide where engineering time goes. Lab 1 builds a `diagnose()` that applies this earliest-fault rule. The OTel and NAT sections below show how to get these spans in the first place.

## Implementation walkthrough

### Instrumenting LLM and tool calls with the OpenTelemetry Python SDK
```python
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.trace import SpanKind, Status, StatusCode

provider = TracerProvider(resource=Resource.create({"service.name": "support-agent"}))
provider.add_span_processor(BatchSpanProcessor(          # batch + export off the hot path
    OTLPSpanExporter(endpoint="http://otel-collector:4318/v1/traces")))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("support-agent")

def traced_chat(client, model, messages, tools):
    with tracer.start_as_current_span(f"chat {model}", kind=SpanKind.CLIENT) as span:
        span.set_attribute("gen_ai.operation.name", "chat")
        span.set_attribute("gen_ai.request.model", model)
        r = client.chat.completions.create(model=model, messages=messages, tools=tools)
        span.set_attribute("gen_ai.response.model", r.model)
        span.set_attribute("gen_ai.usage.input_tokens", r.usage.prompt_tokens)
        span.set_attribute("gen_ai.usage.output_tokens", r.usage.completion_tokens)
        span.set_attribute("gen_ai.response.finish_reasons", [c.finish_reason for c in r.choices])
        return r

def traced_tool(name, call_id, fn, **args):
    with tracer.start_as_current_span(f"execute_tool {name}", kind=SpanKind.INTERNAL) as span:
        span.set_attribute("gen_ai.operation.name", "execute_tool")
        span.set_attribute("gen_ai.tool.name", name)
        span.set_attribute("gen_ai.tool.call.id", call_id)
        try:
            return fn(**args)
        except Exception as e:
            span.record_exception(e)                       # exception event
            span.set_attribute("error.type", type(e).__name__)
            span.set_status(Status(StatusCode.ERROR))
            raise
```

### Propagating the trace to another agent
```python
from opentelemetry.propagate import inject, extract

# caller (inside the execute_tool span)
headers = {}
inject(headers)                      # adds traceparent (and tracestate/baggage if configured)
httpx.post("http://research-agent/run", json={"q": q}, headers=headers)

# callee (research agent service)
ctx = extract(request.headers)
with tracer.start_as_current_span("invoke_agent research_agent", context=ctx):
    ...
```

### An OpenTelemetry Collector with tail sampling and attribute scrubbing
```yaml
receivers:
  otlp:
    protocols: { http: { endpoint: 0.0.0.0:4318 } }
processors:
  tail_sampling:                      # contrib distribution
    decision_wait: 30s
    policies:
      - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }
      - { name: slow,   type: latency,     latency: { threshold_ms: 20000 } }
      - { name: sample, type: probabilistic, probabilistic: { sampling_percentage: 5 } }
  attributes/scrub:                   # second line of defence; redact in-process first
    actions:
      - { key: gen_ai.input.messages,  action: delete }
      - { key: http.request.header.authorization, action: delete }
  batch: {}
exporters:
  otlphttp: { endpoint: https://traces.internal.example:4318 }
service:
  pipelines:
    traces: { receivers: [otlp], processors: [tail_sampling, attributes/scrub, batch], exporters: [otlphttp] }
```

## NVIDIA implementation

**NeMo Agent Toolkit (NAT)** has observability built in. You configure it under `general.telemetry` in the workflow YAML, which has two subsections, `logging` and `tracing`. Each can hold **several exporters running at the same time**.

```yaml
general:
  telemetry:
    logging:
      console: { _type: console, level: WARN }
      file:    { _type: file, path: ./.tmp/workflow.log, level: DEBUG }
    tracing:
      phoenix:                         # Arize Phoenix (OTLP)
        _type: phoenix
        endpoint: http://localhost:6006/v1/traces
        project: support_agent
      otel:                            # any OpenTelemetry Collector
        _type: otelcollector
        endpoint: http://otel-collector:4318/v1/traces
        project: support_agent
      local_file:                      # spans to JSONL for offline debugging
        _type: file
        output_path: ./.tmp/traces.jsonl
        project: support_agent
```

Facts worth knowing (verified in the NAT docs and examples):
- **How it works.** An `IntermediateStepManager` publishes `IntermediateStep` events (for example `LLM_START`/`LLM_END` and `TOOL_START`/`TOOL_END`) to a reactive stream. Exporters subscribe and process asynchronously, which keeps telemetry off the agent's hot path. Framework callbacks (LangChain/LangGraph, LlamaIndex, CrewAI, Semantic Kernel, Google ADK) feed token and timing data into the same stream.
- **Built-in tracing exporters** (by `_type`): `phoenix`, `otelcollector`, `file`, `langfuse`, `langsmith`, `weave`, `weave_otel`, `arize_ax`, `galileo`, `mlflow`, `patronus`, and `data_flywheel_elasticsearch`, which feeds the NVIDIA Data Flywheel Blueprint. `nat info components -t tracing` lists what is installed. Optional extras add them, for example `nvidia-nat[opentelemetry]` and `nvidia-nat[phoenix]`.
- **Cross-workflow traces.** When one NAT workflow calls another over HTTP, send the `workflow-parent-id` (and optionally `workflow-parent-name`) header. The child's root step then attaches under the caller's step. Programmatically, `session.run(..., parent_id=..., parent_name=...)` does the same. This is NAT's form of trace propagation between agents.
- **Redaction.** The Weave exporter supports `redact_pii: true`, an optional `redact_pii_fields` list (Presidio entity types such as `EMAIL_ADDRESS`, `CREDIT_CARD`) and `redact_keys`. By default it redacts `api_key`, `auth_headers` and `authorization`. NAT agents such as `react_agent` have `verbose` default to `False`, and the docs say that default helps avoid logging sensitive data. Custom exporters can add processors (filter, transform, batch) before export, which is where your own redaction goes.
- **Profiling complements tracing.** `nat eval` with a `profiler` section writes per-step token and latency data (`all_requests_profiler_traces.json`, `standardized_data_all.csv`) and bottleneck analysis. Tracing is for live runs, profiling is for offline analysis of an eval set.
- **NIM** endpoints are OpenAI-compatible, so any OpenAI-client instrumentation (OpenInference, OpenLLMetry, or your own spans as above) works against a NIM without changes.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost/latency |
|---|---|---|---|
| Metadata-only spans (tokens, model, latency, error type) | Default in production; regulated data | You need to debug semantic errors on a specific case | Lowest storage, no PII exposure |
| Opt-in content capture + in-process redaction | Sampled debugging, building eval sets from real traffic | No redaction or retention controls in place | Storage grows with prompt length; redaction adds CPU per span |
| Head sampling (e.g. 10%) | Very high volume, uniform traffic | Failures are rare and you need all of them | Cheapest; loses most error traces |
| Tail sampling in a Collector | Agents with rare, expensive failures | You cannot run a stateful Collector tier | Collector memory for the decision wait window |
| Vendor-native exporter (Phoenix, LangSmith, Weave…) | Fast start, LLM-aware UI, evals on traces | Data must stay on-prem and the vendor is SaaS | Per-span vendor pricing |
| OTLP to your own Collector | Multiple backends, on-prem, one policy point | Tiny prototype | You operate the Collector |

## Exam distinctions
- *"Propagate the span to the sub-agent."* Only the **context** (trace ID, parent span ID, flags) is propagated, usually as `traceparent`. The sub-agent creates its own spans.
- *"Each agent should start its own trace so traces stay small."* One request should be **one trace**. Separate traces break the causal chain you need for RCA. Use span links only for real fan-in or batch cases.
- *"Record full prompts on every span; the backend redacts."* Content capture is **opt-in**, and redaction belongs **before export**. A backend-side redactor means the raw PII has already left your boundary.
- *"Hashing PII makes it anonymous."* Unsalted hashes of low-entropy values (phones, IDs) can be reversed by brute force. That is pseudonymization at best, and the data is still personal.
- *"The loop is the root cause."* A loop or step-budget stop is usually a **symptom**. Look for the earlier empty retrieval, tool error or misunderstood observation.
- *"Tool errors in the trace mean the tool is broken."* A tool span that fails on an **unknown tool name or invalid arguments** is a *model* fault surfacing in the tool layer.
- *"Head sampling at 1% is fine for agents."* It drops about 99% of the rare failing runs. Tail-sample on error, latency and negative feedback.
- *"NAT tracing requires code changes in every tool."* NAT emits intermediate steps automatically. You add exporters under `general.telemetry.tracing` in YAML.

## Technical self-assessment
1. A supervisor agent calls a research agent through an internal HTTP API. In the tracing backend, the research agent's spans show up as separate traces with no parent. Both services export to the same Collector. What is missing, and what would fix it in a NeMo Agent Toolkit deployment?
<details><summary>Answer</summary>The trace context is not propagated across the HTTP hop, so the callee starts a new trace. Inject the W3C <code>traceparent</code> header on the outgoing request and extract it in the callee. Between NAT workflows, send the <code>workflow-parent-id</code> (and optionally <code>workflow-parent-name</code>) header so the child's root step attaches to the caller's step. Exporting to the same Collector does not link traces.</details>

2. Legal allows production traces only if no customer PII reaches the SaaS tracing vendor. The team plans to enable full message capture and use the vendor's "mask PII" setting. What is wrong, and what would you do?
<details><summary>Answer</summary>Vendor-side masking happens after the raw content has left your boundary. Keep content capture off by default (it is opt-in in the GenAI conventions). Where you need content, redact in-process before export (an exporter processor or middleware; in NAT, for example, the Weave exporter's <code>redact_pii</code> or a custom processor), optionally backed by a Collector scrubbing step. Also set retention and access controls, and make sure traces can be deleted per user.</details>

3. A failed trace shows: `search_policy` returned 0 documents, then the agent called `search_policy` four more times with the same query, then hit `max_tool_calls` and answered from memory. What is the root-cause class and the first fix?
<details><summary>Answer</summary>Bad retrieval. The earliest deviating span is the empty retrieval. The repeats and the budget stop are symptoms. Fix the retrieval first (query rewriting, index freshness, filters). Also add an abstain path ("no evidence found") and a loop guard so an empty result does not cause identical retries.</details>

## Applied exam analysis

**Existing course bank Q21 · D8.1.** A Toolkit workflow calls several functions but NIM metrics expose only model requests. Which additional instrumentation provides agent-stage visibility?

- **A.** A second scrape of the same NIM metrics at a shorter interval
- **B.** Only the GPU utilization exporter
- **C.** Only load-balancer access logs
- **D.** Correlated Toolkit model and function spans

**Answer: D.** NIM serving telemetry and Toolkit workflow telemetry observe different boundaries. Correlate both rather than inferring agent behavior from model health.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** Sampling frequency cannot create absent workflow spans.
- **B:** GPU activity does not identify business-tool stages.
- **C:** Access logs lack the internal function/model hierarchy.

## References
- OpenTelemetry GenAI semantic conventions (spans, agent spans, metrics): https://github.com/open-telemetry/semantic-conventions-genai
- OpenTelemetry traces concepts: https://opentelemetry.io/docs/concepts/signals/traces/
- OpenTelemetry context propagation: https://opentelemetry.io/docs/concepts/context-propagation/
- W3C Trace Context (`traceparent`): https://www.w3.org/TR/trace-context/
- OpenTelemetry Collector tail sampling processor: https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor
- NeMo Agent Toolkit, Observe Workflows: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/run-workflows/observe/observe.md
- NeMo Agent Toolkit, OTel Collector and Phoenix guides: https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/docs/source/run-workflows/observe
- NeMo Agent Toolkit, Weave exporter with PII redaction: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/run-workflows/observe/observe-workflow-with-weave.md
- NeMo Agent Toolkit observability example configs: https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/examples/observability/simple_calculator_observability/configs
- Microsoft Presidio (PII detection used by the Weave redaction): https://microsoft.github.io/presidio/
