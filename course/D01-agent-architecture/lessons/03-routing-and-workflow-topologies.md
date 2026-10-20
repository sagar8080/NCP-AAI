---
id: D01-L03
title: "Routing, Workflows and Parallel Execution"
subtopics: [D1.4, D1.7]
minutes: 35
---
# Routing, Workflows and Parallel Execution

> After this lesson you can decide when a task should be a deterministic workflow (sequential, parallel, DAG), when a single-pass router in front of specialists is enough, and when you actually need an autonomous agent loop.

## Scope and prerequisites

**Prerequisites:** Sequential dependencies; plan versus observation-conditioned control. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](01-react-loop-and-tool-design.md); [D01-L02 · Plan-and-Execute, ReWOO and Reflection Loops](02-planning-and-reflection-patterns.md).

**Official study-guide objective references:** 1.5, 1.6. **Local course tags:** D1.4, D1.7. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Workflows vs autonomous agents
2. Router agents and intent routing (D1.4)
3. Sequential executors and pipelines (D1.7)
4. Parallel executors: fan-out / fan-in
5. DAG workflows
6. Choosing the control structure

## Problem and design context

"Agentic" does not mean "let the LLM decide everything". Most production systems are mostly **workflows**, where the control flow is fixed by code or configuration, with LLM calls inside them and autonomy only where it pays for itself. The exam tests whether you can spot three situations:

- A problem that does not need an agent loop at all.
- A classify-once-and-dispatch problem, where an **intent router** in front of specialists beats one generalist agent with 40 tools.
- Independent subtasks that should **fan out** in parallel and fan back in, instead of running one after another inside a ReAct loop.

## Workflows vs autonomous agents

| | Workflow (deterministic control flow) | Autonomous agent |
|---|---|---|
| Who decides the next step | Code / config / graph edges | The LLM, at run time |
| Paths | Known and enumerable | Open-ended |
| Testing | Unit-test each step; path coverage | Trajectory evaluation (D3.1), statistical |
| Cost / latency | Predictable, bounded | Variable; needs guards |
| Failure handling | Explicit per step | The model must notice and recover |
| Best for | Repeatable processes, compliance, SLAs | Open-ended research, debugging, exploration |

A useful rule: **use the least autonomy that solves the task.** Start with a single LLM call, then a fixed workflow, and adopt an agent loop only when the path genuinely cannot be known in advance. You can mix them. A workflow can contain an agent as one node (for example, an "investigate" step), and an agent can call a workflow as a tool.

## Router agents and intent routing (D1.4)

A **router** classifies the request once and dispatches it to exactly one branch: a specialist agent, a pipeline, a tool, or a model tier. It is single-pass: it neither loops nor combines branches.

```mermaid
flowchart LR
    U[Request] --> R{Router<br/>LLM classifier / embedding /<br/>rules / small model}
    R -- billing --> B[Billing agent<br/>5 tools]
    R -- tech --> T[Tech-support agent<br/>6 tools]
    R -- shipping --> S[Shipping pipeline]
    R -- low confidence --> G[Generalist or<br/>clarifying question / human]
```

Why route instead of using one generalist agent:

- **Smaller tool sets per agent.** Choosing among many similar tools degrades selection accuracy and bloats every prompt with tool schemas. A router lets each specialist see only its own tools.
- **Specialised prompts and models.** Each branch can have its own system prompt, guardrails and model size. Easy intents can go to a small, cheap model and hard ones to a large model (D4.8 cascades).
- **Isolation and ownership.** Teams own branches, and one branch's failures and prompt changes do not destabilise another's.
- **Cost and latency.** One cheap classification plus one focused branch is usually cheaper than a generalist reasoning over everything.

What a router costs you:

- **Single-branch limitation.** "Refund my duplicate charge *and* where is my package?" needs two specialists, and a router picks one. Handle multi-intent requests with a supervisor (Lesson 4), fan-out to several branches, or intent splitting.
- **Misrouting is silent.** The branch confidently answers the wrong question. Mitigate with a confidence threshold, a fallback branch (generalist, clarification, or human), and routing accuracy as a tracked metric.
- **Branch descriptions are the prompt.** Routing quality depends on clear, non-overlapping branch descriptions, exactly like tool descriptions.

