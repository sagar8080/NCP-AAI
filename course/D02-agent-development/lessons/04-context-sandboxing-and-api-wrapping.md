---
id: D02-L04
title: "The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction"
subtopics: [D2.8, D2.9, D2.12]
minutes: 40
---
# The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction

> After this lesson you can turn an OpenAPI spec or existing service into agent tools (directly or as an MCP server), run model-generated code and credentials with least privilege, and keep the context window under control while tools pour data into the loop.

## Scope and prerequisites

**Prerequisites:** Authorization, tool contracts and run budgets. Preparatory readings: [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](01-function-calling-and-tool-prompts.md); [D02-L03 · Resilient Tool Execution and Loop Guards](03-resilient-execution-and-loop-guards.md).

**Official study-guide objective references:** 2.2, 2.3. **Local course tags:** D2.8, D2.9, D2.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Converting OpenAPI specs and existing APIs into tools
2. MCP server wrapping
3. Sandboxed code execution
4. Least-privilege tool credentials
5. Context-window management inside the loop

## Problem and design context

Everything an agent does to the outside world crosses the **tool boundary**, and everything the outside world says back crosses it in the other direction. Three engineering questions sit on that boundary:

1. **What goes out?** Which operations of your existing APIs become tools, with which schemas, and how are they exposed (in-process functions, an OpenAPI-derived toolset, an MCP server)?
2. **What runs where, with what rights?** Model-generated code and tool credentials are the largest security surface an agent has.
3. **What comes back?** Tool outputs are often thousands of tokens. Inside a loop they accumulate until the context overflows, cost explodes or the model loses the instructions.

## Converting OpenAPI specs and existing APIs into tools

An OpenAPI document already contains most of what a tool definition needs:

| OpenAPI element | Tool definition element |
|---|---|
| `operationId` | tool `name` (sanitize to `[a-zA-Z0-9_-]`, keep it short) |
| `summary` / `description` | tool `description`, which you usually **rewrite** for the model (when to use, when not to) |
| path/query `parameters` (with `required`, `schema`) | properties of the argument schema |
| `requestBody` JSON schema | merged into the argument schema (flatten or nest under `body`) |
| HTTP method | **side-effect class**: GET/HEAD → read; POST/PUT/PATCH → write; DELETE → destructive |
| `security` | credentials the *runtime* injects. **Never** tool arguments |

A mechanical 1:1 conversion is rarely the final answer:

- **Curate.** A 300-operation API becomes 300 tool schemas on every call. That wastes tokens and makes selection worse. Expose the 5–15 operations the agent's task needs, or build *task-level* tools that compose several calls (`get_order_with_shipping` rather than three raw endpoints).
- **Hide mechanics.** Pagination cursors, internal IDs, auth headers and tracing headers belong in the wrapper, not the schema.
- **Shape the output.** Return the fields the model needs, not the whole payload (see compaction below).
- **Classify side effects.** Tag each tool read/write/destructive so the runtime can require confirmation (D10), disable parallel execution for writes, and attach idempotency keys (Lesson 3).

```python
def openapi_to_tools(spec: dict) -> list[dict]:
    tools = []
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            props, required = {}, []
            for p in op.get("parameters", []):
                props[p["name"]] = {**p.get("schema", {}), "description": p.get("description", "")}
                if p.get("required") or p.get("in") == "path":   # path params are always required
                    required.append(p["name"])
            body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
            if body:
                props.update(body.get("properties", {})); required += body.get("required", [])
            tools.append({"type": "function", "function": {
                "name": op["operationId"], "description": op.get("summary", ""),
                "parameters": {"type": "object", "properties": props,
                               "required": required, "additionalProperties": False}},
                "x-side-effect": {"get": "read", "delete": "destructive"}.get(method, "write")})
    return tools
```

