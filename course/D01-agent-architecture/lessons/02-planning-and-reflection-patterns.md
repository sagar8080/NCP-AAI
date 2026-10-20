---
id: D01-L02
title: "Plan-and-Execute, ReWOO and Reflection Loops"
subtopics: [D1.2, D1.3]
minutes: 40
---
# Plan-and-Execute, ReWOO and Reflection Loops

> After this lesson you can choose between ReAct, plan-and-execute, ReWOO and a reflection/evaluator-optimizer loop from a task's observation-dependence, cost budget and availability of a quality signal.

## Scope and prerequisites

**Prerequisites:** ReAct action/observation cycle; tool-side effects. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](01-react-loop-and-tool-design.md).

**Official study-guide objective references:** 1.2, 5.3. **Local course tags:** D1.2, D1.3. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Plan-and-Execute
2. ReWOO: Reasoning WithOut Observation
3. LLMCompiler: planning as a DAG
4. Reflection, self-critique and evaluator-optimizer (D1.3)

## Problem and design context

ReAct decides one step at a time, and every step costs an LLM call over a growing context. Two families of patterns change that trade:

- **Planning-first** patterns (Plan-and-Execute, ReWOO, LLMCompiler) decide *what to do* up front. They spend fewer LLM calls and can parallelise, but they give up some or all of the ability to react to what tools return.
- **Reflection** patterns (Self-Refine, Reflexion, evaluator-optimizer) add a critique step. They spend *more* calls to raise quality, and they work only when the critique is based on a real signal.

The exam gives you a scenario and a constraint, such as "must minimise LLM calls", "tool results frequently change the next step", "a unit-test suite is available" or "strict latency SLO", and expects you to pick the pattern that constraint rules in.

## Plan-and-Execute

A **planner** LLM writes a multi-step plan. An **executor** carries out the steps one at a time; the executor is often a small ReAct agent or a tool-calling agent per step. After a step, or when a step fails, a **replanner** can revise the remaining plan using what has been learned.

- Strengths: the global structure is explicit (you can show the plan to users, D10.4); a cheaper model can run the steps; you can replan at checkpoints instead of after every token of reasoning.
- Weaknesses: if you replan after every step, it costs about as much as ReAct. Removing replanning creates a fixed-plan executor; ReWOO additionally separates the planner, a non-reasoning worker that substitutes evidence references, and the final solver.

## ReWOO: Reasoning WithOut Observation

ReWOO (Xu et al., 2023) removes observations from the reasoning loop entirely. It has three modules:

1. **Planner**: one LLM call writes every step, with **placeholders** for results it has not seen: `#E1 = Search[population of Paris]`, `#E3 = Calculator[#E1 + #E2]`.
2. **Worker**: runs the tools with no LLM involved, substituting evidence into later inputs.
3. **Solver**: one LLM call reads the plan and all the evidence and writes the answer.

```mermaid
flowchart LR
    Q[Task] --> P[Planner LLM<br/>1 call]
    P -->|"#E1..#En plan"| W[Worker<br/>no LLM: run tools,<br/>substitute #E refs]
    W -->|evidence| S[Solver LLM<br/>1 call]
    S --> A[Answer]
```

Its defining properties:

- **The idealized ReWOO pattern uses two planning/synthesis LLM calls**, independent of the number of tools; wrappers, retries or added recovery logic can introduce more calls. ReAct needs N+1 calls, each carrying a longer history, so ReWOO also saves tokens because tool outputs are never fed back through repeated reasoning prompts.
- **No observation-conditioned replanning.** The plan is frozen before any tool runs. If `#E1` comes back empty, wrong or surprising, the worker still runs `#E2`/`#E3` as written, and only the solver gets a chance to cope.
- **Explicit data dependencies.** `#E3` depends on `#E1` and `#E2`, so independent steps can run concurrently.

## LLMCompiler: planning as a DAG

LLMCompiler (Kim et al., 2023) takes the dependency idea further. It has three components: a **function-calling planner** that emits a task graph, a **task-fetching unit** that dispatches every task whose dependencies are satisfied, and an **executor** that runs the dispatched tasks in parallel. A final LLM step decides whether to answer or replan; common implementations such as LangGraph's call it the "joiner". Compared with ReWOO it adds parallel dispatch and an optional replan loop. The mechanics of DAG execution (fan-out/fan-in, waves) belong to D1.7 and D5.12 and are covered in Lesson 3.

