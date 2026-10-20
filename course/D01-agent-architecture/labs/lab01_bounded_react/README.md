---
id: D01-LAB01
title: "Build a bounded ReAct loop"
subtopics: [D1.1, D1.10, D2.10]
minutes: 45
live: optional
---
# Lab 1 · Build a bounded ReAct loop

## Goal
Implement a native-tool-calling ReAct loop (Thought → Action → Observation → …) that cannot run away: it stops on a final answer, on a step cap, on a token budget, or when the model repeats the same action. Tool failures become observations the model can react to instead of crashing the run.

## Exam mapping
- **D1.1**: why ReAct loops fail (repetition, runaway cost) and which guard stops which failure. `max_steps` does not catch a model that burns 50k tokens in three steps, and a token budget does not catch a cheap infinite loop. You need both, plus repetition detection.
- **D1.10**: what the model sees when a tool fails. An error string returned as the Observation lets it recover. An exception kills the trajectory.
- **D2.10**: max-iterations and budget guards. In NeMo Agent Toolkit these are `max_tool_calls` on `react_agent` and `max_iterations` on `tool_calling_agent` (both default to 15 in current docs).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `execute_tool`**: look up the tool in the registry and call it with the model's arguments. Always return a string. An unknown tool returns `ERROR: unknown tool '<name>'. Available: …`, which gives the model the valid tool names so it can correct itself. An exception returns `ERROR: <Type>: <message>`. Dicts and lists are JSON-encoded.
2. **TODO 2 `LoopDetector.record`**: count each `(tool, canonical-JSON args)` pair and return `True` once a pair has been seen more than `max_repeat` times. Canonicalise with `sort_keys=True` so the order of the arguments does not hide a repeat.
3. **TODO 3 `run_react`**: the loop itself.
   - Check `max_steps` before every LLM call.
   - Add `usage` tokens after every call.
   - A reply without tool calls is the final answer.
   - Otherwise append the assistant message once, then one `tool` message per call, each with the matching `tool_call_id`. Record a `Step` for each call.
   - After the observations, stop with `budget` if the token total has reached `max_tokens`.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D01-agent-architecture/labs/lab01_bounded_react   # grade your work
python -m pytest D01-agent-architecture/labs/lab01_bounded_react                      # reference solution
cd D01-agent-architecture/labs/lab01_bounded_react && PYTHONPATH=../../.. python solution.py
```

## Live mode
Export `NVIDIA_API_KEY=nvapi-…` (from build.nvidia.com) or `NIM_BASE_URL=http://localhost:8000/v1` for a self-hosted NIM, then run `python solution.py`. The demo sends the same question to a real model with the `lookup` and `calculator` tools. Things to observe:
- How many steps does a real model take? Does it ever call `calculator` with something that is not arithmetic, and does it recover from the `ERROR:` observation?
- Lower `Budget(max_steps=2)` and look at the partial `steps`. This is what a user gets when the guard fires, which is why production agents need a graceful "I ran out of steps" answer.

## Checkpoints
1. Why is the step cap checked *before* the LLM call and the budget *after* the observations? Which choice charges you for one extra call?
2. A model alternates between two different searches forever (A, B, A, B, …). Which guard catches it, and after how many calls with `max_repeat=2`?
3. Why is returning an unknown-tool error better than raising an exception? When would you *want* to raise? (Hint: NeMo Agent Toolkit's `pass_tool_call_errors_to_agent` and `raise_on_parsing_failure`.)

## Stretch goals
- Add a **wall-clock timeout** per run and per tool call.
- On `max_steps`/`budget`, make one final "summarise what you found so far" call without tools so the user gets a graceful answer (reserve budget for it).
- Detect **no-progress** loops, where the observations stay identical even though the arguments differ.
- Persist `messages` after every step to a JSON file and add `resume(path)`. This is the core idea of durable execution (Lesson 5).
