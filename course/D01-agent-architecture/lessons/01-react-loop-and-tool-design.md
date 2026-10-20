---
id: D01-L01
title: "The ReAct Loop and Tool Design"
subtopics: [D1.1, D1.10]
minutes: 40
---
# The ReAct Loop and Tool Design

> After this lesson you can decide when a ReAct loop is the right control structure, which guards stop each of its failure modes, and how to design the tools it calls so that retries, parallelism and approvals are safe.

## Scope and prerequisites

**Prerequisites:** LLM message history; JSON objects; functions with inputs and outputs.

**Official study-guide objective references:** 1.2. **Local course tags:** D1.1, D1.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The ReAct step
2. Cost grows faster than steps
3. Failure modes and their guards
4. Tool schema design (D1.10)

## Problem and design context

Almost every agent architecture on the exam is a variation on one loop: the model reasons, calls a tool, reads the result, and decides again. ReAct (Yao et al., 2022) named that loop. Its strength is adaptivity, because each step is conditioned on what the last tool actually returned. Its weaknesses are cost, latency and non-termination. Exam questions in this area usually hinge on one of two things:

1. **Is the task observation-dependent?** If later steps depend on earlier results, ReAct (or a replanning variant) is justified. If they don't, a plan-first or fixed workflow is cheaper (Lesson 2).
2. **What stops the loop?** Unbounded loops are a production incident waiting to happen. The exam likes to see which guard fits which failure: step cap, token/cost budget, repetition detection, timeouts, or tool error handling.

The loop is only as good as its tools. Tool names, descriptions and schemas are the prompt the model reads. Side-effect semantics decide whether a retry is harmless or duplicates a payment. So tool schema design (D1.10) is taught here, next to the loop that consumes it.

## Agent state, policy and transition semantics

An agent combines a **policy** that selects actions with a runtime that maintains state, executes permitted actions and records observations. The model is one component of that system. A useful state representation is:

```text
s_t = (goal, message_history, tool_observations,
       remaining_budget, pending_operations, termination_status)

a_t     = policy_theta(s_t)              # proposed tool call or final answer
v_t     = validate(a_t, identity, state) # schema + business rules + authority
o_t     = execute(a_t)                   # only if v_t permits dispatch
s_(t+1) = transition(s_t, a_t, o_t)       # preserve both evidence and effect state
```

**Reactive control** selects the next action from the current observation/state. **Deliberative control** reasons over an explicit plan before execution. A **hybrid controller** maintains a plan but revises it when observations invalidate assumptions. ReAct is observation-conditioned; Plan-and-Execute can be hybrid; a fixed workflow defines control transitions in advance. These distinctions concern control policy, not whether a component happens to use an LLM.

```mermaid
sequenceDiagram
  participant P as Policy / LLM
  participant R as Agent runtime
  participant V as Validation and authority
  participant T as Tool service
  P->>R: a_t = refund(order=42, amount=40), call_id=c7
  R->>V: schema, refundable balance, identity, approval
  alt rejected
    V-->>R: structured rejection
    R-->>P: observation correlated to c7
  else permitted
    V-->>R: authorized proposal
    R->>T: operation key k42 + request
    T-->>R: result or timeout
    R->>R: persist confirmed or unknown effect state
    R-->>P: observation correlated to c7
  end
```

Three identifiers have different responsibilities. A **tool-call ID** correlates a model request and its observation. A **run/thread ID** identifies the agent execution or conversation. An **idempotency key** identifies a business operation for deduplication at the destination. Reusing a tool-call ID without destination-side deduplication does not make a payment idempotent.

A historical ReAct trace may expose a textual `Thought` field. A native tool-calling runtime need not expose private reasoning to implement observation-conditioned control. The inspectable execution evidence is the selected operation, arguments, validation result, returned observation and state transition.

The loop can terminate because it has a supported answer, because a resource limit is reached, or because the task cannot proceed safely. These are different terminal outcomes. “Stopped” should not be silently represented as “success.”

## The ReAct step

Each iteration has three parts:

| Part | Produced by | Content |
|---|---|---|
| **Thought** | LLM | Free-text reasoning about what to do next |
| **Action** | LLM | A tool name plus arguments (text format or native tool call) |
| **Observation** | Runtime | The tool's result, appended to the context |

The next Thought is conditioned on the whole history, including every Observation. The loop ends when the model emits a **final answer** instead of an Action.

```mermaid
flowchart LR
    U[User question] --> T[Thought]
    T --> D{Action or<br/>Final Answer?}
    D -- Action --> X[Execute tool]
    X --> O[Observation appended<br/>to context]
    O --> G{Guards OK?<br/>steps / tokens / repeats / time}
    G -- yes --> T
    G -- no --> S[Stop: partial answer<br/>or escalate]
    D -- Final Answer --> A[Answer]
```

There are two ways to express the Action:

- **Text-format ReAct.** The model writes `Thought: … Action: tool_name Action Input: {...}` and a parser extracts it. This works with any instruction-following model, but it can fail to parse. NeMo Agent Toolkit's `react_agent` uses this format by default (recent releases add an opt-in `use_native_tool_calling` flag). It has `parse_agent_response_max_retries` and `raise_on_parsing_failure` settings to deal with malformed output.
- **Native tool calling.** The model returns structured `tool_calls` with an id, a name and JSON arguments, and the runtime answers each with a `tool` message carrying the same `tool_call_id`. There is no free-text action format to parse; JSON arguments and the returned envelope still require validation, and several tool calls can come back in one turn. NeMo Agent Toolkit's `tool_calling_agent` uses this format and requires a model that supports function calling.

Both are "ReAct" in the architectural sense: reason → act → observe → repeat.

## Cost grows faster than steps

Every iteration re-sends the growing history. If each step adds *k* tokens of thought, call and observation on top of a base prompt *P*, then step *i* costs about *P + i·k* input tokens. Total input tokens grow roughly **quadratically** with the number of steps, while the LLM call count grows linearly. This is why "just raise the step limit" is expensive, and why context compaction (D2.9) matters for long loops.

## Failure modes and their guards

| Failure mode | Symptom | Guard |
|---|---|---|
| Infinite / very long loop | Never emits a final answer | **Max steps / max tool calls** |
| Runaway spend | Few steps, but huge observations or long thoughts | **Token or cost budget** across the run |
| Repetition loop | Same tool + same args again and again | **Repeat detection** on canonicalised (name, args) |
| Oscillation | A, B, A, B … | Repeat detection with a window; step cap as backstop |
| Hung tool | One call never returns | **Per-tool timeout** + overall wall-clock deadline |
| Tool error crashes run | Exception propagates | **Errors as observations** (bounded retries) |
| Unparseable output | Text ReAct format broken | Parse retries with a cap, or native tool calling |
| Hallucinated tool/args | Unknown tool name, invalid args | Schema validation; error message listing valid tools |
| Early wrong step compounds | Confident but wrong final answer | Better tools/descriptions, verification step (Lesson 2) |

Two points are easy to get wrong:

- **No single guard is sufficient.** A step cap does not bound tokens (three steps with 40k-token observations). A token budget does not bound wall-clock time (a hung tool). Production loops combine several guards.
- **Hitting a guard should degrade gracefully.** Return the partial findings, say the task was not finished, or escalate to a human (D10.3). Don't silently return nothing.

## Tool schema design (D1.10)

A tool definition is three things the model sees: a **name**, a **description**, and a **parameter schema** (JSON Schema). Across OpenAI-style function calling, NIM tool calling and MCP (`name`, `description`, `inputSchema`), the design rules are the same.

**Granularity.** Too coarse, e.g. `execute_sql(query)` or `update_record(fields: object)`: the blast radius is huge, validation is hard, and the model has to invent structure. Too fine, e.g. `get_customer_first_name`, `get_customer_last_name` …: the loop needs many more steps, and the tool list overwhelms the model. Aim for one tool per **user-meaningful operation** with a small, typed parameter set. Model selection accuracy tends to fall as the number of tools grows, so large toolsets are often split across specialist agents or filtered per request (Lesson 3/4).