Router implementations range from keyword rules and embedding similarity to intent examples, a fine-tuned small classifier, or an LLM with structured output (an enum of branch names). Constrained output such as an enum or guided decoding prevents the router from inventing branches.

## Sequential executors and pipelines (D1.7)

In a **sequential executor**, step *i*'s output becomes step *i+1*'s input: extract → analyse → report. It is the simplest workflow. It is deterministic and easy to test, and its latency is the sum of the steps. Two design questions come up:

- **Type compatibility.** Does step 1's output shape match step 2's input?
- **Early exit.** What happens when a middle step fails or determines that nothing more needs to be done?

## Parallel executors: fan-out / fan-in

When subtasks are independent, you can **fan out** (run them concurrently) and **fan in** (merge the results):

```text
                 ┌─> topic_agent   ─┐
input ─ fan-out ─┼─> urgency_agent ─┼─ fan-in (merge/aggregate) ─> synthesis
                 └─> risk_agent    ─┘
latency ≈ max(branch) + merge            vs  sum(branch) sequentially
cost    = sum(branch)  (parallelism saves time, not tokens)
```

Fan-in strategies:
- **concatenate** the results, labelled by branch;
- **aggregate** them with an LLM call;
- **vote or select** among them (self-consistency, best-of-N);
- **structured merge**, where each branch fills different fields.

For partial failures, decide whether the fan-in waits for all branches, takes the first *k*, or proceeds with error markers, and set a per-branch timeout so that one slow branch does not set the latency of the whole step.

Map-reduce is the dynamic form: the number of branches depends on the data (one branch per document or per sub-question). Graph frameworks support this directly. LangGraph's `Send` API, for example, dispatches a node once per item.

## DAG workflows

Generalise both into a **directed acyclic graph** whose edges are data dependencies. Topological order gives execution **waves**: everything in a wave can run concurrently. Critical-path length, not node count, sets the latency. DAGs can be written by humans (a workflow), emitted by an LLM planner (LLMCompiler, Lesson 2), or defined as a graph with conditional edges (Lesson 5). Autonomous agents add **cycles**, and cycles are where termination guards become mandatory.

## Choosing the control structure

```mermaid
flowchart TD
    A[Task] --> B{Path known<br/>in advance?}
    B -- yes --> C{Independent<br/>subtasks?}
    C -- yes --> D[Parallel / DAG workflow]
    C -- no --> E[Sequential pipeline]
    B -- "only the category is unknown" --> F[Router → specialist branch]
    B -- "no: depends on results" --> G{Multiple domains /<br/>large toolset?}
    G -- no --> H[Single agent loop<br/>ReAct / tool-calling]
    G -- yes --> I[Multi-agent: supervisor or swarm<br/>Lesson 4]
```

## Implementation walkthrough

A fan-out/fan-in step with per-branch timeouts and tolerant merging:

```python
import asyncio

async def fan_out(query: str, branches: dict, timeout_s: float = 8.0) -> dict[str, str]:
    async def run(name, fn):
        try:
            return name, await asyncio.wait_for(fn(query), timeout_s)
        except Exception as e:                       # includes asyncio.TimeoutError
            return name, f"ERROR: {type(e).__name__}"
    results = await asyncio.gather(*(run(n, f) for n, f in branches.items()))
    return dict(results)                              # fan-in: keep every branch, label errors
```

A router with structured output and a confidence fallback:

```python
ROUTE_SCHEMA = {"type": "object", "properties": {
    "branch": {"type": "string", "enum": ["billing", "tech", "shipping", "unsure"]},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1}},
    "required": ["branch", "confidence"]}

def route(llm, request):
    r = llm.chat([{"role": "system", "content": ROUTER_PROMPT}, {"role": "user", "content": request}],
                 extra_body={"nvext": {"guided_json": ROUTE_SCHEMA}})   # constrained decoding on NIM
    out = json.loads(r.content)
    return out["branch"] if out["confidence"] >= 0.7 and out["branch"] != "unsure" else "generalist"
```