```text
Plan (DAG):          Waves (topological levels):
 E1 lookup Paris      wave 0: E1, E2, E3   (run concurrently)
 E2 lookup Berlin     wave 1: E4           (waits for all three)
 E3 lookup Rome
 E4 calc(E1+E2+E3)
Latency ≈ max(E1,E2,E3) + E4   instead of   E1+E2+E3+E4
```

## Reflection, self-critique and evaluator-optimizer (D1.3)

All of these add a loop in which an output is **evaluated** and then **revised**. They differ in where the feedback comes from and what persists.

| Pattern | Feedback source | What persists | Classic use |
|---|---|---|---|
| **Self-Refine** (Madaan et al., 2023) | The same LLM critiques its own output | Nothing across tasks | Writing, code style, rewrites |
| **Evaluator-optimizer** (workflow pattern) | A *separate* evaluator: an LLM judge with a rubric, or a programmatic check | Nothing across tasks | Translation, summarisation, and any task with clear criteria |
| **Reflexion** (Shinn et al., 2023) | A task signal (tests pass/fail, environment reward, heuristics) turned into a **verbal self-reflection** | Reflections stored in **episodic memory** and fed into the next **trial** | Coding with unit tests, multi-trial decision tasks |
| **Tool-grounded critique** (e.g. CRITIC-style) | External tools verify claims (search, code execution) | Nothing | Fact-checking, math |

Reflexion's loop:

```mermaid
flowchart LR
    T[Task] --> Act[Actor: attempt<br/>trial k]
    Act --> Ev[Evaluator:<br/>tests / reward / judge]
    Ev -- pass --> Done[Return]
    Ev -- fail --> R[Self-reflection:<br/>'why it failed, what to change']
    R --> M[(Episodic memory<br/>of reflections)]
    M --> Act
```

The key idea is *verbal reinforcement*. The model's weights are not updated. Instead, lessons written in natural language are carried into the next attempt's context. That is why Reflexion also appears under memory (D5.10).

**Critique needs a real signal.** Research such as Huang et al. (2023) found that intrinsic self-correction, where the model reviews its own reasoning with no external feedback, often fails to improve reasoning accuracy and can make it worse. Reflection pays off when the evaluator has information the generator did not: a test suite, a compiler, a schema validator, retrieved evidence, a rubric-driven judge (preferably a different or stronger model), or a human.

**Termination.** Every reflection loop needs a stop condition: pass the check, reach a score threshold, hit a maximum number of iterations, or stop improving between rounds. Without one you get oscillation (fix A breaks B, fix B breaks A) and the cost grows linearly with each round.

## Implementation walkthrough

ReWOO worker with placeholder substitution and waves (the full version is Lab 2):

```python
REF = re.compile(r"#(E\d+)")

def execution_waves(steps):
    level = {}
    for s in steps:                                   # plan order; refs must point backwards
        deps = set(REF.findall(s.arg))
        if any(d not in level for d in deps):
            raise ValueError(f"{s.id}: undefined or forward reference")
        level[s.id] = 1 + max((level[d] for d in deps), default=-1)
    waves = [[] for _ in range(max(level.values()) + 1)]
    for s in steps:
        waves[level[s.id]].append(s.id)
    return waves

def run_worker(steps, tools):
    ev = {}
    for wave in execution_waves(steps):               # each wave could run concurrently
        for s in (x for x in steps if x.id in wave):
            arg = REF.sub(lambda m: ev[m.group(1)], s.arg)
            try:
                ev[s.id] = str(tools[s.tool](arg))
            except Exception as e:
                ev[s.id] = f"ERROR: {e}"              # no replanning: the solver must cope
    return ev
```

Evaluator-optimizer with a programmatic check and bounded rounds:

```python
def refine(generate, evaluate, task, max_rounds=3):
    draft, feedback = generate(task, feedback=None), None
    for _ in range(max_rounds):
        ok, feedback = evaluate(draft)                # e.g. run unit tests / JSON-schema check / judge rubric
        if ok:
            return draft
        draft = generate(task, feedback=feedback)     # revise using the critique
    return draft                                      # best effort; flag for review
```

