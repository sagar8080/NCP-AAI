---
id: D05-LAB03
title: "LLMCompiler-style DAG planner with replanning and an ask-vs-act gate"
subtopics: [D5.4, D5.11, D5.12]
minutes: 60
live: optional
---
# Lab 3 · LLMCompiler-style DAG planner with replanning and an ask-vs-act gate

## Goal
Build the planner → task-fetching → parallel executor → joiner loop from LLMCompiler. The planner LLM emits a JSON task list whose `$n` placeholders define a dependency DAG. You validate the whole plan, run each wave of independent tasks concurrently, reuse completed results when replanning after a failure (or when the joiner asks for more), bound the number of replans, and ask a clarifying question when the planner is not confident enough to act.

## Exam mapping
* Why DAG planning cuts wall-clock time (critical path) and LLM calls, but not tool calls (D5.12).
* Replanning triggers: tool failure, invalid plan, joiner says the goal is unmet. Bounded by `max_replans`; completed work is never redone (D5.4).
* Ask vs act: a confidence threshold and an explicit `clarify` field checked *before* any side effect (D5.11).
* Plan validation (unknown tools, dangling references, cycles) as a guard against hallucinated plans (D5.4, D5.12).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `parse_plan`**: extract the JSON object from the planner reply; derive `deps` from explicit deps plus every `$n` placeholder.
2. **TODO 2 `topological_waves`**: Kahn's algorithm grouped into waves; raise `PlanError` on a cycle.
3. **TODO 3 `validate_plan`**: reject duplicate ids, unknown tools, self or dangling references and cycles, before anything runs.
4. **TODO 4 `substitute`**: replace `$n` with results (bare reference keeps the raw value; embedded ones become strings).
5. **TODO 5 `DAGExecutor.run`**: run each wave in a thread pool, skip tasks already completed, stop at the first failed wave and report it.
6. **TODO 6 `LLMCompilerAgent.run`**: plan → ask-vs-act gate → validate → execute → join, with replanning on failure/invalid plan/joiner request, bounded by `max_replans`.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D05-cognition-planning-memory/labs/lab03_dag_planner   # your work
python -m pytest D05-cognition-planning-memory/labs/lab03_dag_planner                      # reference
cd D05-cognition-planning-memory/labs/lab03_dag_planner && python solution.py              # demo
```
In the offline demo, three 0.2 s lookups run as one wave. The FX provider fails, the planner is re-prompted with the failure, and the new plan reuses the two stock prices and swaps in `fx_backup`. Total wall-clock is about 0.4 s, where a sequential agent would take at least 1 s.

## Live mode
With `NVIDIA_API_KEY` (or a local NIM) set, `python solution.py` uses a real model as planner and joiner, while the tools stay local fakes. Observe:
* whether the model marks the two price lookups and the FX lookup as independent (`deps: []`) without being told;
* whether, after the FX failure, it reuses task ids 1 and 2 as instructed or renumbers them (renumbering is safe, it only costs repeated calls; reusing an id for a *different* call is rejected by the signature check);
* with a reasoning model as the planner (thinking on) and a fast model for the joiner, how planning quality and latency change.

## Checkpoints
1. The demo plan has 4 tasks and 1 dependency level. How many LLM calls would a ReAct agent need, and how many does this agent use on the happy path?
2. Why does the executor wait for the whole wave before stopping on a failure, instead of cancelling siblings? When would you cancel instead?
3. Why is `plan.clarify` checked *before* `validate_plan` and execution? What could go wrong if it were checked after the first wave?
4. The planner reports `confidence: 0.95` but two accounts match "my account". Why is the `clarify` field a better signal than the number here?
5. What stops a planner/executor loop from running forever, and what does the user get when that limit is hit?

## Stretch goals
* Dispatch each task as soon as its own dependencies finish (true LLMCompiler task fetching), not in lock-step waves, and compare wall-clock on a skewed-latency plan.
* Separate transient errors (timeouts: retry with backoff + jitter inside `_call`) from permanent ones (replan).
* Stream the plan: start executing task 1 while the planner is still emitting later tasks.
* Mark side-effecting tools and require a human approval gate (D10.1) before their wave runs.