## NVIDIA implementation

NeMo Agent Toolkit ships all three control-flow primitives as configurable types, each usable as the top-level `workflow` or as a named function that other components can call.

**Router agent**: `_type: router_agent` with `branches: [...]` and `llm_name`. Documented options include `max_router_retries` (default 3; retries when the LLM fails to choose a valid branch), `system_prompt`/`user_prompt` overrides, and logging of routing decisions (the config field in the toolkit source is the common agent `verbose` flag; the docs page lists it as `detailed_logs`). The docs describe it as a *single-pass* graph with a routing phase and an execution phase. The documented limitations are: it selects only **one branch** per request, branches cannot communicate within a request, and accuracy depends on branch descriptions.

**Sequential executor**: `_type: sequential_executor` with `tool_list: [...]`. Each function's output becomes the next function's input. Other options:
- `raise_type_incompatibility` (default false) makes the pre-run type-compatibility check between adjacent steps fatal instead of a warning.
- `return_error_on_exception` (default false) exits early with an error message instead of raising.
- `tool_execution_config` sets per-tool options such as `use_streaming`.

A tool can raise `SequentialExecutorExit` to end the chain intentionally.

**Parallel executor**: `_type: parallel_executor` with `tool_list: [...]`. It fans out a shared input to every tool concurrently, then fans in by appending each branch's output as a labelled text block. With `return_error_on_exception: true`, a failed branch becomes an `ERROR:` block instead of failing the whole step.

They compose. The NAT docs show a parallel executor feeding a synthesis step inside a sequential executor, and the repository's hybrid control-flow example nests routers and sequential executors:

```yaml
functions:
  topic_agent:   {_type: chat_completion, llm_name: nim_llm}
  urgency_agent: {_type: chat_completion, llm_name: nim_llm}
  risk_agent:    {_type: chat_completion, llm_name: nim_llm}
  parallel_analysis:
    _type: parallel_executor
    tool_list: [topic_agent, urgency_agent, risk_agent]
    return_error_on_exception: true
  final_synthesis_agent: {_type: chat_completion, llm_name: nim_llm}
  triage_pipeline:
    _type: sequential_executor
    tool_list: [parallel_analysis, final_synthesis_agent]
    description: "Analyse a ticket in parallel, then synthesise"

workflow:
  _type: router_agent
  branches: [triage_pipeline, general_advisor]   # general_advisor: another configured function
  llm_name: nim_llm
```

At the model layer, routing between model sizes (for example, a small Nemotron model for classification and a larger one for synthesis) is just different `llms:` entries pointing at different NIM endpoints. The NAT profiler (D3.7) shows per-step latency and token usage, so you can confirm that the parallel stage actually shortened the critical path.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Single generalist agent | Few tools (roughly a handful), one domain, low volume | Many overlapping tools, multi-team ownership | Large prompts (all schemas every call) |
| Router → specialists | Distinct intents, one per request; per-branch prompts/models/guardrails | Requests routinely need several specialists | 1 cheap classification + 1 branch |
| Sequential pipeline | Fixed ordered stages; each needs the prior output | Stages are independent (wasted latency) | Sum of stages; very predictable |
| Parallel fan-out/fan-in | Independent analyses of the same input; latency SLO | Branches depend on each other; strict token budget (cost = sum) | ≈ slowest branch + merge |
| DAG workflow | Mixed dependencies; reproducibility/compliance | The path depends on intermediate results in unforeseeable ways | Critical path |
| Autonomous agent loop | Open-ended tasks, unknown path | SLA-bound, auditable, repeatable processes | Variable; needs guards |

## Exam distinctions