## NVIDIA implementation

NeMo Agent Toolkit provides ReWOO directly:

```yaml
workflow:
  _type: rewoo_agent
  tool_names: [wikipedia_search, current_datetime, calculator]
  llm_name: nim_llm
  tool_call_max_retries: 3        # documented default 3
  raise_tool_call_error: true     # false: error text is passed on as the step's evidence
  # optional: planner_prompt, solver_prompt,
  #           additional_planner_instructions, additional_solver_instructions
```

The NAT docs describe three phases: planning, execution and solution. The planner outputs a **JSON array** of steps; each step has a `plan` and an `evidence` object with `placeholder` (`#E1`), `tool` and `tool_input`. The docs list the limitations as planning overhead for simple tasks, **limited adaptability** ("cannot easily adapt to unexpected tool failures or new information"), and dependence on good tool descriptions. They recommend ReWOO where the workflow is relatively stable and token efficiency matters.

Two other NAT pieces sit nearby:

- **`reasoning_agent`** wraps another agent (`augmented_fn`, e.g. a `react_agent`). A reasoning-capable LLM first writes a plan, then the wrapped agent runs with that plan as guidance. This is a plan-then-act hybrid: the downstream agent still observes tool results.
- **Test-time compute strategies** (`nat.experimental.test_time_compute`, marked experimental) are composed as Search → Editing → Scoring → Selection. Examples include an `iterative_plan_refinement` editing strategy (plan → critique → edit), LLM-judge editors and scorers, and best-of-N selectors. These are the building blocks for evaluator-optimizer and critique loops.

`nat eval` and the profiler (D3.7) measure whether an added reflection round is worth its tokens and latency.

NIM matters here for cost. Planner and solver calls can go to a larger model and per-step executors to a smaller one (model cascades, D4.8), all through OpenAI-compatible NIM endpoints. Guided decoding (`nvext.guided_json`, D2.2) can force the planner to emit a valid plan schema, which removes the most common ReWOO failure: an unparseable plan.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| ReAct | Next step depends on what the last tool returned; exploratory tasks | Steps are known up front; tight call budget | N+1 calls, quadratic tokens, sequential |
| Plan-and-Execute (with replanning) | Long tasks with a recognisable structure where replanning at checkpoints is enough | Very short tasks (planning overhead) | Plan + per-step execution + occasional replans |
| ReWOO | Stable, predictable tool chains; minimise LLM calls/tokens; parallelisable lookups | Branching on tool results; unreliable tools | **2 LLM calls** + tools; parallel waves possible |
| LLMCompiler / DAG planner | Many independent tool calls; latency-sensitive | Heavy inter-step dependencies | Planner + parallel tools + joiner |
| Self-Refine | Stylistic quality, no external check available | Correctness-critical reasoning with no external signal | +2 calls per round |
| Evaluator-optimizer | Clear criteria; a judge or checker exists | No agreed rubric; latency-critical path | +1–2 calls per round, bounded |
| Reflexion | Repeated trials with a pass/fail signal (tests, env reward) | One-shot interactions; no evaluator | Multiple full trials + memory |

## Exam distinctions

- **"ReWOO adapts its plan when a tool fails."** It does not. The plan is fixed before execution, and only the solver sees failures. If failures must change the path, use ReAct, or plan-and-execute with a replanner.
- **"Plan-first always means fewer tokens."** It does only when the plan holds. A plan-and-execute agent that replans after every step can cost more than ReAct. ReWOO's savings come precisely from *not* feeding observations back into repeated reasoning.
- **"ReWOO is parallel."** ReWOO makes parallelism *possible* through explicit placeholders. LLMCompiler makes it the core mechanism, with a task-fetching unit and parallel dispatch. Don't confuse fewer LLM calls (ReWOO) with concurrent tool execution (DAG executor).
- **"Self-reflection always improves answers."** Without an external signal (tests, tools, retrieved evidence, a separate judge), intrinsic self-correction often fails to help reasoning and can change right answers to wrong ones.
- **"Reflexion fine-tunes the model on its mistakes."** It stores *verbal* reflections in episodic memory for the next trial. No weights change.
- **Unbounded refine loops.** Every evaluator-optimizer loop needs a maximum number of rounds and a stop-if-not-improving rule. Otherwise it oscillates and cost grows linearly with each round.
- **Using the same model and prompt as generator and judge**, then trusting the score. Self-preference bias (D3.2) inflates it. Use a different model, a rubric, or a programmatic check.

