---
id: D02-L05
title: "NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop"
subtopics: [D2.6, D2.7, D2.12]
minutes: 45
---
# NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop

> After this lesson you can read and write a NeMo Agent Toolkit workflow YAML, pick the right `_type` for each component, register a custom function or function group, drive the `nat` CLI (`validate`, `run`, `serve`, `eval`, `mcp serve`), consume MCP servers with `mcp_client`, and explain how the toolkit wraps LangChain/LangGraph, LlamaIndex and CrewAI code without replacing it.

## Scope and prerequisites

**Prerequisites:** Workflow topologies, typed tools and context boundaries. Preparatory readings: [D01-L03 · Routing, Workflows and Parallel Execution](../../D01-agent-architecture/lessons/03-routing-and-workflow-topologies.md); [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](01-function-calling-and-tool-prompts.md); [D02-L04 · The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](04-context-sandboxing-and-api-wrapping.md).

**Official study-guide objective references:** 2.1, 2.3, 7.3. **Local course tags:** D2.6, D2.7, D2.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Mental model: everything is a function
2. The YAML sections
3. A complete workflow
4. Function groups and tool naming
5. Registering a custom function
6. The CLI
7. MCP in both directions
8. Framework interop (D2.7)

## Problem and design context

NVIDIA NeMo Agent Toolkit (package `nvidia-nat`, CLI `nat`) is NVIDIA's framework-agnostic layer for building, serving, profiling and evaluating agent workflows. The exam expects practitioner fluency: which YAML section a component goes in, how a function becomes a tool, what `nat serve` versus `nat mcp serve` exposes, how function groups are named, and why the toolkit is described as working *with* existing frameworks rather than replacing them. This lesson follows one workflow from YAML to served endpoint to evaluation. Lab 4 has you write and structurally validate that YAML without installing `nat`.

## Mental model: everything is a function

```text
            workflow.yml
 ┌──────────────────────────────────────────────────────────────────┐
 │ llms:          name → {_type: nim | openai | ...}                │
 │ embedders:     name → {_type: nim | openai | ...}                │
 │ middleware:    name → {_type: timeout | circuit_breaker | cache} │
 │ functions:     name → {_type: <registered function/agent>}       │─┐ referenced by NAME
 │ function_groups: name → {_type: mcp_client | <your group>}       │ │ (llm_name, tool_names,
 │ retrievers / memory / object_stores / authentication ...         │ │  embedder_name, middleware)
 │ workflow:      {_type: react_agent | tool_calling_agent | ...}   │◀┘
 │ eval:          {general: {dataset, output, profiler}, evaluators}│
 │ general:       {front_end, telemetry, ...}                       │
 └──────────────────────────────────────────────────────────────────┘
            │ nat run / serve / eval / mcp serve
            ▼
   Builder instantiates components in dependency order, wraps them for the
   chosen framework (LangChain, LlamaIndex, CrewAI, ...), runs the workflow.
```

- **Components** are declared in typed sections. Every component has a `_type` naming a registered implementation, and the remaining keys are that implementation's Pydantic config fields.
- **Functions** are the unit of work. Tools are functions. **Agents are functions too**: a `react_agent` can be the top-level `workflow`, or it can sit under `functions:` and be used as a tool by another agent (hierarchical agents).
- **References are by name**: `llm_name: nim_llm`, `tool_names: [crm, current_datetime]`. The builder resolves the dependency graph when the workflow is built (`run`/`serve`/`eval`), so a dangling reference fails at startup.
- The top-level config model **forbids unknown keys**, so a typo like `function:` for `functions:` is a validation error rather than a silently ignored section. Most component configs do *not* forbid extra fields (agent configs ignore them, and the `nim`/`openai` LLM configs pass extras through), so a misspelled key *inside* a component can be silently ignored. Check effective values in the startup summary or in tests.

## The YAML sections

| Section | Holds | Verified `_type` examples |
|---|---|---|
| `llms` | Model clients | `nim`, `openai` (others via plugins) |
| `embedders` | Embedding clients | `nim`, `openai` |
| `functions` | Tools and sub-agents | `current_datetime`, `code_execution`, `react_agent`, `tool_calling_agent`, `rewoo_agent`, `reasoning_agent`, `router_agent`, `sequential_executor`, `parallel_executor`, your own |
| `function_groups` | Several functions sharing one config and one set of resources | `mcp_client`, your own |
| `middleware` | Cross-cutting wrappers | `timeout`, `circuit_breaker`, `cache` |
| `workflow` | The entry-point function (usually an agent) | `react_agent`, `tool_calling_agent`, … |
| `eval` | Dataset, output, profiler, evaluators | dataset `_type: json`; evaluators `_type: trajectory`, `ragas`, … |
| `general` | Front end, telemetry and other global settings | e.g. `front_end: {_type: mcp, base_path: ...}` |
| `retrievers`, `memory`, `object_stores`, `authentication` | Further component types | provider-specific |