**Parameters.**
- Use `enum` for closed sets, so the model picks instead of inventing values.
- Mark `required` fields.
- Set `additionalProperties: false`.
- Use descriptive parameter names (`ticket_id`, not `id2`).
- Add a format hint in the description ("ISO-8601 date").

The tool description is part of the prompt. Say *when* to use the tool, not just what it does.

**Side-effect classification.** Classify every tool:

| Class | Example | Safe to auto-retry? | Parallelisable? | Needs approval? |
|---|---|---|---|---|
| Read-only | `get_ticket`, `search_docs` | Yes | Yes | Rarely |
| Idempotent write | `set_status(id, "resolved")`, `PUT` | Yes | Usually | Depends on impact |
| Non-idempotent write | `add_comment`, `send_email`, `charge_card` | **Only with an idempotency key** | Careful | Often |
| Destructive / irreversible | `delete_ticket`, `wire_funds` | No | No | **Yes** (HITL, D10.1) |

**Idempotency** means that repeating a call with the same arguments has no additional effect. It matters because agents retry, both after timeouts and because models re-issue calls. For non-idempotent operations, the standard fix is an **idempotency key**: the caller sends a unique key per *logical* operation, and the server deduplicates. The key must be stable across retries of the same action (derived from the run and step id, not freshly random on each retry).

MCP expresses this classification as **tool annotations**: `readOnlyHint` (default false), `destructiveHint` (default true, meaningful only when not read-only), `idempotentHint` (default false) and `openWorldHint` (default true). The spec says clients must treat annotations as **untrusted** unless they come from a trusted server. A hint can inform the UX (e.g. show a confirmation). It is not a security control.

**Errors.** A tool that raises an exception ends the loop. A tool that returns a clear error string lets the model correct itself, e.g. "ERROR: unknown tool 'web_search'. Available: lookup, calculator" or "status must be one of open, pending, resolved". MCP makes the same distinction:
- **Protocol errors** (unknown tool, invalid arguments) are JSON-RPC errors.
- **Execution errors** (API failed, record not found) are returned in the result with `isError: true` so the model can see them.

## Implementation walkthrough

A bounded native-tool-calling loop (the full version is Lab 1):

```python
def run_react(llm, question, registry, tool_schemas, budget):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    seen, calls, tokens = {}, 0, 0
    while True:
        if calls >= budget.max_steps:
            return stop("max_steps")                  # checked BEFORE paying for a call
        reply = llm.chat(messages, tools=tool_schemas)
        calls += 1
        tokens += reply.usage["prompt_tokens"] + reply.usage["completion_tokens"]
        if not reply.tool_calls:
            return answer(reply.content)              # Thought + Final Answer
        messages.append(reply.to_message())           # Thought + Action(s)
        for call in reply.tool_calls:
            key = call.name + json.dumps(call.arguments, sort_keys=True)
            seen[key] = seen.get(key, 0) + 1
            if seen[key] > budget.max_repeat:
                return stop("loop_detected")
            obs = execute_tool(registry, call)        # never raises: errors become text
            messages.append({"role": "tool", "tool_call_id": call.id, "content": obs})
        if tokens >= budget.max_tokens:
            return stop("budget")
```

A well-designed tool schema (OpenAI/NIM function-calling format):

```json
{
  "type": "function",
  "function": {
    "name": "set_ticket_status",
    "description": "Set a support ticket's status. Use after the issue is confirmed fixed or needs customer input. Repeating the same call has no further effect.",
    "parameters": {
      "type": "object",
      "properties": {
        "ticket_id": {"type": "string", "description": "Ticket id like 'T-1042'"},
        "status": {"type": "string", "enum": ["open", "pending", "resolved"]}
      },
      "required": ["ticket_id", "status"],
      "additionalProperties": false
    }
  }
}
```

The same tool as an MCP server would list it (`tools/list`), with annotations:

```json
{
  "name": "set_ticket_status",
  "description": "Set a support ticket's status ...",
  "inputSchema": {"type": "object", "properties": {"...": "..."}, "required": ["ticket_id", "status"]},
  "annotations": {"readOnlyHint": false, "destructiveHint": false, "idempotentHint": true, "openWorldHint": false}
}
```

## NVIDIA implementation

NeMo Agent Toolkit (NAT, the `nat` CLI) ships both loop styles as workflow or function types configured in YAML:

```yaml
llms:
  nim_llm:
    _type: nim
    model_name: meta/llama-3.3-70b-instruct
    temperature: 0.0

functions:
  current_datetime:
    _type: current_datetime

workflow:
  _type: react_agent            # text-format Thought/Action/Observation loop
  tool_names: [current_datetime]
  llm_name: nim_llm
  max_tool_calls: 15            # loop guard (documented default: 15)
  parse_agent_response_max_retries: 2
  pass_tool_call_errors_to_agent: true
  verbose: true
```

Documented `react_agent` options relevant to D1.1:
- `max_tool_calls` (default 15).
- `parse_agent_response_max_retries` (default 1), which "prevents the agent from getting into infinite hallucination loops".
- `tool_call_max_retries` (default 1).
- `pass_tool_call_errors_to_agent` (default true): tool errors become observations.
- `raise_on_parsing_failure`.
- `max_history` (default 15 messages).
- `include_tool_input_schema_in_tool_description` (default true), which appends each tool's JSON input schema to its description. That is tool schema design in action.

A custom `system_prompt` must keep the `{tools}` and `{tool_names}` variables and the ReAct output format.

`_type: tool_calling_agent` uses native function calling. It has `max_iterations` (default 15), `handle_tool_errors` (default true: errors are returned as a tool message so the agent can retry) and `return_direct` (tools whose output goes straight to the user without another LLM pass). The NAT docs list ReAct's limitations as more LLM calls, prompt sensitivity, error propagation in long chains, and **no parallelism**. They position tool-calling agents as more efficient for structured tasks that don't need intermediate reasoning.

Models: any OpenAI-compatible NIM endpoint (hosted on build.nvidia.com or self-hosted) serves the LLM. Tool calling needs a model and NIM configuration that support it. Check the model's NIM documentation before choosing `tool_calling_agent`.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Text-format ReAct (`react_agent`) | Model lacks native tool calling; you want visible reasoning traces | You need strict structured calls; small models that drift from format | N+1 LLM calls; parse retries add calls |
| Native tool-calling loop (`tool_calling_agent`) | Model supports function calling; structured APIs; parallel calls in one turn | Heavy multi-step reasoning between calls is needed | Fewer tokens per step; still N+1 calls |
| Single tool call, no loop | Task is one lookup/action | Results must be interpreted before the next step | 1–2 calls |
| Plan-first (ReWOO / plan-and-execute, Lesson 2) | Steps are known up front and don't depend on observations | Environment is unpredictable | ~2 LLM calls + tools |
| Coarse tool (`execute_sql`) | Trusted analysts, sandboxed, read-only replicas | Untrusted input, write access | Few steps, high risk |
| Fine-grained typed tools | Production writes, audited domains | Toolset would exceed what the model can select from | More steps, safer |

## Exam distinctions

- **"Increase max iterations" as a fix for a looping agent.** It raises the cost ceiling but doesn't fix the cause: repetition, a bad tool description, or a missing stop condition. Detect repetition and fix the tool or prompt.
- **Believing a step cap bounds cost.** It bounds calls, not tokens. Large observations or long histories can blow the budget within the cap. You need a token/cost budget too.
- **Treating retries as always safe.** Retrying a non-idempotent write (send email, charge card) duplicates it unless the server dedupes on an idempotency key that stays stable across retries.
- **Thinking MCP annotations enforce safety.** `destructiveHint`/`readOnlyHint` are hints and untrusted unless the server is trusted. Enforcement belongs in the host or server (approvals, scopes, allow-lists).
- **Raising exceptions for tool failures.** The loop dies. Return the error as the observation (NAT: `pass_tool_call_errors_to_agent`, `handle_tool_errors`) so the model can recover, and cap the retries.
- **"ReAct is parallel because it can call many tools."** Classic ReAct is sequential: think → act → observe. Native tool calling may return several calls in one turn, but ReAct as an architecture is still the observation-conditioned sequential loop.
- **One giant generic tool is simpler.** It moves the complexity into the model's arguments and widens the blast radius. Narrow, typed, enum-constrained tools are easier to validate, audit and approve.

