---
id: D05-L02
title: "Task Decomposition, Replanning, Uncertainty and DAG Planning"
subtopics: [D5.4, D5.11, D5.12]
minutes: 40
---
# Task Decomposition, Replanning, Uncertainty and DAG Planning

> After this lesson you can choose a decomposition style for a task, name the events that should trigger a replan, decide when an agent should ask instead of act, and design an LLMCompiler-style DAG plan that runs independent tool calls in parallel.

## Scope and prerequisites

**Prerequisites:** Reasoning strategies and dependency graphs. Preparatory readings: [D05-L01 · Reasoning Strategies, Self-Consistency and Test-Time Compute](01-reasoning-strategies-test-time-compute.md); [D01-L03 · Routing, Workflows and Parallel Execution](../../D01-agent-architecture/lessons/03-routing-and-workflow-topologies.md).

**Official study-guide objective references:** 5.2, 5.3. **Local course tags:** D5.4, D5.11, D5.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Task decomposition
2. Replanning triggers
3. Planning under uncertainty: ask, clarify or act
4. LLMCompiler and DAG planning

## Problem and design context

Planning is where agents either save money or burn it. A ReAct agent that fetches three independent quotes one at a time pays three sequential LLM round-trips; a planner that sees the independence runs them together. A plan that is never revisited breaks the moment a tool returns something unexpected; a plan that is revisited after *every* step is ReAct with extra overhead. And an agent that confidently acts on an ambiguous request ("cancel my order", when there are two orders) creates an incident that no amount of reasoning afterwards can undo. D1 covered the *architectures* (ReAct, Plan-and-Execute, ReWOO). This lesson is about the *cognitive decisions* inside them: how to break a goal down, when to change the plan, when to stop and ask, and how to exploit parallelism.

## Task decomposition

Decomposition turns a goal into sub-goals small enough for a single tool call or a single reliable LLM step. Styles you should recognise:

* **Upfront, flat decomposition** (Plan-and-Solve, ReWOO planner): one LLM call lists all steps. Cheap and auditable; brittle when later steps depend on facts not known yet.
* **Least-to-most / sequential decomposition**: solve the easiest sub-question first and feed its answer into the next. Good when sub-problems build on each other.
* **As-needed (recursive) decomposition** (ADaPT-style): try the task directly; only decompose a sub-task if the executor fails on it. Spends planning effort only where it is needed.
* **Hierarchical Task Network (HTN) planning**: a classical-AI formalism. *Compound tasks* are decomposed by *methods* into ordered sub-tasks until only *primitive tasks* (directly executable operators, with preconditions and effects) remain. Several methods may exist for one compound task; the planner picks one whose preconditions hold, and backtracks to another if it fails.

HTN is useful as a mental model for LLM agents even if you never run a classical planner: treat the LLM as a *method selector and decomposer*, and treat tools as primitive operators with explicit **preconditions** (what must be true to call it) and **effects** (what it changes). Once preconditions are explicit, replanning triggers become checkable instead of vibes.

```text
                 book_trip(user, dates)                 <- compound task
          method A: "flight+hotel"     method B: "train+hotel"  (chosen if no airport)
          /            |          \
  search_flights   search_hotels   ask_budget?          <- compound / primitive
        |               |
  book_flight(pre: fare held)   book_hotel(pre: room available)   <- primitive operators
```

A good decomposition has sub-tasks that are **independently verifiable** (you can tell whether each succeeded), have **clear inputs/outputs** (so dependencies are explicit), and are at the **right granularity** (one tool call or one focused LLM call, not "do the research").

## Replanning triggers

Replanning is costly (an extra planner call, possibly discarding work), so trigger it on events, not by default. Typical triggers:

| Trigger | Example | Typical response |
|---|---|---|
| Tool error that retries cannot fix | 404 on an ID, permission denied | Replan around it (alternate tool/method) or escalate |
| Precondition violated | Plan assumed stock available; inventory says 0 | Replan remaining steps |
| Observation contradicts plan assumptions | Search shows the company was acquired | Replan from that point |
| Output fails validation | Schema check fails; answer does not cite a source | Retry step, then replan |
| New information from the user | "Actually make it Tuesday" | Replan, keep still-valid completed steps |
| Budget / deadline pressure | Steps or tokens past 80% of budget | Replan to a cheaper path or return partial result |
| Plan exhausted but goal unmet | All steps done, joiner says answer incomplete | Replan with what was learned |

Distinguish **retry** (same step, transient error: timeout, 429, 503, with backoff) from **replan** (the plan itself is wrong). Retrying a 404 five times is not resilience. Also bound replanning: a `max_replans` limit prevents plan-fail-replan loops, and each replan should carry the failure observation so the planner does not reproduce the same plan.