Useful config features:

- **Env interpolation**: `${VAR}` and `${VAR:-default}` (braced only, bare `$VAR` is not supported). Use it for URLs and keys, and never commit secrets.
- **Inheritance**: `base: base-config.yml` at the top of a variant file, then override only what changes (chained inheritance is supported).
- **File content**: `system_prompt: file://prompts/system.txt` (allowed extensions include `.txt`, `.md`, `.j2`, `.prompt`).
- **CLI overrides**: `--override llms.nim_llm.temperature 0.7` on `run`, `serve`, `eval` and `mcp serve`.

## A complete workflow

```yaml
llms:
  nim_llm:
    _type: nim
    model_name: meta/llama-3.3-70b-instruct
    temperature: 0.0
    max_tokens: 1024
  judge_llm:
    _type: nim
    model_name: meta/llama-3.3-70b-instruct
    temperature: 0.0

middleware:
  tool_timeout:
    _type: timeout
    timeout: 20.0
  crm_breaker:
    _type: circuit_breaker
    failure_threshold: 3
    cooldown_period: 60.0

function_groups:
  crm:                                   # tools discovered from an MCP server
    _type: mcp_client
    server:
      transport: streamable-http
      url: ${CRM_MCP_URL:-http://localhost:9901/mcp}
    include: [lookup_order, get_refund_policy]    # allow-list (not together with exclude)
    tool_call_timeout: 30
    middleware: [crm_breaker]

functions:
  current_datetime:
    _type: current_datetime
  python_sandbox:
    _type: code_execution                # remote Piston sandbox
    uri: ${PISTON_URL:-http://127.0.0.1:2000/api/v2/}
    timeout: 10
    max_output_characters: 2000
    middleware: [tool_timeout]

workflow:
  _type: tool_calling_agent
  llm_name: nim_llm
  tool_names: [crm, current_datetime, python_sandbox]
  max_iterations: 8
  handle_tool_errors: true
  system_prompt: file://prompts/support_system.txt

eval:
  general:
    output:
      dir: ./.tmp/eval/support
    dataset:
      _type: json
      file_path: ./data/support_eval.json   # [{"id","question","answer"}, ...]
  evaluators:
    trajectory:
      _type: trajectory
      llm_name: judge_llm
```

## Function groups and tool naming

A **function group** packages related functions behind one config and one runtime context: one DB connection pool or one HTTP client shared by `save`, `load` and `delete`. The functions are namespaced with a **double underscore**, `instance_name__function_name` (e.g. `crm__lookup_order`), because some frameworks reject or reinterpret `.` in tool names.

- `tool_names: [crm]` gives the agent every *accessible* function in the group.
- `include: [...]` publishes only the listed functions to the global registry, so you can reference `crm__lookup_order` individually. `exclude: [...]` hides functions. **`include` and `exclude` cannot be used together.** The config validator rejects it.
- For `mcp_client`, `tool_overrides` can give a tool an `alias` or a better `description`. Use this to fix a third-party server's vague descriptions without forking it.
- A function group served by one toolkit instance and consumed by another stacks the names: `mcp_tools__calculator__add`.

## Registering a custom function

A custom tool is a Pydantic config class (its `name=` becomes the `_type`), plus an async **generator** decorated with `@register_function`. The generator yields the callable (optionally wrapped in `FunctionInfo` with a description). Code before `yield` runs once at build time (create clients). Code after `yield` runs at shutdown (cleanup).

```python
# src/support_tools/register.py
from pydantic import Field
from nat.builder.builder import Builder
from nat.builder.function_info import FunctionInfo
from nat.cli.register_workflow import register_function
from nat.data_models.function import FunctionBaseConfig


class TicketTriageConfig(FunctionBaseConfig, name="ticket_triage"):   # -> _type: ticket_triage
    max_summary_chars: int = Field(default=200, description="Summary length cap")


@register_function(config_type=TicketTriageConfig)
async def ticket_triage(config: TicketTriageConfig, builder: Builder):
    # build-time setup (clients, caches) goes here
    async def _triage(ticket_text: str) -> str:
        """Classify a support ticket into billing/bug/how_to/other and summarize it."""
        text = ticket_text.strip()
        category = "billing" if "invoice" in text.lower() else "other"
        return f'{{"category": "{category}", "summary": "{text[: config.max_summary_chars]}"}}'

    yield FunctionInfo.from_fn(_triage, description="Triage ONE support ticket. Read-only.")
    # teardown (close clients) goes here
```