## Technical self-assessment

1. A data-enrichment agent calls the same 5 APIs for every record, with inputs derived from the record and from earlier API outputs. The LLM budget is the main constraint. Which pattern fits, and what do you give up?
<details><summary>Answer</summary>ReWOO (or a fixed DAG/sequential workflow if the plan is literally the same every time). It needs 2 LLM calls per record instead of 6, and independent calls can run in parallel waves. You give up observation-conditioned replanning: if an API returns something unexpected, the plan will not change. Only the solver can compensate.</details>

2. A coding agent has access to a unit-test suite. Which reflection pattern makes the most of that, and why does the test suite matter?
<details><summary>Answer</summary>Reflexion or an evaluator-optimizer loop with the test runner as the evaluator. Failing tests give an external, objective signal. The agent writes a reflection on why the code failed and retries with that reflection in context, bounded by a maximum number of trials. Without the tests, self-critique alone would be much less reliable.</details>

3. In NAT, what is the difference between `rewoo_agent` and `reasoning_agent` wrapping a `react_agent`?
<details><summary>Answer</summary>`rewoo_agent` plans every tool call with placeholders, runs them without further LLM reasoning, then solves: no observation-conditioned replanning. `reasoning_agent` has a reasoning LLM write a plan, then hands it to the wrapped `react_agent` as guidance. The ReAct agent still reasons over each tool observation, so it can deviate from the plan.</details>

## Applied exam analysis

**Existing course bank Q22 · D1.2.** A cloud-infrastructure agent executes change runbooks (resize a database, rotate keys, update DNS). Change-management policy requires a human to approve the complete list of intended actions before any of them runs, and reviewers complain that approving one action at a time gives them no picture of the overall change. The steps for a given change are predictable. Which design BEST fits?

- **A.** Plan-and-execute: generate the full step list first, get it approved, execute it, and halt for re-approval if a step must change
- **B.** ReAct with a human approval prompt attached to each individual tool call at the moment the agent decides to make it
- **C.** A Reflexion loop in which the compliance reviewer acts as the evaluator and critiques each completed change afterward
- **D.** A router that sends change requests to a dedicated compliance branch that executes them with elevated permissions

**Answer: A.** Planning up front produces an explicit, reviewable artefact — the whole plan — which can be approved as a unit before any side effect. Because steps are predictable, a fixed plan is realistic; a deviation triggers a fresh approval instead of silent adaptation.

- **B:** This is exactly the per-action approval reviewers reject; ReAct cannot show the full plan in advance because it decides step by step.
- **C:** Critiquing after execution does not satisfy "approve before anything runs".
- **D:** Routing and elevated permissions do nothing to produce a pre-approved action list.

## References

- Xu et al., *ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models* (2023): https://arxiv.org/abs/2305.18323
- Wang et al., *Plan-and-Solve Prompting* (2023): https://arxiv.org/abs/2305.04091
- Kim et al., *An LLM Compiler for Parallel Function Calling* (2023): https://arxiv.org/abs/2312.04511
- Shinn et al., *Reflexion: Language Agents with Verbal Reinforcement Learning* (2023): https://arxiv.org/abs/2303.11366
- Madaan et al., *Self-Refine: Iterative Refinement with Self-Feedback* (2023): https://arxiv.org/abs/2303.17651
- Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet* (2023): https://arxiv.org/abs/2310.01798
- NeMo Agent Toolkit, ReWOO agent (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/rewoo-agent/rewoo-agent.md
- NeMo Agent Toolkit, Reasoning agent (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/agents/reasoning-agent/reasoning-agent.md
- NeMo Agent Toolkit, Test Time Compute (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/test-time-compute.md
- Anthropic, *Building effective agents* (evaluator-optimizer workflow): https://www.anthropic.com/engineering/building-effective-agents