## Technical self-assessment

1. An agent's traces show it calling `search(query="Q3 revenue")` six times in a row before hitting `max_tool_calls`. Which guard would have stopped it earliest, and what should you fix?
<details><summary>Answer</summary>Repetition detection on the canonicalised (tool, args) pair would stop it at the 2nd or 3rd identical call. The root cause is usually that the observation doesn't answer the question and the model has no better move. Fix the tool (return "no results, try …") or the description, or give the agent a way to stop ("say you could not find it"). Raising the step cap only makes it more expensive.</details>

2. Which of these tools need an idempotency key: `get_invoice`, `set_invoice_status(id, "paid")`, `add_invoice_note`, `refund_payment(amount)`?
<details><summary>Answer</summary>`add_invoice_note` and `refund_payment`. They are non-idempotent: each call adds another note or another refund. `refund_payment` is also high-impact and should go through an approval gate. `get_invoice` is read-only, and `set_invoice_status` is an idempotent write (setting the same value twice changes nothing).</details>

3. When should a NAT tool failure be surfaced to the agent rather than raised?
<details><summary>Answer</summary>When the model can plausibly recover: wrong arguments, not found, a transient error it could retry. Surface it as an observation (`pass_tool_call_errors_to_agent: true` / `handle_tool_errors: true`) and bound the retries. Raise (fail fast) when continuing is unsafe or pointless, e.g. auth failures, policy violations, or a corrupted state.</details>

## Applied exam analysis

**Existing course bank Q21 · D1.1.** A ReAct agent for SRE triage calls `get_pod_logs`, which returns up to 40k tokens of raw log text per call; a typical run makes 8 tool calls. Cost per run is far above the team's estimate of "8 × 40k tokens", and late-step reasoning often misses errors buried in early logs. The team must keep ReAct's step-by-step adaptivity. Which change BEST addresses both symptoms?

- **A.** Move to a model with a larger context window so that all eight raw log dumps fit without any truncation
- **B.** Cap the loop at four tool calls so that the history never holds more than four log dumps at a time
- **C.** Switch to ReWOO so the planner never sees the logs and only the solver reads them, once, at the end
- **D.** Have the tool return a compact observation (error lines, counts, a fetch-more handle), not raw logs

**Answer: D.** Each ReAct step re-sends the whole history, so every large observation is paid for again on every later step — total tokens grow roughly quadratically with step count. Huge observations also bury the signal. Compacting observations at the tool boundary cuts both cost and distraction while keeping the adaptive loop.

- **A:** More room does not stop the re-sending cost, and long contexts still dilute attention on early content.
- **B:** Reduces capability, and four 40k dumps are still re-sent on each step.
- **C:** Violates the adaptivity constraint, and the solver would still read hundreds of thousands of tokens.

## References

- Yao et al., *ReAct: Synergizing Reasoning and Acting in Language Models* (2022): https://arxiv.org/abs/2210.03629
- NeMo Agent Toolkit, ReAct agent: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/react-agent/
- NeMo Agent Toolkit, Tool Calling agent (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/tool-calling-agent/tool-calling-agent.md
- NeMo Agent Toolkit, ReAct agent configuration (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/react-agent/react-agent.md
- Model Context Protocol, Tools (2025-06-18): https://modelcontextprotocol.io/specification/2025-06-18/server/tools
- MCP schema (`ToolAnnotations`): https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2025-06-18/schema.ts
- NVIDIA Technical Blog, *Introduction to LLM Agents*: https://developer.nvidia.com/blog/introduction-to-llm-agents/
- Anthropic, *Building effective agents*: https://www.anthropic.com/engineering/building-effective-agents
