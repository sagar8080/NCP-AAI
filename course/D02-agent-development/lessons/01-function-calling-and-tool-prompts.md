---
id: D02-L01
title: "Function Calling, Parallel Tool Calls and Tool Prompts"
subtopics: [D2.1, D2.3, D2.5]
minutes: 40
---
# Function Calling, Parallel Tool Calls and Tool Prompts

> After this lesson you can design a tool schema the model will call correctly, choose the right `tool_choice`, run and merge parallel tool calls without breaking the message protocol, and write system prompts and tool descriptions that steer tool use.

## Scope and prerequisites

**Prerequisites:** Agent loop and tool-schema vocabulary. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](../../D01-agent-architecture/lessons/01-react-loop-and-tool-design.md).

**Official study-guide objective references:** 1.6, 2.1, 2.3. **Local course tags:** D2.1, D2.3, D2.5. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The function-calling contract
2. JSON Schema features that matter
3. `tool_choice`: who decides whether a tool is called
4. Parallel tool calls and result merging
5. Prompt engineering for agents

## Problem and design context

Every agent framework, NeMo Agent Toolkit included, sits on one primitive: the model returns a structured request to call a function, your code runs it, and the result goes back into the conversation. Most production agent bugs are failures of that contract. The model picks the wrong tool because two descriptions overlap. It invents an argument because the schema allowed free text where an enum belonged. A 400 error comes back because a `tool` message referenced a `tool_call_id` that didn't exist, or because one of three parallel calls got no answer. The exam tests this layer directly: required fields, enums, `tool_choice` semantics, how parallel calls are identified and merged, and how prompt text (including the tool description) shapes behaviour.

## The function-calling contract

With function calling (also called tool calling), you send the model a list of **tool definitions** alongside the messages. Each definition is a name, a natural-language description and a **JSON Schema** for the arguments. The model does not execute anything. It emits an assistant message whose `tool_calls` array holds one or more `{id, function: {name, arguments}}` objects. `arguments` is a JSON **string** that the model generated token by token.

```text
 ┌──────────┐  messages + tools[]        ┌───────────┐
 │  Agent   │ ─────────────────────────▶ │   LLM /   │
 │  runtime │                            │   NIM     │
 │          │ ◀───────────────────────── │           │
 │          │  assistant{tool_calls:[    └───────────┘
 │          │    {id:"call_a", name:"get_order", arguments:"{\"order_id\":\"A17\"}"},
 │          │    {id:"call_b", name:"get_policy", arguments:"{\"region\":\"EU\"}"} ]}
 │          │
 │  validate args ─▶ execute (in parallel) ─▶ tool messages:
 │          │    {role:"tool", tool_call_id:"call_a", content:"..."}
 │          │    {role:"tool", tool_call_id:"call_b", content:"..."}
 │          │ ─────────────────────────▶ next LLM call (sees all results)
 └──────────┘
```

Three consequences follow from this picture:

1. **The schema is a request, not a guarantee.** Unless the server constrains decoding (Lesson 2), `arguments` can be invalid JSON, miss required fields or hold values outside an enum. Your runtime validates before it executes.
2. **The runtime owns side effects.** The model only proposes. Authorization, confirmation and idempotency live in your code (Lesson 3, Lesson 4).
3. **The `id` is the join key.** Every tool result message carries the `tool_call_id` of the call it answers. The OpenAI-compatible protocol requires that every call in an assistant message is answered before the next assistant turn. If one is missing, the server rejects the request.

## JSON Schema features that matter

| Schema feature | What it buys you | Typical use |
|---|---|---|
| `type` | Rejects `"5"` where an integer is expected | counts, IDs, amounts |
| `required` | The model learns which arguments it must supply, and your validator can reject omissions | the primary key of the operation |
| `enum` | Closes the value set, so the model can't invent `"urgent!!"` | status, region, priority |
| `minimum`/`maximum`, `maxLength`, `pattern` | Bounds and formats | page sizes, order-ID formats |
| `additionalProperties: false` | Rejects hallucinated extra arguments | every object you control |
| `description` on each property | Tells the model *how* to fill it (units, format, where the value comes from) | dates ("ISO-8601, UTC"), currencies |

A well-designed tool definition:

```python
get_order = {
    "type": "function",
    "function": {
        "name": "get_order",
        "description": (
            "Look up ONE customer order by its order ID. Read-only. "
            "Use when the user mentions an order number (format A + digits, e.g. A1234). "
            "Do NOT use for refunds; use create_refund instead."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "pattern": "^A[0-9]+$",
                             "description": "Order ID exactly as the user wrote it, e.g. A1234"},
                "include": {"type": "array",
                            "items": {"type": "string", "enum": ["items", "shipping", "payments"]},
                            "description": "Optional sections to include; omit for summary only"},
            },
            "required": ["order_id"],
            "additionalProperties": False,
        },
    },
}
```

OpenAI's API has a `"strict": true` option on a function definition. It makes the server enforce the schema during decoding. It also imposes restrictions, for example every property must be listed in `required` (optional fields become nullable) and `additionalProperties` must be `false`. Other OpenAI-compatible servers may not honour `strict`. On NVIDIA NIM, the documented way to force a schema is guided decoding through `nvext` (Lesson 2). So don't assume `strict` is portable. Validate in your runtime regardless.

## `tool_choice`: who decides whether a tool is called

NIM's function-calling documentation lists the same four modes as the OpenAI API:

| `tool_choice` | Meaning | Use it when |
|---|---|---|
| `"auto"` (default when tools are sent) | The model decides whether to call a tool and which one | the normal agent loop |
| `"none"` | Tools are visible but the model must answer in text | the final "summarize for the user" turn, or to stop a loop |
| `"required"` | The model must call *some* tool, and it picks which | a router step that must dispatch, or extraction where text is useless |
| `{"type":"function","function":{"name":"X"}}` | The model must call tool `X` | forced extraction ("fill this form"), deterministic pipelines |

NIM also documents that `tool_choice` can only be set when `tools` is set, and vice versa. Forcing a tool (`required` or named) on every turn is a classic way to build an agent that **can never finish**, because there is no turn on which it is allowed to answer in plain text. Either force only specific steps, or give the model an explicit `final_answer` tool.

## Parallel tool calls and result merging

A model that supports parallel tool calling can emit several independent calls in one assistant message, for example fetching the order and the refund policy together. This saves a full LLM round trip per extra call, which is often the largest latency term in the loop. The mechanics:

- Each call has a unique `id` generated by the server (or by your runtime if the model/framework does not provide one).
- Your runtime may execute the calls concurrently. Completion order is arbitrary.
- You append **one tool message per call**, each with the matching `tool_call_id`. Keep the calls in the order they were emitted. Completion order would make traces non-deterministic, and some frameworks and tests expect emission order.
- A failed call still gets a tool message, with an error payload, so the model can react. A missing tool message breaks the protocol. An exception that aborts the whole batch throws away the successful results.

```python
from concurrent.futures import ThreadPoolExecutor

def execute_parallel(calls, registry):
    def run(call):
        try:
            return call.id, {"ok": True, "result": registry[call.name](**call.arguments)}
        except Exception as e:                       # the error becomes an observation
            return call.id, {"ok": False, "error": f"{type(e).__name__}: {e}"}
    with ThreadPoolExecutor(max_workers=8) as pool:
        done = dict(pool.map(run, calls))            # arbitrary completion order...
    return [{"role": "tool", "tool_call_id": c.id,   # ...but emission order in history
             "content": json.dumps(done[c.id])} for c in calls]
```

Parallelism is only safe when the calls are **independent**. If call B needs A's output, the model should emit A, see the observation, then emit B. Two parallel *writes* to the same resource are a race your runtime has to handle (serialize writes per resource, or refuse parallel writes). The OpenAI API exposes a `parallel_tool_calls` request flag to switch the behaviour off. Model support also varies: NIM's function-calling page states plainly that not all models support parallel tool calls. Check the model card, or detect the capability in tests. Don't assume it.

## Prompt engineering for agents

Agent prompts have three layers, and each does a different job:

1. **System prompt**: role, scope, hard rules and the *policy* for tool use: when to call tools versus answer directly, when to ask a clarifying question, what never to do (for example "never issue a refund above 500 EUR without calling `request_approval`"), and the stop condition ("when you have the answer, respond without calling tools").
2. **Tool descriptions**: the model reads them as prompt text. Each should say *what the tool does, when to use it, when not to use it (naming the sibling tool), the side effects, and the input format*. Overlapping descriptions are the main cause of wrong-tool selection. Fix overlaps by sharpening descriptions or merging tools before you add few-shot examples.
3. **Few-shot tool examples**: one or two short example trajectories (user → tool call with arguments → observation → answer) in the system prompt or as prior messages. They are most useful for argument *formatting* conventions and multi-step patterns. They cost tokens on every call, can make the model copy example values verbatim, and can bias it toward the tools shown. Keep them minimal and use obviously fake values.