Make it discoverable through a package entry point, then use it like any built-in:

```toml
# pyproject.toml
[project.entry-points.'nat.components']
support_tools = "support_tools.register"
```

```yaml
functions:
  triage:
    _type: ticket_triage
    max_summary_chars: 160
```

`nat workflow create <name>` scaffolds exactly this layout (a `pyproject.toml` with the entry point, `register.py` and a config file). Stable plugin APIs are also re-exported from `nat.plugin_api` (`register_function`, `register_function_group`, `FunctionBaseConfig`, `FunctionGroup`, `Builder`, …). Function groups use `FunctionGroupBaseConfig`, `@register_function_group` and `group.add_function(name=..., fn=..., description=...)`.

## The CLI

```bash
pip install "nvidia-nat[langchain]"          # core + LangChain/LangGraph-based agents
pip install "nvidia-nat[mcp]"                # MCP client/server support
nat info components -t function_group -q mcp_client   # discover types and their config fields
nat validate --config_file workflow.yml      # schema-check the YAML (registered types, required fields, unknown top-level keys)
nat run  --config_file workflow.yml --input "Where is order A1234?"   # one-shot (alias of nat start console)
nat serve --config_file workflow.yml --host 0.0.0.0 --port 8000      # FastAPI (alias of nat start fastapi)
curl -s http://localhost:8000/health
curl -s -X POST http://localhost:8000/generate -H 'Content-Type: application/json' \
     -d '{"input_message": "Where is order A1234?"}'
nat eval --config_file workflow.yml          # runs dataset through workflow + evaluators + profiler
nat mcp serve --config_file workflow.yml --tool_names triage   # publish functions as MCP tools (:9901/mcp)
nat mcp client tool list --url http://localhost:9901/mcp      # inspect any MCP server
```

| Command | What it does | Typical use |
|---|---|---|
| `nat validate` | Loads the config and validates it against the registered component schemas (registered types, required fields and value types, unknown top-level sections; misspelled keys inside most components are ignored, not rejected). It doesn't build or run the workflow, so cross-component references are only resolved at build time | CI gate on every config change |
| `nat run` | Runs the workflow once in the console with `--input` or `--input_file` | Local debugging |
| `nat serve` | Hosts the workflow behind FastAPI (Swagger at `/docs`, `/health`, generate/chat routes including an OpenAI-compatible chat completions route) | Microservice deployment |
| `nat eval` | Runs a dataset through the workflow, scores it with the `eval.evaluators`, writes outputs and profiler data (`--reps`, `--endpoint` to evaluate a served workflow) | Regression evals in CI (D3) |
| `nat mcp serve` | Exposes the workflow's functions as MCP tools (Streamable HTTP by default, `--transport sse` for legacy) | Share tools with other hosts/IDEs |
| `nat mcp client …` | `ping`, `tool list` and `tool call` against an MCP server | Debug connectivity before wiring `mcp_client` |
| `nat workflow create` | Scaffolds a plugin package | Starting a custom workflow |
| `nat a2a serve` | Publishes the workflow as an A2A agent | Agent-to-agent interop (D1.9) |

## MCP in both directions

- **Client** (`function_groups: {x: {_type: mcp_client, server: {...}}}`): the workflow acts as an MCP host. It connects over `stdio` (`command`, `args`, `env`), `sse` or `streamable-http` (`url`), discovers tools and registers them as functions. The operational settings are real resilience controls: `tool_call_timeout` (default 60 s), `reconnect_enabled`, `reconnect_max_attempts`, `reconnect_initial_backoff` and `reconnect_max_backoff` (backoff bounds), plus `max_sessions` and `session_idle_timeout`. Protected servers use `server.auth_provider` (Streamable HTTP only).
- **Server** (`nat mcp serve`): any function in the config, including a whole agent, becomes an MCP tool at `http://<host>:9901/mcp`. `--tool_names` restricts what is published. For production, prefer Streamable HTTP with authentication. The docs warn that the SSE transport does not support authentication.

## Framework interop (D2.7)

The toolkit **does not replace** LangChain/LangGraph, LlamaIndex, CrewAI, Semantic Kernel, Google ADK, Agno, AutoGen or Strands. It wraps them. The mechanism:

1. Your function declares which framework it uses: `@register_function(config_type=..., framework_wrappers=[LLMFrameworkEnum.LANGCHAIN])`. This also hooks the profiler into that framework's callbacks.
2. Inside, you ask the builder for components **in that framework's type**: `await builder.get_llm("nim_llm", wrapper_type=LLMFrameworkEnum.LLAMA_INDEX)`, `await builder.get_tools(["crm"], wrapper_type=LLMFrameworkEnum.LANGCHAIN)`, `await builder.get_embedder(...)`.
3. Because every component is exposed as a toolkit function with a typed interface, a LlamaIndex RAG tool, a LangGraph agent and a CrewAI crew can live in **one** workflow, call each other and be profiled and evaluated with the same `nat eval`.

```python
@register_function(config_type=RagToolConfig, framework_wrappers=[LLMFrameworkEnum.LLAMA_INDEX])
async def rag_tool(config: RagToolConfig, builder: Builder):
    llm = await builder.get_llm(config.llm_name, wrapper_type=LLMFrameworkEnum.LLAMA_INDEX)
    embed = await builder.get_embedder(config.embedder_name, wrapper_type=LLMFrameworkEnum.LLAMA_INDEX)
    index = build_index(embed)                              # plain LlamaIndex code
    async def _ask(question: str) -> str:
        return str(await index.as_query_engine(llm=llm).aquery(question))
    yield FunctionInfo.from_fn(_ask, description="Answer questions from the product manual.")
```

The documentation publishes a support matrix per framework (LLM providers, embedders, retrievers, tool calling, profiling). LangChain has the broadest support, and several frameworks support LLMs and tool calling but not the toolkit's embedder or retriever providers. Check that matrix before you promise "use any framework for everything."

## Implementation walkthrough

A pragmatic workflow for a team adopting the toolkit:

1. `nat workflow create support_agent`, then implement the tools in `register.py` with typed inputs and sharp descriptions (Lesson 1).
2. Write `workflow.yml` and add `nat validate --config_file workflow.yml` to CI, plus a smoke `nat run` that builds the workflow (which catches dangling references). Lab 4's structural validator covers both kinds of failure: unknown `_type`, `include`+`exclude` and top-level typos (schema) as well as dangling `llm_name`/`tool_names` (build time).
3. Iterate with `nat run --input …`. Try model or temperature variants with `--override` or `base:` inheritance instead of copy-pasted configs.
4. Build a small eval dataset and run `nat eval` with `trajectory` and answer-quality evaluators. Read the profiler output to find the slow step (D3.7).
5. Deploy with `nat serve` in a container behind your gateway, or publish reusable tools with `nat mcp serve` so other agents consume them through `mcp_client`.
6. Add middleware (timeouts, circuit breakers) to external tools and LLMs *in config*, so resilience policy is reviewable without code changes (Lesson 3).

## NVIDIA implementation

- **NIM** is the natural `llms`/`embedders` backend (`_type: nim`). Hosted build.nvidia.com endpoints use `NVIDIA_API_KEY`. A self-hosted NIM is reached by setting `base_url`. NIM LLM configs inherit retry settings (`num_retries`, `retry_on_status_codes`).
- **Profiler and evaluation** (`nat eval`, `eval.general.profiler`) report per-step latency, token usage and bottlenecks for any wrapped framework, which is the main reason to wrap existing framework code rather than run it bare (D3.7).
- **Observability**: the toolkit exports traces to OpenTelemetry-compatible backends and tools such as Phoenix and Weave via plugins (D8.1).
- **Guardrails**: a NeMo Guardrails middleware can wrap functions (D9).
- **A2A**: `nat a2a serve` and an A2A client complement MCP. Use MCP for *tools*, A2A for *agent-to-agent* delegation (D1.9).

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| `tool_calling_agent` | Model supports native tool calling; you want structured, schema-typed calls | Model lacks tool calling | Fewest parsing failures |
| `react_agent` | Models without native tool calling; you want visible thought traces | You need strict structured arguments | Text parsing; `parse_agent_response_max_retries` |
| `rewoo_agent` | Plan-then-execute with fewer LLM calls, and the plan need not adapt to observations | Next step depends on the last observation | Fewer LLM calls (D1.2) |
| `router_agent` / `sequential_executor` / `parallel_executor` | Deterministic control flow around tools/agents | Open-ended tasks | Minimal LLM overhead |
| In-process custom function | Tool used by this workflow only | Shared across teams/hosts | No network hop |
| `mcp_client` function group | Consume tools owned by others; dynamic discovery | Latency-critical inner loops; untrusted servers without an allow-list | Network hop, session management |
| `nat serve` | Expose the *agent* to apps (REST/OpenAI-compatible chat) | Other agents only need your *tools* | FastAPI service |
| `nat mcp serve` | Expose *tools* (or an agent as a tool) to MCP hosts | Consumers need a REST API | MCP server on :9901 |
| Wrap existing LangGraph/LlamaIndex code | You have working framework code and want profiling/eval/serving | You'd rewrite it anyway | Low migration cost |

