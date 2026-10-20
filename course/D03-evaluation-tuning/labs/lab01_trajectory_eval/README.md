---
id: D03-LAB01
title: "Trajectory evaluation vs final-answer scoring"
subtopics: [D3.1, D3.6]
minutes: 45
live: optional
---
# Lab 1 · Trajectory evaluation vs final-answer scoring

## Goal
Build a deterministic, reference-based trajectory evaluator — final-answer exact match, tool-call precision/recall/F1 with argument checking, an order score and a redundant-step counter — and use it to show that three agents with identical final answers are not equally good.

## Exam mapping
- When final-answer accuracy is enough and when you must score the trajectory (tool choice, arguments, order, efficiency). (D3.1)
- Why "right answer, wrong path" is a latent production failure (a skipped tool means the answer was guessed; it will be wrong the day the data changes). (D3.1)
- What a golden trajectory set looks like and how its assertions become regression tests. (D3.6)
- How this relates to `nat eval`'s `trajectory` evaluator (LLM-judged, reference-free) and NeMo Evaluator's `tool_call_accuracy` (deterministic, no judge).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 — `normalize_answer` / `final_answer_match`.** Lower-case, drop punctuation (but keep `.` inside numbers and thousands separators removed), drop articles, collapse whitespace. Exact match after normalisation, GAIA-style. Note that `0.9` vs `0.90` still fails: normalisation fixes *format*, not *value*.
2. **TODO 2 — `tool_call_prf`.** Multiset matching: each gold call can be matched once, so a repeated call is a false positive. Use the given `args_match` (same tool, gold args equal after normalisation, extra optional args tolerated). Support `match_args=False` for name-only scoring.
3. **TODO 3 — `order_score`.** Longest common subsequence of tool names divided by gold length. Extra steps between gold steps do not reduce it; swapped dependent steps do.
4. **TODO 4 — `redundant_steps`.** Count calls that repeat an earlier identical `(tool, normalised args)` call — the cheapest loop detector there is.
5. **TODO 5 — `evaluate_trajectory`.** Combine into a `TrajectoryReport` with human-readable `reasons` and a `passed` verdict (thresholds are parameters: recall, precision, order, redundancy).

`run_agent` (given) is a minimal tool-calling loop that records its steps — the same idea as the `intermediate_steps` that `nat eval` writes into `workflow_output.json`.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D03-evaluation-tuning/labs/lab01_trajectory_eval   # your work
python -m pytest D03-evaluation-tuning/labs/lab01_trajectory_eval                      # reference
cd D03-evaluation-tuning/labs/lab01_trajectory_eval && PYTHONPATH=../../.. python solution.py
```
The demo prints three agents: `good` (passes), `lucky_guess` (right answer, skipped the currency tool), `loopy` (right answer, duplicate lookup).

## Live mode
Export `NVIDIA_API_KEY` (build.nvidia.com) or `NIM_BASE_URL=http://localhost:8000/v1`, then run `python solution.py`. The same loop runs against a real model with the two tool schemas and the trajectory is scored. Observe:
- whether the model calls `convert_currency` or "knows" a rate (tool description quality matters);
- whether it passes `amount` as a number or a string (the evaluator normalises, a strict API might not);
- how often the verdict changes across runs — run it 5 times; that variance is why Lab 4 exists.

## Checkpoints
1. `lucky_guess` scores 1.0 on final-answer accuracy. Write the one-sentence argument you would give a product owner for why it must still fail.
2. Why is a duplicated call a false positive rather than a second true positive? What would recall-only scoring reward?
3. Your agent legitimately has two valid orders for independent calls (`get_weather`, `get_calendar`). Which parameter would you relax, and what matching mode (strict / unordered / subset / superset) does that correspond to?
4. When would you prefer an LLM-judged, reference-free trajectory score (like `nat eval`'s `trajectory` evaluator) over this reference-based one?

## Stretch goals
- Add per-step argument F1 (partial credit for 2 of 3 correct args) and compare to exact matching.
- Add a `max_steps_ratio` efficiency metric (`len(gold) / len(pred)`), and a cost metric using `reply.usage`.
- Serialise `GOLD` as a JSON golden set with several questions and run the evaluator over the whole set, reporting per-reason counts — that table is your regression dashboard.