Keep completed, still-valid results when replanning. Rerunning a successful payment step because step 4 failed is both wasteful and dangerous; this is why side-effecting steps need idempotency keys (D2.4).

## Planning under uncertainty: ask, clarify or act

Every request carries some ambiguity. The agent's options are: act on the most likely interpretation, act and state the assumption, ask a clarifying question, or escalate to a human. Decide with three factors:

1. **Confidence** in the interpretation or plan. Signals: self-consistency agreement ratio, the planner's structured `confidence` field (weak on its own; LLM self-reported confidence is poorly calibrated), retrieval scores, number of candidate entities matched ("two open orders match").
2. **Cost of being wrong**: reversibility and blast radius. Reading a file is reversible; wiring money or deleting a record is not.
3. **Cost of asking**: user friction and latency. Asking about something the agent could look up itself is a bad question.

A practical policy is a **risk-tiered threshold**: act when confidence ≥ τ_act; ask when below it; and make τ_act higher for irreversible actions. Better still, **resolve uncertainty with information-gathering actions first** (read-only lookups are cheap and safe), and ask only about what tools cannot tell you (preferences, intent, authorisation).

```text
 ambiguity detected
        |
  can a read-only tool resolve it? --yes--> look it up, re-evaluate
        | no
  confidence >= threshold(action risk)? --yes--> act (state the assumption if moderate)
        | no
  ask one targeted clarifying question (options, not open-ended)
```

Good clarifying questions are specific and offer choices ("Order #1182 (shoes) or #1190 (jacket)?") rather than "Can you clarify?". D10.7 covers the UX side; the exam's D5 angle is *when* the agent should decide to ask.

## LLMCompiler and DAG planning

ReAct is inherently sequential: think, call one tool, observe, think again. LLMCompiler (Kim et al., 2023) borrows from compilers: plan once, express the plan as a **directed acyclic graph (DAG)** of tasks with explicit data dependencies, and execute independent tasks **in parallel**.

Components (the paper names three: planner, task fetching unit and executor; the joiner that decides between answering and replanning comes with its dynamic-replanning extension and reference implementation):

* **Planner**: an LLM emits a list of tasks, each with a tool, arguments, and references to earlier task outputs (`$1`, `$2`). Dependencies are implied by the references. The planner can stream tasks so execution starts before the whole plan is written.
* **Task Fetching Unit**: dispatches a task as soon as all its dependencies are resolved, substituting placeholders with actual outputs.
* **Executor**: runs dispatched tasks concurrently (the tools themselves do the work; no LLM call per task).
* **Joiner**: an LLM looks at results and either produces the final answer or triggers a **replan**, passing the results so far.

```mermaid
flowchart LR
    P[Planner LLM] -->|DAG| F[Task fetching unit]
    F --> T1["$1 search('NVDA revenue')"]
    F --> T2["$2 search('AMD revenue')"]
    T1 --> T3["$3 calc('$1 / $2')"]
    T2 --> T3
    T3 --> J[Joiner LLM]
    J -->|answer| U[User]
    J -->|replan + results| P
```

Wall-clock latency is determined by the **critical path** (longest dependency chain), not the number of tasks. Four tasks in two waves take about two tool latencies instead of four. LLM calls also drop: one planner call and one joiner call instead of one reasoning call per tool.

Compare with neighbours:

* **ReWOO**: also plans upfront with placeholders (`#E1`) and avoids observation-conditioned reasoning between steps, but the classic formulation executes steps sequentially and has no joiner-driven replanning.
* **Parallel function calling** (D2.3): the model emits several tool calls in *one turn*. That parallelises one level; it cannot express "$3 depends on $1 and $2" within the same turn.
* **Static DAG workflows** (D1.7): the graph is written by a developer. LLMCompiler's graph is written per query by the planner.

DAG validity matters: references must point to earlier tasks, no cycles, tools must exist, and argument types must match. Validate the plan before executing anything; a plan that references `$7` in a five-task list is a hallucination, and the fix is to replan, not to execute partially.

## Implementation walkthrough

A planner prompt that makes dependencies explicit, and a validator:

```python
PLANNER_SYSTEM = """Decompose the question into tool calls.
Return JSON: {"confidence": 0-1, "clarify": null | "<question>",
              "tasks": [{"id": 1, "tool": "<name>", "args": {...}, "deps": [<ids>]}]}
Refer to an earlier result as "$<id>" inside args. Tasks with no shared deps run in parallel.
If the request is ambiguous and a lookup cannot resolve it, set "clarify"."""

def validate(tasks, tools):
    ids = {t["id"] for t in tasks}
    for t in tasks:
        if t["tool"] not in tools:
            raise PlanError(f"unknown tool {t['tool']}")
        refs = set(t["deps"]) | set(find_placeholders(t["args"]))
        if not refs <= ids or t["id"] in refs:
            raise PlanError(f"task {t['id']} has bad deps {refs}")
    topological_waves(tasks)          # raises on a cycle
```

Wave scheduling (Kahn's algorithm) and concurrent dispatch:

```python
import asyncio

async def run_dag(tasks, tools):
    done: dict[int, object] = {}
    pending = {t["id"]: t for t in tasks}
    while pending:
        ready = [t for t in pending.values() if set(t["deps"]) <= done.keys()]
        if not ready:
            raise PlanError("cycle or unsatisfiable dependency")
        results = await asyncio.gather(
            *(tools[t["tool"]](**substitute(t["args"], done)) for t in ready),
            return_exceptions=True)
        for t, r in zip(ready, results):
            if isinstance(r, Exception):
                return done, (t, r)       # hand the failure to the joiner -> replan
            done[t["id"]] = r
            del pending[t["id"]]
    return done, None
```

A true LLMCompiler dispatches each task the moment its own deps are satisfied (not in lock-step waves); waves are a simpler approximation with the same critical-path behaviour on most plans. Lab 3 implements this planner/executor/joiner loop with replanning and a clarify gate.

## NVIDIA implementation

NeMo Agent Toolkit (NAT) does not ship an agent named "LLMCompiler", but it provides the building blocks and neighbouring patterns:

* **`_type: rewoo_agent`**: planner/executor/solver with evidence placeholders (`#E1`) in a JSON plan. Options include `planner_prompt`, `solver_prompt`, `additional_planner_instructions`, `tool_call_max_retries` and `raise_tool_call_error` (whether a failed tool raises immediately or its error is passed on as the tool response).
* **`_type: react_agent`**: observation-conditioned loop with guard options such as `max_tool_calls` (default 15), `tool_call_max_retries`, and `pass_tool_call_errors_to_agent`, which lets the agent see a tool error and adapt its next step (its implicit "replan").
* **`_type: reasoning_agent`**: a reasoning LLM writes a plan up front and hands it to the wrapped agent. The docs point out it does not revisit the plan during execution.
* **`_type: parallel_executor`**: fans the *same input* out to a `tool_list` concurrently and appends each branch's output (`return_error_on_exception` controls whether a branch failure raises or becomes an `ERROR:` block). It is fan-out/fan-in, not a dependency-aware DAG; combine it with **`_type: sequential_executor`** to build static wave-shaped pipelines (parallel analysis → synthesis).
* **Test-time compute for plans**: `plan_select_execute_function` generates several candidate plans (search strategies such as `single_shot_multi_plan`), optionally refines (`iterative_plan_refinement`) and scores them (`llm_based_plan_scoring`), selects one, and passes it to the executing agent. `ttc_tool_orchestration` accepts a list of tool invocations and executes them concurrently.
* For custom DAG planners, NAT's framework integrations let you bring a LangGraph graph (LLMCompiler has been integrated into LangGraph and LlamaIndex) and still use NAT's profiler to see the critical path and per-tool latency.

For uncertainty, Nemotron reasoning models are a natural fit for the planner step (thinking on), with the executor steps on a fast model; the agreement ratio from sampling several plans is a practical confidence signal for the ask-vs-act gate.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| ReAct (plan implicitly each step) | Next step depends on each observation; exploratory tasks | Many independent lookups; strict latency | 1 LLM call per step; sequential |
| Upfront plan (Plan-and-Execute / ReWOO) | Steps predictable; want auditability, fewer LLM calls | Environment surprises are common | ~2 LLM calls + tools; sequential tools |
| LLMCompiler DAG | Several independent tool calls with some joins | Strict chain of dependent steps (no parallelism to win) | ~2 LLM calls + critical-path tool time |
| HTN-style hierarchical methods | Known task families with reusable methods and preconditions | One-off open-ended tasks | Upfront modelling effort; cheap at runtime |
| As-needed decomposition | Executor usually succeeds directly | Every task is known to be complex | Extra calls only on failure |
| Replan on event | Tool failure, violated precondition, new user info | Transient errors (retry instead) | Extra planner call per trigger; cap with max_replans |
| Ask a clarifying question | Low confidence AND high cost of error AND tools cannot resolve | Info is available via a read-only lookup | One user round-trip |

## Exam distinctions

* **"LLMCompiler reduces tool calls."** It reduces *LLM* calls and *wall-clock* (by parallelising); the number of tool calls is about the same.
* **"Parallel function calling = LLMCompiler."** Parallel calls in one turn cannot express dependencies between those calls; a DAG can.
* **"Replan after every step for robustness."** That is ReAct with extra overhead. Replan on triggers; retry transient failures.
* **"Replanning means starting over."** Keep valid completed results, especially side-effecting ones; pass failures to the planner so it does not repeat the same plan.
* **"Ask whenever confidence is below 1."** Ask only when uncertainty is material (irreversible or costly action) and cannot be resolved by a cheap read-only lookup.
* **"Self-reported confidence from the LLM is calibrated."** Treat it as a weak signal; prefer agreement across samples, retrieval evidence, and entity-match counts.
* **"A DAG with a missing reference can run the valid part."** Validate the entire plan first (unknown tools, bad references, cycles) and replan if invalid.
* **"NAT `parallel_executor` is a DAG planner."** It fans one input out to a fixed tool list; dependencies between branches are not modelled.

## Technical self-assessment

1. A plan has tasks: 1 search(A), 2 search(B), 3 search(C), 4 compare($1,$2), 5 summarise($3,$4). Each tool takes 1 s. What is the minimum wall-clock with a DAG executor, versus sequential?
<details><summary>Answer</summary>
Waves: {1,2,3} → {4} → {5} = about 3 s (critical path 1→4→5). Sequential = 5 s. Tool-call count is 5 either way.
</details>

2. A refund agent's step "issue_refund" returns HTTP 409 "refund already exists". Retry, replan, or ask?
<details><summary>Answer</summary>
Not retry (non-transient). The observation contradicts the plan's assumption (no refund yet), so replan: look up the existing refund (read-only) and report it; there is no need to ask the user if the lookup resolves the situation. Re-issuing would risk a double refund.
</details>

3. "Delete the staging bucket" arrives; two buckets match `staging-*`. The planner reports confidence 0.8. What should happen?
<details><summary>Answer</summary>
Ask a targeted clarifying question listing both buckets (and require confirmation). Deletion is irreversible, so the action threshold is high, and the ambiguity (two matches) cannot be resolved by a lookup, only by the user's intent. The 0.8 self-reported confidence is irrelevant given two matching entities.
</details>

## Applied exam analysis

**Existing course bank Q30 · D5.4.** A reporting agent's planner decomposes "produce the weekly sales report" into 45 steps, such as "decide the column order", "write the heading" and "choose a date format", each run as a separate LLM call. The report takes 3 minutes, and small errors in early steps propagate into later ones. Which decomposition change helps MOST?

- **A.** Replan after each of the 45 steps, so that an error made in an early step can be detected and corrected by the later steps of the plan
- **B.** Increase the number of steps so each one is simpler and less error-prone
- **C.** Decompose only to subtasks that map to a tool call or a checkable output, merge the formatting steps, and cap the plan length
- **D.** Run the 45 steps in parallel to cut latency

**Answer: C.** Over-decomposition turns cheap in-context work into many sequential LLM calls, and every call adds latency and another chance for error. The right grain is a subtask with a clear tool action or verifiable result; trivially sequential text work belongs in one generation.

- **A:** Replanning 45 times adds even more calls and latency.
- **B:** More steps worsen both latency and error compounding.
- **D:** The steps depend on each other (headings, order, formats), so they cannot safely run in parallel.

## References

* Kim et al., *An LLM Compiler for Parallel Function Calling* (LLMCompiler) — https://arxiv.org/abs/2312.04511
* Xu et al., *ReWOO: Decoupling Reasoning from Observations* — https://arxiv.org/abs/2305.18323
* Wang et al., *Plan-and-Solve Prompting* — https://arxiv.org/abs/2305.04091
* Zhou et al., *Least-to-Most Prompting* — https://arxiv.org/abs/2205.10625
* *ADaPT: As-Needed Decomposition and Planning with Language Models* — https://arxiv.org/abs/2311.05772
* Erol, Hendler, Nau, *HTN Planning: Complexity and Expressivity* (AAAI 1994) — https://cdn.aaai.org/AAAI/1994/AAAI94-173.pdf
* LLMCompiler reference implementation — https://github.com/SqueezeAILab/LLMCompiler
* NeMo Agent Toolkit, ReWOO Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/rewoo-agent/rewoo-agent.html
* NeMo Agent Toolkit, Parallel Executor — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/parallel-executor/parallel-executor.html
* NeMo Agent Toolkit, Test Time Compute — https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/test-time-compute.html