(The `x-side-effect` key is your runtime's metadata. Strip it before sending definitions to the model API.)

## MCP server wrapping

The **Model Context Protocol (MCP)** standardizes the tool boundary across processes. An MCP **server** exposes *tools* (callable functions with a JSON-Schema `inputSchema`), *resources* (readable data addressed by URI) and *prompts* (templates). An MCP **client** inside the agent host discovers them (`tools/list`) and invokes them (`tools/call`). Transports are **stdio** (the host launches the server as a local subprocess) and **Streamable HTTP** (remote servers). The older HTTP+SSE transport remains only for backward compatibility.

Wrap an existing API as an MCP server when **many agents or hosts** need the same tools (IDE assistants, several agent frameworks, a NeMo Agent Toolkit workflow), or when the tool owner must control the implementation, credentials and deployment separately from agent teams. In-process tools are simpler and faster when only one agent uses them.

```text
 ┌─────────── agent host ────────────┐        ┌──────── MCP server (team-owned) ─────────┐
 │ LLM ◀─▶ agent loop ◀─▶ MCP client │◀──────▶│ tools/list  → [{name, description,        │
 │          (tool registry built     │ Stream-│                 inputSchema, annotations}]│
 │           from tools/list)        │ able   │ tools/call  → wraps REST/DB with SERVER-  │
 └───────────────────────────────────┘ HTTP   │               SIDE credentials, validation │
                                              └────────────────────────────────────────────┘
```

Converting an MCP tool to an OpenAI-style tool definition is mechanical, `{name, description, inputSchema}` → `{"type":"function","function":{name, description, parameters: inputSchema}}`. The MCP specification also defines **tool annotations** (for example `readOnlyHint`, `destructiveHint`, `idempotentHint`). The spec calls them *hints*: a client must not trust them from an untrusted server. Third-party MCP servers are a supply-chain risk (tool poisoning, D9.10). Pin versions, review tool descriptions, and filter the tools you import to an allow-list.

## Sandboxed code execution

Code-writing agents (data analysis, "code interpreter", generated SQL) execute **untrusted** code. The model's output may be wrong, and it may be steered by a prompt injection in a retrieved document. Never `exec()` in the agent's own process. The isolation ladder:

| Level | Isolation | Notes |
|---|---|---|
| `exec` in-process | none | Access to your memory, env vars (API keys!), filesystem, network. Never |
| Subprocess + resource limits | weak | Same kernel, same user. Stops only accidents |
| Container (non-root, read-only FS, no network, CPU/mem/pids limits, seccomp) | good | Common baseline; dispose after each run or session |
| gVisor / microVM (e.g. Firecracker) | strong | Kernel-level isolation for multi-tenant, internet-exposed agents |
| Remote sandbox service | strong + operationally separate | Agent sends code, gets stdout/stderr back |

Sandbox essentials: **no ambient credentials** (empty env), **network egress off** by default (or allow-listed), **CPU/memory/wall-clock limits**, **output size limit** (and compaction), an **ephemeral filesystem**, and the result returned as data (stdout/stderr/exit status), never as further executable content.

## Least-privilege tool credentials

- Credentials live in the **runtime** (a secret store, injected into the tool wrapper), never in the prompt, the tool arguments or the model-visible context. Anything in context can be exfiltrated by an injection.
- **Scope per tool**: the `get_order` tool gets a read-only token for the orders API. `create_refund` gets a separate token restricted to refunds, ideally with an amount cap.
- **Scope per user/tenant**: act *on behalf of* the requesting user (OAuth token exchange or delegated tokens). Then the agent can't read data the user couldn't read, and cross-tenant access fails at the API, not in the prompt.
- **Short-lived** tokens, rotated, and audited per call (D8, D10.11).
- Text-to-SQL tools use a **read-only** database role and row-level security, not a "don't write" instruction in the prompt (D6.10).

## Context-window management inside the loop

Every step re-sends the whole history. Tool outputs dominate it: a search returns 20 documents, an API returns a 40 KB JSON, a code run prints a stack trace. Symptoms: context-length errors, cost that grows every step, "lost in the middle" degradation, and the system prompt's rules getting diluted.

Techniques, from cheapest to most expensive:

1. **Shape at the source**: the tool returns only needed fields, top-k items and a count ("showing 5 of 213"), plus a handle to fetch more (`next_page_token`, or `get_document(id)`).
2. **Hard caps with elision**: truncate each tool output to N tokens, keeping head and tail with an explicit marker `…[truncated 12,400 chars]…`, so the model knows data is missing and can ask for more.
3. **Age-based compaction**: keep the *latest* observations verbatim and replace older tool outputs with short stubs or summaries. Old observations are rarely needed verbatim once the model has acted on them.
4. **Offload**: store large results externally (a file, object store, scratchpad or memory) and put a reference in context. The model retrieves slices on demand.
5. **Summarize history**: when the history exceeds a threshold, replace the oldest complete turns with an LLM-written summary (task, facts learned, actions taken, open questions). This costs an extra LLM call and can lose details, so pin critical facts (IDs, amounts, user constraints).
6. **Sub-agent isolation**: delegate a noisy subtask to a sub-agent with its own context, and return only its conclusion (D1.11).

**Protocol-safe compaction.** Compaction must keep the message protocol valid. The system prompt and the original user request stay. An assistant message with `tool_calls` and its matching `tool` messages are removed or summarized **as a unit**. A `tool` message whose `tool_call_id` has no preceding assistant call is rejected by the API, and so is an assistant `tool_calls` message with missing results. Truncating *content* is always safe. Deleting *messages* needs unit awareness.

```text
[system] [user: task] [asst→call_1] [tool call_1: 30KB] [asst→call_2,call_3] [tool call_2] [tool call_3] [asst→call_4] [tool call_4]
   keep      keep     └────────── oldest units: summarize/stub ──────────┘                          └ latest: keep verbatim ┘
```

## Multimodal model and tool boundaries

A multimodal agent must preserve the relationship between **text, media, identity and time**. Converting every input to an untyped string loses information about what the model actually observed. A normalized input contract might contain:

```text
request_id, tenant_id, user_goal
parts[]:
  type: text | image | audio | transcript
  content_or_authorized_reference
  source_id, content_hash, timestamp_or_time_range
  preprocessing_version, access_scope
```

This is an application-level contract, not a claim that every inference endpoint accepts the same request schema. The model adapter translates authorized parts into the deployed model's supported API. Confirm modality support, encoding, size/resolution limits and streaming behavior before dispatch.

```mermaid
flowchart TD
  Input["Authorized request + source identity"] --> Kind{"Input representation"}
  Kind -->|image or chart| VLM["Vision-language inference or structured extraction"]
  Kind -->|audio| ASR["ASR + speaker/time alignment"]
  Kind -->|text| Text["Text validation + normalization"]
  VLM --> Evidence["Typed evidence + provenance"]
  ASR --> Evidence
  Text --> Evidence
  Evidence --> Agent["Reasoning and tool selection"]
  Agent --> Gate["Independent action validation"]
```

**Vision failure:** a chart value may be read correctly but assigned to the wrong series or axis. Retain page/region provenance and verify units and labels; a larger text context cannot reconstruct missing visual relationships. **Audio failure:** a wrong account number can be introduced by ASR while the downstream LLM follows the transcript perfectly. Preserve the original reference and recognition metadata, and confirm consequential identifiers before actions.

For streaming, distinguish **partial** and **final** transcript/model events. Partial ASR text can be revised; dispatching an irreversible tool call from an unstable fragment creates an avoidable race. Cancellation and speaker/turn IDs must remain attached to the corresponding stream so late output from a superseded turn is not treated as current.

In GPU-backed pipelines, image resolution, audio duration, preprocessing batches and host-device transfers can change memory and latency independently of the language-model token budget. Profile preprocessing and inference separately. Text-only throughput measurements do not establish multimodal capacity.

For implementations and adjacent mechanisms, continue with [multimodal ingestion](../../D06-knowledge-integration/lessons/01-ingestion-chunking-data-quality.md) and [Riva and the model lifecycle](../../D07-nvidia-platform/lessons/04-nemo-microservices-riva-enterprise.md).

## Implementation walkthrough

Compaction as a pre-step before every LLM call:

```python
def compact_history(messages, budget_tokens, keep_last_units=1, max_tool_chars=1500):
    msgs = [dict(m) for m in messages]
    units = group_into_units(msgs)            # [system], [user], [assistant+its tool msgs], ...
    # 1) truncate old tool outputs (content only -> always protocol-safe)
    for unit in units[:-keep_last_units]:
        for m in unit:
            if m["role"] == "tool":
                m["content"] = truncate_middle(m["content"], max_tool_chars)
    # 2) still too big? replace oldest complete units with one summary message
    while estimate_tokens(flatten(units)) > budget_tokens and droppable(units, keep_last_units):
        victim = pop_oldest_droppable_unit(units)
        append_to_summary(units, summarize(victim))   # LLM or rule-based
    return flatten(units)
```

Lab 3 implements this with a test that fails if any `tool` message is orphaned.

## NVIDIA implementation

- **NeMo Agent Toolkit MCP client**: the `mcp_client` function group connects to an MCP server (`server.transport`: `stdio`, `sse` or `streamable-http`, with `url` or `command`/`args`/`env`), discovers its tools and registers them as functions. `include`/`exclude` filter the tools and `tool_overrides` can rename a tool or rewrite its description. Its timeouts, reconnect and session settings are covered in Lesson 5.
- **NeMo Agent Toolkit MCP server**: `nat mcp serve --config_file …` publishes a workflow's functions as MCP tools (default `http://localhost:9901/mcp`, Streamable HTTP). `--tool_names` limits which are exposed. `nat fastmcp server run` is the alternative using the FastMCP runtime.
- **NeMo Agent Toolkit code execution**: the built-in `code_execution` function sends Python code to a **remote** sandbox server (a Piston server) with `timeout` (default 10 s) and `max_output_characters` (default 1,000) settings. Only a status, stdout and stderr (plus a session id) come back; files and in-memory objects stay in the sandbox, so code must print what the agent needs. The design pattern is the one above: remote isolation plus an output cap.
- **ReAct agent history cap**: `react_agent` has `max_history` (default 15 messages), a simple window-based bound on context growth.
- **NIM** returns `usage` token counts per request, which lets you drive token budgets and compaction thresholds. NIM's documentation also has a Tool Calling and MCP Integration page for using NIM-served models with MCP tools.
- **NeMo Guardrails** execution rails can check tool inputs and outputs (D9).

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| In-process function tools | One agent/team owns the tool | Many hosts need it; separate ownership or credentials | Fastest; no network hop |
| OpenAPI → tools (curated) | Existing REST APIs; quick coverage | Exposing the whole API surface to the model | Token cost scales with number of tools |
| MCP server wrapper | Tool shared across agents/IDEs/frameworks; owner controls creds and deploys | Single consumer, latency-critical inner loop | Extra hop; server to operate |
| Container sandbox | Running generated code, single-tenant | Hostile multi-tenant input (use microVM/gVisor) | Cold start 100s of ms–s; pool warm sandboxes |
| Remote sandbox service | Shared, audited execution environment | Tight data locality (moving data out) | Network hop |
| Truncate tool output (head+tail) | Always, as a floor | Output needed verbatim for exact values (fetch a slice instead) | Free |
| Summarize old turns | Long multi-step runs | Exact values in old turns still needed (pin them) | +1 LLM call per compaction |
| Offload + reference | Very large results (files, tables) | Model needs whole content at once | Storage + retrieval calls |

## Exam distinctions

- **"Convert the whole OpenAPI spec so the agent can do anything."** Tool schemas cost tokens on every call and hurt selection. Curate to the task and design task-level tools.
- **"Put the API key in the system prompt so the model can pass it to tools."** Credentials never enter model-visible context. The runtime injects them per tool, least privilege.
- **"Validating the generated code is as good as sandboxing it."** Static checks miss things. Isolation plus no credentials plus no egress plus resource limits is the control.
- **"MCP tool annotations like `readOnlyHint` make a tool safe."** They are hints, untrusted from unknown servers. Enforce side-effect policy in your runtime.
- **"MCP replaces function calling."** MCP standardizes how tools are *discovered and invoked across processes*. The LLM still sees tool definitions and emits tool calls.
- **"Drop the oldest messages to fit the window."** Dropping an assistant `tool_calls` message without its `tool` results (or the reverse) breaks the protocol, and dropping the system prompt or original request loses the task.
- **"A bigger context window removes the need for compaction."** Cost and latency still grow per step, and long-context quality degrades. Compaction is a cost control as well as a capacity control.

## Technical self-assessment

1. Your team wants its internal ticketing API usable from three agent frameworks and developers' IDE assistants, while the ticketing team keeps control of credentials. What do you build?
   <details><summary>Answer</summary>An MCP server owned by the ticketing team that wraps a curated set of task-level operations and holds the credentials server-side (ideally delegated per user). The agent hosts connect as MCP clients, for example the NeMo Agent Toolkit `mcp_client` function group with an `include` allow-list.</details>
2. Name four controls a sandbox for model-generated Python must have beyond "runs in a container".
   <details><summary>Answer</summary>Any four of: no credentials or secrets in the environment; network egress disabled or allow-listed; CPU, memory, process and wall-clock limits; output size cap; ephemeral, read-only or isolated filesystem; non-root user with a seccomp profile (or gVisor/microVM for multi-tenant); a fresh sandbox per session.</details>
3. After compaction, the next LLM call fails with an error about a `tool` message not following a matching tool call. What did the compaction do wrong?
   <details><summary>Answer</summary>It removed an assistant message containing `tool_calls` but kept (some of) its `tool` result messages, or removed only some results. Compaction must remove or summarize an assistant message and all its tool results as one unit. Content truncation alone is always safe.</details>

## Applied exam analysis

**Existing course bank Q39 · D2.8.** An HR assistant's `get_employee_records` tool uses one service account that can read every employee's record. A manager asks for their team's salaries. Because of an injected instruction in a shared note, the agent also retrieves the salaries of another department and shows them. The organization wants the records system's own permissions to decide what each user can see. What is the BEST remediation?

- **A.** Have the tool call the HR system with a short-lived token delegated from the requesting user (on-behalf-of), so the HR system enforces that user's permissions
- **B.** Add a system-prompt rule that managers may only view records for their own direct reports
- **C.** Filter the tool's output with a regex that removes salary fields for departments other than the manager's
- **D.** Rotate the service-account password weekly and store it in a secret manager instead of an environment variable

**Answer: A.** The tool holds more privilege than any single user, so any manipulation of the agent turns into a data leak (a confused deputy). Delegating the caller's identity means the record system enforces authorization. The agent can never get more than the user could get directly, whatever the prompt says.

- **B:** A prompt rule is exactly what the injection bypassed. It is not an enforcement point.
- **C:** Output filtering is brittle and keeps the over-privileged credential. Org structures and field names change.
- **D:** Better secret hygiene is good practice, but the account still reads everything, so the leak path remains.

## References

- Model Context Protocol, specification: https://modelcontextprotocol.io/specification
- Model Context Protocol, Tools (including annotations): https://modelcontextprotocol.io/docs/concepts/tools
- NeMo Agent Toolkit, MCP client: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html
- NeMo Agent Toolkit, MCP server: https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/mcp-server.html
- NeMo Agent Toolkit, Code Execution function: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/functions/code-execution.html
- NVIDIA NIM for LLMs, Tool Calling and MCP Integration: https://docs.nvidia.com/nim/large-language-models/latest/advanced-use-cases/tool-calling-and-mcp.html
- OpenAPI Specification: https://spec.openapis.org/oas/latest.html
- OWASP Top 10 for LLM Applications: https://owasp.org/www-project-top-10-for-large-language-model-applications/
- Liu et al., "Lost in the Middle: How Language Models Use Long Contexts" (2023): https://arxiv.org/abs/2307.03172
- gVisor: https://gvisor.dev/docs/
