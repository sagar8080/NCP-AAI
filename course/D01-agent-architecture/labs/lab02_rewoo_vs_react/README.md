---
id: D01-LAB02
title: "ReWOO planner–worker–solver vs ReAct"
subtopics: [D1.2, D1.7, D5.12]
minutes: 50
live: optional
---
# Lab 2 · ReWOO planner–worker–solver vs ReAct

## Goal
Build a ReWOO agent. It works in three parts:
- A **planner** LLM call writes every tool step up front, using `#E1`, `#E2`, … as placeholders for results it has not seen yet.
- A **worker** with no LLM runs the steps and substitutes each placeholder with the real result.
- A **solver** LLM call writes the answer from the plan and the evidence.

Group independent steps into parallel **waves**, which is the DAG/fan-out idea behind LLMCompiler. Then count LLM calls against a ReAct baseline, and see what ReWOO gives up: it cannot replan based on what a tool returned.

## Exam mapping
- **D1.2**: ReWOO makes 2 LLM calls whatever the number of tools. ReAct makes N+1, and each call carries the growing history, so ReAct also uses more tokens. The planner never sees an observation, so a failed or surprising step cannot change the plan. This is the key trade-off.
- **D1.7 / D5.12**: explicit data dependencies turn a plan into a DAG. Steps with no path between them can fan out and run concurrently, then fan in.
- NeMo Agent Toolkit ships this pattern as `_type: rewoo_agent`, with configurable `planner_prompt` and `solver_prompt`. Its planner emits a JSON array of steps with `placeholder`, `tool` and `tool_input`. This lab uses the original paper's line format because it is easier to read.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `parse_plan`**: turn planner text into `PlanStep`s with `STEP_RE`. Skip any prose around the plan. Raise `ValueError` on duplicate ids, or when nothing parses, which usually means the model answered instead of planning.
2. **TODO 2 `execution_waves`**: a step's level is 1 + the maximum level of the steps it references (`#Ek`). Bucket steps by level, keeping plan order. A reference to an id that has not been defined *earlier* raises `ValueError`. This rejects unknown ids, forward references and self-references, so every accepted plan is acyclic.
3. **TODO 3 `run_worker`**: run the plan wave by wave. Substitute each `#Ek` with its evidence, log `(tool, resolved_arg)`, and call the tool. An unknown tool or an exception is stored as evidence (`ERROR: …`) and execution continues.
4. **TODO 4 `rewoo`**: planner call → parse → waves → worker → solver call. Exactly **two** LLM calls.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D01-agent-architecture/labs/lab02_rewoo_vs_react
python -m pytest D01-agent-architecture/labs/lab02_rewoo_vs_react
cd D01-agent-architecture/labs/lab02_rewoo_vs_react && PYTHONPATH=../../.. python solution.py
```
The demo prints the waves (`[['E1','E2','E3'], ['E4']]`) and the call counts: ReWOO 2, ReAct 5.

## Live mode
With `NVIDIA_API_KEY` or a local `NIM_BASE_URL` set, `python solution.py` sends the planner and solver prompts to a real model. Things to observe:
- Does the model follow the `Plan: … #En = tool[input]` format? If it does not, `parse_plan` raises. That brittleness is why production ReWOO implementations ask for JSON (NeMo Agent Toolkit's planner does) or use guided/structured decoding.
- Ask something where the first lookup returns `no result`. ReWOO carries on and the solver has to cope. A ReAct agent would try a different query.

## Checkpoints
1. With 6 tool steps, how many LLM calls does ReWOO make, and how many does ReAct make? Which one re-sends the whole history on every call?
2. A task is "look up the customer's plan tier, **and depending on the tier**, call either the enterprise or the self-serve API". Why is ReWOO a poor fit, and what would you use instead?
3. What is the wall-clock latency of the demo plan if each lookup takes 1 s and waves run concurrently? What is it if they run sequentially?

## Stretch goals
- Run each wave with `concurrent.futures.ThreadPoolExecutor` and measure the speed-up with `time.sleep` tools.
- Add a **replan** hook for plan-and-execute: if any evidence starts with `ERROR:`, make a second planner call with the failed steps. Count the extra calls. This is the Plan-and-Execute middle ground.
- Make the planner emit JSON and validate it with pydantic instead of the regex.