- **"Parallel execution reduces token cost."** It reduces wall-clock latency. Tokens (and GPU work) are the sum over branches, and a merge step adds more.
- **"A router can handle a multi-intent request."** A single-pass router selects one branch, and NAT's `router_agent` documents this limitation explicitly. Use a supervisor, fan-out or intent splitting.
- **"More autonomy = better agent."** For a repeatable process with a known path, a deterministic workflow is cheaper, faster, testable and auditable. Autonomy is a cost you pay only when the path is unknown.
- **Putting everything in one generalist agent with dozens of tools.** Tool-selection accuracy and prompt size both suffer. Route to specialists or filter the tools per request.
- **Parallelising dependent steps.** If B needs A's output, running them concurrently either fails or forces B to guess. Dependencies define the waves.
- **No fallback on the router.** Low-confidence or out-of-scope requests should go to a generalist, a clarifying question (D10.7) or a human, not to the nearest-looking specialist.
- **Fan-in that waits forever.** Without per-branch timeouts and a partial-failure policy, one slow tool sets the latency of the whole step.

## Technical self-assessment

1. A support bot answers "Where's my order?", "Reset my password" and "Explain this charge". 95% of requests carry exactly one intent, and each intent needs a different tool set. Generalist agent, router, or supervisor?
<details><summary>Answer</summary>A router in front of three specialists. Each request needs one branch; the router keeps tool sets small, allows per-intent prompts and models, and costs one cheap classification. Add a low-confidence fallback for the rest. A supervisor would add an LLM hop per delegation that you rarely need.</details>

2. Three independent 2-second LLM analyses of a document are followed by a 1-second synthesis. What is the latency sequentially, and what is it with a parallel executor? Does the cost change?
<details><summary>Answer</summary>Sequential takes about 7 s; fanned out it takes about 2 + 1 = 3 s. The token cost is essentially unchanged (the same four calls), because parallelism buys latency, not tokens.</details>

3. In NAT, how would you make a sequential pipeline stop cleanly when an early validation step decides the input needs no further processing?
<details><summary>Answer</summary>Have that tool raise `SequentialExecutorExit`. The sequential executor then ends the chain early and returns the custom message as the workflow output. That is intentional termination. `return_error_on_exception: true` is for unexpected tool failures, returning an error message instead of raising.</details>

## Applied exam analysis

**Existing course bank Q23 · D1.4.** A Toolkit workflow has named functions `classify`, `retrieve`, and `answer`. Each output is the next function's input, and all three must run in that order. An engineer proposes a NIM-backed `router_agent` to decide the next step on every request. Which implementation avoids an unnecessary model decision?

- **A.** A `parallel_executor` with all three functions in one `tool_list`
- **B.** A `sequential_executor` with those functions in `tool_list` order
- **C.** A router with one branch per function and no explicit chain
- **D.** A ReAct agent allowed to choose any of the three functions repeatedly

**Answer: B.** Toolkit's sequential executor passes each result to the next function without an LLM choosing the path. A router selects branches; the parallel executor fans out shared input. Match the execution contract, not just the list of available components.

NVIDIA implementation reference: [Toolkit agents and control flow](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** The downstream functions depend on earlier results; shared-input fan-out violates the contract.
- **C:** Selecting a branch does not execute the entire required sequence.
- **D:** Adaptive choice adds uncertainty and inference overhead to a fixed sequence.

## References

- NeMo Agent Toolkit, Router agent (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/router-agent/router-agent.md
- NeMo Agent Toolkit, Sequential executor (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/sequential-executor/sequential-executor.md
- NeMo Agent Toolkit, Parallel executor (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/parallel-executor/parallel-executor.md
- NeMo Agent Toolkit, hybrid control-flow example: https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/examples/control_flow/hybrid_control_flow
- NeMo Agent Toolkit documentation home: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- Anthropic, *Building effective agents* (workflows vs agents; routing; parallelization): https://www.anthropic.com/engineering/building-effective-agents
- Kim et al., *An LLM Compiler for Parallel Function Calling* (2023): https://arxiv.org/abs/2312.04511
- LangGraph Graph API (`Send`, conditional edges): https://docs.langchain.com/oss/python/langgraph/graph-api