```text
SYSTEM
You are the order-support agent for ACME EU.
Tools: use get_order for any order number; use get_policy for policy questions.
Rules:
- Call tools only when the answer depends on live data. Otherwise answer directly.
- If the order ID is missing or ambiguous, ask ONE clarifying question; do not guess.
- You may call independent tools in parallel.
- Refunds: never call create_refund unless the user explicitly asked for a refund.
- When you have enough information, answer in <= 5 sentences without calling tools.
Example:
  User: "Where is A99?" -> get_order({"order_id":"A99","include":["shipping"]})
```

The ReAct-style text protocol (Thought / Action / Action Input / Observation) predates native tool calling. Frameworks still use it for models without function calling, and NeMo Agent Toolkit's `react_agent` is built on it. With native tool calling (NeMo Agent Toolkit's `tool_calling_agent`), the structure lives in the API fields, and you don't need to parse it out of text.

## Implementation walkthrough

A minimal, correct loop with validation, parallel execution and a text-only final turn:

```python
from labs_common.llm import get_llm, tool_result_message

llm = get_llm()
messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
for step in range(6):                                   # hard cap (Lesson 3)
    final_turn = step == 5
    reply = llm.chat(messages, tools=TOOLS,
                     tool_choice="none" if final_turn else "auto")
    messages.append(reply.to_message())
    if not reply.tool_calls:
        break                                           # model answered in text
    for call in reply.tool_calls:                       # validate BEFORE executing
        problems = registry.check(call)                 # unknown tool? bad args?
        if problems:
            messages.append(tool_result_message(call, {"ok": False, "error": problems}))
    good = [c for c in reply.tool_calls if not registry.check(c)]
    messages += execute_parallel(good, registry)        # one tool msg per remaining call
```

Two details matter. First, invalid calls still get a tool message (an error observation) so the protocol stays complete and the model can repair its call. Second, the last iteration flips `tool_choice` to `"none"`, so the loop ends with an answer rather than a truncated trajectory. Lab 1 builds this loop with a schema validator and hallucinated-tool detection.

## NVIDIA implementation

