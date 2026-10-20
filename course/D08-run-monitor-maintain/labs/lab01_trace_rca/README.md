---
id: D08-LAB01
title: "Trace a two-agent run and root-cause the failure"
subtopics: [D8.1, D8.5, D8.10]
minutes: 50
live: optional
---
# Lab 1 · Trace a two-agent run and root-cause the failure

## Goal
Build a small in-process tracer that follows the OpenTelemetry data model. It records one span per agent turn, LLM call and tool call, carries the trace across two agents with a W3C `traceparent` header, and captures prompt/argument content only when you opt in (with PII redacted). Then write `diagnose()`, which reads a failed trace and names the first causal fault (tool error, bad retrieval, wrong tool or loop) instead of the loudest symptom.

You get a working bounded agent loop (`run_agent`), a delegate tool that calls a second agent "over the wire", and tree/summary helpers. You write the instrumentation and the RCA.

## Exam mapping
- **D8.1** What a trace, a span, a parent ID and a trace ID are. Why one user request should be one trace even when it crosses a supervisor and a sub-agent. What has to be propagated (context, not the whole span). What an LLM span should carry (model, input/output tokens, finish reason) and what a tool span should carry (tool name, call ID, error type).
- **D8.5** Why prompt and response *content* on spans is opt-in in the OTel GenAI conventions, and why redaction must happen before export rather than in the backend.
- **D8.10** Why RCA looks for the earliest deviating span: a loop or a step-budget stop is usually the symptom, and the cause is an earlier empty retrieval or failing tool. It also covers how to tell bad retrieval (low or zero scores) apart from bad reasoning over good retrieval, and wrong-tool/plan faults apart from tool faults.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D08-run-monitor-maintain/labs/lab01_trace_rca
```

## Steps
1. **TODO 1 · `Tracer.start_span`**: resolve the parent (an explicit remote `parent` wins, then the tracer's current span, otherwise a new 32-hex trace ID). Create the `Span`, make it current through the tracer's `ContextVar`, and `yield` it. On an exception call `span.set_error(type(exc).__name__, str(exc))` and **re-raise**. In `finally`, set `end`, reset the context variable and append the span to `self.spans`.
2. **TODO 2 · `inject` / `extract`**: serialize the current span as `traceparent: 00-<trace_id>-<span_id>-01`. Parse the header case-insensitively. If it is malformed or has an all-zero ID, return `None` so the receiver starts a fresh trace instead of crashing.
3. **TODO 3 · `redact`**: apply `_REDACTIONS` in order and replace each match with a typed placeholder such as `[REDACTED:EMAIL]`.
4. **TODO 4 · `traced_chat`**: create a `chat {model}` span of kind `llm` with `gen_ai.operation.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` and `gen_ai.response.finish_reasons`. Content goes through `tracer.record_content`, which does nothing unless `capture_content=True`.
5. **TODO 5 · `traced_tool`**: create an `execute_tool {name}` span with `gen_ai.tool.name`, `gen_ai.tool.call.id` and an argument fingerprint (a hash, so loops can be detected without storing content). Raise `KeyError` for an unknown (hallucinated) tool. A result with `scores` is a retriever: switch the span kind to `retrieval` and record `retrieval.num_documents` and `retrieval.top_score`.
6. **TODO 6 · `diagnose`**: walk the tool and retrieval spans in start order and return the first fault. An `ERROR` span is `tool_error`. A retrieval with zero docs or a low top score is `bad_retrieval`. A tool outside `allowed_tools` is `wrong_tool`. The Nth identical call is `loop`. If none of these fire but an agent stopped on `max_steps`, return `loop`. Otherwise return `no_fault_found`.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D08-run-monitor-maintain/labs/lab01_trace_rca   # your work
python -m pytest D08-run-monitor-maintain/labs/lab01_trace_rca                      # reference
cd D08-run-monitor-maintain/labs/lab01_trace_rca && PYTHONPATH=../../.. python solution.py
```
The demo prints the span tree of a supervisor calling a research agent (one trace, two services), the token roll-up, a redacted argument, and the RCA verdict for four broken runs.

## Live mode
With `NVIDIA_API_KEY` set (build.nvidia.com), or `NIM_BASE_URL=http://localhost:8000/v1` pointing at a local NIM, the demo also runs one agent against a real model with the same instrumentation. Things to look at:
- Real `gen_ai.usage.*` token counts, and how prompt tokens grow with every step because the history is re-sent.
- Whether the model ever calls a tool that is not in the schema. That becomes a `KeyError` span, which is a *model* fault even though it shows up in the tool layer.
- LLM latency against tool latency in the tree. In most agents the LLM spans dominate.

To export to a real backend, a NeMo Agent Toolkit workflow needs no code for this. You add a `general.telemetry.tracing` exporter (for example `_type: phoenix` or `_type: otelcollector`) to the workflow YAML (see Lesson 1).

## Checkpoints
1. The research agent runs in a different "service". Which single value makes its spans land in the supervisor's trace, and which value makes its root span a child of the `execute_tool ask_research` span?
2. In the "retry storm on empty search" scenario the agent hits its step budget. Why is `bad_retrieval` a more useful verdict than `loop`, and what would you change first?
3. You enable `capture_content` in production to debug one issue. Name two controls you need before you do that (think redaction location, retention, access).
4. Why does the tracer keep an argument *fingerprint* even when content capture is off? What can a fingerprint still leak?

## Stretch goals
- Add span **events** for retries (`retry.attempt`) and make `diagnose` treat "3 retries then success" as a degraded dependency rather than a fault.
- Add a `sampled` flag to `traceparent` (the last byte) and implement head sampling at 10%. Then argue why tail sampling (keep every error trace) suits agents better.
- Export the spans as OTLP-shaped JSON and load them into a local Phoenix or OTel Collector.
- Extend `diagnose` with a `bad_plan` label: the tool sequence does not match a reference trajectory for the task type (see D3 trajectory evaluation).