## Exam distinctions

- **"NeMo Agent Toolkit is another framework you must port your LangChain agents to."** It is framework-agnostic. It wraps existing framework code (via `framework_wrappers` and `builder.get_llm(..., wrapper_type=...)`) and adds config, profiling, evaluation and serving.
- **"Agents and tools are different kinds of objects in NAT."** Agents are functions, and an agent under `functions:` can be another agent's tool.
- **"`nat serve` exposes the tools over MCP."** `nat serve` is FastAPI (REST). MCP serving is `nat mcp serve` (default port 9901, path `/mcp`).
- **"Function group tools are referenced as `group.tool`."** The fully qualified name uses a double underscore, `group__tool`, and individual references require the function to be in `include`.
- **"Use `include` and `exclude` together for fine control."** The validator rejects that combination. Use one or the other.
- **"`_type` in `llms` names the model."** `_type` names the provider/client (`nim`, `openai`). The model is `model_name`.
- **"Bare `$VAR` works in YAML."** Only `${VAR}` or `${VAR:-default}` is interpolated.
- **"`nat validate` runs the workflow."** It only loads and schema-validates the configuration (no components are built, no endpoints contacted). `nat run` builds and executes it.

## Technical self-assessment

1. You want a LangGraph agent your team already wrote to be scored by `nat eval` alongside a new LlamaIndex RAG tool. What do you do?
   <details><summary>Answer</summary>Register each as a toolkit function (`@register_function` with `framework_wrappers=[LLMFrameworkEnum.LANGCHAIN]` or `LLAMA_INDEX`). Inside, obtain LLMs, embedders and tools from the builder with the matching `wrapper_type`, and reference both from the workflow config. Then run `nat eval` with an `eval` section. No rewrite is needed.</details>
2. A config has `function_groups.crm` with `_type: mcp_client` and `include: [lookup_order]`, and the workflow lists `tool_names: [crm.lookup_order]`. What's wrong?
   <details><summary>Answer</summary>Functions in a group are namespaced with a double underscore: reference `crm__lookup_order` (or just `crm` to get all accessible functions). The `include` entry is correct and is what makes the individual reference possible.</details>
3. Which command exposes your workflow's `triage` function to an IDE assistant that speaks MCP, and which to a web app that calls REST?
   <details><summary>Answer</summary>`nat mcp serve --config_file workflow.yml --tool_names triage` (MCP, default `http://localhost:9901/mcp`) for the IDE, and `nat serve --config_file workflow.yml` (FastAPI, with `/generate`, chat routes and `/docs`) for the web app.</details>

## Applied exam analysis

**Existing course bank Q33 · D2.6.** An evaluation team keeps four NeMo Agent Toolkit configs in git: baseline, low-temperature, larger-model, and debug (verbose). Each is about 180 lines and they differ in only one to three fields. Tool changes keep landing in some files and not others. Each variant must stay a named, reviewed file so that past eval runs can be reproduced exactly. Which approach BEST fits?

- **A.** Keep only the baseline file and create the variants in CI scripts with `nat eval --override …` flags
- **B.** Replace the differing fields with `${VAR:-default}` interpolation and set the variables separately in each eval job's environment
- **C.** Make each variant a short file that sets `base:` to the baseline config and overrides only the fields that differ
- **D.** Use YAML anchors and aliases to share the common sections among the four separate files

**Answer: C.** Configuration inheritance through the `base` key merges a variant over a base file. Unspecified values are inherited, and chained inheritance is supported. Each variant stays a small committed file that is easy to review and reproduces exactly, while tools and shared settings live in one place.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** Overrides are useful for ad-hoc experiments, but the variant definitions then live in pipeline scripts instead of reviewed config files.
- **B:** The file's behavior then depends on the runtime environment, so the committed file alone can't reproduce a past run.
- **D:** YAML anchors work only within a single document. They can't share content across separate files.

## References

- NeMo Agent Toolkit documentation: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- Workflow configuration: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/workflow-configuration.html
- Function groups: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/functions-and-function-groups/function-groups.html
- MCP client: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html
- MCP server: https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/mcp-server.html
- CLI reference: https://docs.nvidia.com/nemo/agent-toolkit/latest/reference/cli.html
- Middleware: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/middleware.html
- Framework integrations: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/integrations/frameworks.html
- Evaluating workflows: https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html
- Source and examples: https://github.com/NVIDIA/NeMo-Agent-Toolkit