- **NIM for LLMs** exposes an OpenAI-compatible `/v1/chat/completions` endpoint with `tools` and `tool_choice` (`none`, `auto`, `required`, or a named function). The same client code works against build.nvidia.com and a self-hosted NIM. NIM's function-calling docs state that parallel tool calls depend on the model. Check the model's support before you rely on them.
- **NeMo Agent Toolkit** turns your registered Python functions into tools. The function's input type (a Pydantic model or typed signature) becomes the argument schema, and the description you give becomes the tool description. The `tool_calling_agent` workflow uses the model's native tool calling. `react_agent` uses a text protocol and, by default, appends each tool's input schema to its description (`include_tool_input_schema_in_tool_description`). The `react_agent` docs list `system_prompt` (override) and `additional_instructions` (append to the base prompt). The `tool_calling_agent` config also accepts `system_prompt` and `additional_instructions` in the toolkit source. You can load long prompts from files with `file://` in the YAML (Lesson 5).
- **NeMo Guardrails** can sit in front of the loop to enforce policies the system prompt can only request (see D9). A system prompt is not a security boundary.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| `tool_choice: "auto"` | General agent steps | You need guaranteed dispatch | Baseline |
| `tool_choice: "required"` / named | Router or extraction steps with a known next action | Every turn of an open-ended loop (it can't stop) | Same tokens; fewer wasted text turns |
| `tool_choice: "none"` | Final synthesis turn; budget exhausted | Mid-task | Cheapest turn |
| Parallel tool calls | Independent reads (fan-out lookups) | Dependent calls; concurrent writes to one resource; model lacks support | Saves ~1 LLM round trip per extra call; more concurrent backend load |
| Many fine-grained tools | Distinct, well-separated operations | Descriptions overlap; >20–30 tools confuse selection | Tool schemas are prompt tokens on every call |
| Few coarse tools with enums | Related operations (`manage_ticket(action=enum)`) | Actions differ in risk (mixes read and destructive) | Fewer schema tokens |
| Few-shot tool examples | Formatting conventions, multi-step patterns | The description fix is enough; examples leak values | Adds tokens to every call |

## Exam distinctions

- **"The JSON schema guarantees valid arguments."** It doesn't. Without constrained decoding the model can still emit invalid or extra arguments. Validate in the runtime.
- **"`tool_choice: required` makes the agent more reliable."** Applied to every turn it removes the only exit, a text answer. Use it per step.
- **"Parallel results can be appended in completion order without IDs."** Each result must carry its `tool_call_id`, and every call must be answered. Order by emission for determinism.
- **"If one parallel call fails, raise."** Return an error observation for that call and keep the others. The model can retry or work around it.
- **"The model executes the tool."** The model only emits a request. Your runtime executes, authorizes and owns side effects.
- **"A better system prompt fixes wrong-tool selection."** The usual root cause is overlapping or vague *tool descriptions*. Fix those first (name the sibling tool, state when not to use it).
- **"Every OpenAI-compatible server supports `strict: true` and parallel calls."** Both are provider- and model-dependent. On NIM, use `nvext.guided_json` to constrain output and check model support for parallel calls.

## Technical self-assessment

1. Your agent calls `get_order` and `get_policy` in parallel. `get_policy` times out. What do you append to the history before the next LLM call?
   <details><summary>Answer</summary>Two tool messages, in emission order: one with `tool_call_id` of the `get_order` call holding its result, and one with the `get_policy` call's ID holding an error payload (for example `{"ok": false, "error": "TimeoutError ..."}`). Omitting the failed one breaks the protocol, and raising throws away the successful result.</details>
2. A support agent sometimes calls `create_refund` when users only ask about refund *policy*. Name the two cheapest fixes, in order.
   <details><summary>Answer</summary>(1) Sharpen the tool descriptions: `create_refund` states it performs a refund and must be used only when the user explicitly requests one, and names `get_policy` as the tool for policy questions. (2) Add a system-prompt rule. Tighter still: classify `create_refund` as a write that requires confirmation in the runtime, so a wrong selection can't do damage.</details>
3. Why does forcing `tool_choice: "required"` on every loop iteration usually produce a runaway loop?
   <details><summary>Answer</summary>The model is never allowed to return a text-only answer, so it keeps calling tools until the iteration cap stops it. Force tools only on specific steps, provide an explicit `final_answer` tool, or switch to `"none"` on the final turn.</details>

## Applied exam analysis

**Existing course bank Q21 · D2.1.** A payments agent calls `issue_refund(order_id: string, amount: number)`, where `amount` is described as "the refund amount". The payments backend interprets `amount` in minor currency units (cents). The model sometimes sends `19.99` and sometimes `1999` for the same $19.99 refund, and one customer was refunded $0.20. The team wants the interface itself to make the correct value unambiguous. What is the BEST change?

- **A.** Enforce the existing schema with guided decoding so that `amount` is always emitted as a valid JSON number
- **B.** Add a system-prompt line saying that refunds are always in US dollars and should be given precisely to two decimal places, as on the invoice
- **C.** Set `tool_choice` to the named `issue_refund` function on refund turns so that the model focuses on this one tool
- **D.** Rename the parameter to `amount_cents`, type it as an integer with a minimum and maximum, and describe it with an example ("1999 = $19.99")

**Answer: D.** The ambiguity lives in the interface: a parameter called "amount" of type `number` accepts both interpretations. Putting the unit in the name, restricting the type to integer, adding bounds, and giving a worked example in the description remove the ambiguity where the model reads it. The backend can still validate against the order total.

- **A:** Both `19.99` and `1999` are valid numbers, so constraining to the current schema changes nothing.
- **B:** This contradicts the backend's minor-unit contract and leaves the schema ambiguous. Two-decimal dollars would then be wrong by a factor of 100.
- **C:** Forcing the tool choice addresses tool selection, not the unit of an argument.

## References

- NVIDIA NIM for LLMs, Function (Tool) Calling: https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html
- NVIDIA NIM for LLMs, Tool Calling and MCP Integration: https://docs.nvidia.com/nim/large-language-models/latest/advanced-use-cases/tool-calling-and-mcp.html
- NeMo Agent Toolkit, Tool Calling Agent: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/tool-calling-agent/index.html
- NeMo Agent Toolkit, ReAct Agent: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/react-agent/index.html
- OpenAI, Function calling guide: https://platform.openai.com/docs/guides/function-calling
- JSON Schema reference: https://json-schema.org/understanding-json-schema/reference
- Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models" (2022): https://arxiv.org/abs/2210.03629
- Schick et al., "Toolformer" (2023): https://arxiv.org/abs/2302.04761
