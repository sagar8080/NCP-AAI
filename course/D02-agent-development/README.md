---
id: D02
domain: D2
title: "Agent Development"
weight: 15
hours: 9
---
# D2 · Agent Development

## Domain structure: Tool contracts and executable agent systems

**Prerequisites:** D1 agent control, side effects and workflow structure.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Invocation contract | tool_calls; tool_call_id; JSON Schema; tool_choice; structured output | Trace a model request through validation, execution and matched observation. |
| Reliability | Retry classification; exponential backoff; jitter; circuit breakers; fallback | Preserve a shared deadline and distinguish failure from unknown completion. |
| Execution boundary | Sandboxing; scoped credentials; context compaction; OpenAPI; MCP | Control capabilities and information without discarding execution state. |
| Framework integration | Toolkit YAML; registered functions; function groups; workflow types; CLI | Resolve component dependencies and distinguish validate, run/serve, eval and profiling. |
| Multimodal integration | Text, image/audio payloads; ASR/TTS; streaming events; input alignment | Locate representation errors before changing the downstream reasoning model. |

```mermaid
sequenceDiagram
  participant M as Model
  participant R as Agent runtime
  participant V as Validation + policy
  participant T as Tool or API
  M->>R: tool_calls(id, name, arguments)
  R->>V: schema + business rules + authorization
  V-->>R: permitted or rejected
  R->>T: bounded request with operation identity
  T-->>R: result or uncertain outcome
  R-->>M: observation linked to tool_call_id
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=5). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 2.1 | [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](lessons/01-function-calling-and-tool-prompts.md); [D02-L05 · NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop](lessons/05-nemo-agent-toolkit-in-practice.md) |
| 2.2 | [D02-L04 · The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](lessons/04-context-sandboxing-and-api-wrapping.md); [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](../D06-knowledge-integration/lessons/01-ingestion-chunking-data-quality.md); [D07-L04 · NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC](../D07-nvidia-platform/lessons/04-nemo-microservices-riva-enterprise.md) |
| 2.3 | [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](lessons/01-function-calling-and-tool-prompts.md); [D02-L04 · The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](lessons/04-context-sandboxing-and-api-wrapping.md); [D02-L05 · NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop](lessons/05-nemo-agent-toolkit-in-practice.md) |
| 2.4 | [D02-L03 · Resilient Tool Execution and Loop Guards](lessons/03-resilient-execution-and-loop-guards.md) |
| 2.5 | [D02-L03 · Resilient Tool Execution and Loop Guards](lessons/03-resilient-execution-and-loop-guards.md); [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](../D10-human-ai-oversight/lessons/02-handoff-clarification-override-feedback.md) |
| 2.6 | [D03-L01 · Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](../D03-evaluation-tuning/lessons/01-trajectory-evaluation-and-agent-benchmarks.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](../D03-evaluation-tuning/lessons/03-eval-suites-ci-and-nat-profiler.md); [D03-L05 · Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets](../D03-evaluation-tuning/lessons/05-latency-cost-quality-tuning-and-ab-testing.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D2.1, D2.3, D2.5 | [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](lessons/01-function-calling-and-tool-prompts.md) |
| D2.2, D2.11 | [D02-L02 · Structured Output, Guided Decoding and Validation](lessons/02-structured-output-and-validation.md) |
| D2.4, D2.10 | [D02-L03 · Resilient Tool Execution and Loop Guards](lessons/03-resilient-execution-and-loop-guards.md) |
| D2.8, D2.9, D2.12 | [D02-L04 · The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](lessons/04-context-sandboxing-and-api-wrapping.md) |
| D2.6, D2.7, D2.12 | [D02-L05 · NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop](lessons/05-nemo-agent-toolkit-in-practice.md) |

## Learning objectives

- Design tool schemas (types, `required`, enums, `additionalProperties: false`, descriptions) and pick the right `tool_choice` mode for each loop step (D2.1, D2.5)
- Execute parallel tool calls concurrently and merge results correctly by `tool_call_id`, including failed calls (D2.3)
- Choose between prompt-only JSON, parse-and-repair and NIM guided decoding, and explain what constrained decoding does *not* guarantee (D2.2)
- Detect hallucinated tools and arguments and validate tool *results* before the model reasons over them (D2.11)
- Implement retries with exponential backoff and jitter, idempotency keys, circuit breakers and availability-only fallback models (D2.4)
- Bound agent runs with per-call timeouts, deadlines, cancellation, max-iterations and token/cost budgets, and use streaming appropriately (D2.10)
- Compact tool outputs and history inside the loop without breaking the tool-call protocol (D2.9)
- Run generated code in a sandbox and scope tool credentials by least privilege (D2.8)
- Convert OpenAPI specs and existing services into curated tools, and decide when to wrap them as an MCP server (D2.12)
- Write and operate a NeMo Agent Toolkit workflow: YAML sections, `_type`s, function groups, middleware, custom function registration, the `nat` CLI and framework interop (D2.6, D2.7)

## Lessons and reading order

1. [Function Calling, Parallel Tool Calls and Tool Prompts](lessons/01-function-calling-and-tool-prompts.md) (40 min, D2.1, D2.3, D2.5)
2. [Structured Output, Guided Decoding and Validation](lessons/02-structured-output-and-validation.md) (35 min, D2.2, D2.11)
3. [Resilient Tool Execution and Loop Guards](lessons/03-resilient-execution-and-loop-guards.md) (40 min, D2.4, D2.10)
4. [The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](lessons/04-context-sandboxing-and-api-wrapping.md) (40 min, D2.8, D2.9, D2.12)
5. [NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop](lessons/05-nemo-agent-toolkit-in-practice.md) (45 min, D2.6, D2.7, D2.12)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Agent Toolkit documentation: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NeMo Agent Toolkit workflow configuration: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/workflow-configuration.html
- NeMo Agent Toolkit CLI reference: https://docs.nvidia.com/nemo/agent-toolkit/latest/reference/cli.html
- NeMo Agent Toolkit MCP client: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html
- NeMo Agent Toolkit middleware: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/middleware.html
- NeMo Agent Toolkit source and examples: https://github.com/NVIDIA/NeMo-Agent-Toolkit
- NVIDIA NIM for LLMs, Function (Tool) Calling: https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html
- NVIDIA NIM for LLMs, Structured Generation: https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html
- NVIDIA API catalog (hosted NIM endpoints): https://build.nvidia.com/
- Model Context Protocol specification: https://modelcontextprotocol.io/specification
- Yao et al., ReAct (2022): https://arxiv.org/abs/2210.03629
