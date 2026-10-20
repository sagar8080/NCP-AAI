---
id: D05-LAB01
title: "Self-consistency voting and Tree-of-Thoughts search"
subtopics: [D5.1, D5.2, D5.3]
minutes: 50
live: optional
---
# Lab 1 · Self-consistency voting and Tree-of-Thoughts search

## Goal
Spend test-time compute deliberately. In Part A you build self-consistency: sample several chains of thought, vote on the normalised final answer, turn the agreement ratio into a confidence signal that can trigger abstention, and stop early once the vote is decided. In Part B you build a Tree-of-Thoughts BFS for the Game of 24 (combine four numbers with + − × ÷ to make 24) and compare a **weak** evaluator with a **strong lookahead** evaluator. You will see that evaluator quality matters more than beam width.

## Exam mapping
* When self-consistency pays off (short, comparable answers) and why it needs temperature > 0 (D5.2).
* Agreement ratio as a cheap confidence signal for escalation or ask-vs-act (D5.2 → D5.11).
* Why ToT needs a useful intermediate evaluator, and how beam width trades cost for recall (D5.1).
* Test-time compute is a budget: count samples, tokens and evaluations; stop early when you can (D5.2, D5.3).
* Reasoning traces (`<think>…</think>`) are not answers and must be stripped before parsing (D5.3).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `extract_answer`**: strip `<think>` blocks, take the text after the *last* `ANSWER:` marker, and canonicalise it (`42.0`, `$42` and `42` must be one vote; labels lower-cased).
2. **TODO 2 `self_consistency`**: reject greedy sampling when n > 1; sample with the given temperature; tally votes; count unparseable samples in the denominator; stop early when the leader is unbeatable; abstain below `min_agreement`.
3. **TODO 3 `propose`**: the thought generator. Merge every pair of numbers with every operation, keeping exact `Fraction` values (some puzzles need 1/5).
4. **TODO 4 `lookahead_score`**: the strong evaluator: 1.0/0.0 for "sure/impossible" at 1–2 numbers, and the fraction of "sure" children for 3+ numbers.
5. **TODO 5 `tot_bfs`**: BFS with dedupe → score → keep top-`beam` → prune zero scores; count evaluations and record frontier sizes.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D05-cognition-planning-memory/labs/lab01_self_consistency_tot   # your work
python -m pytest D05-cognition-planning-memory/labs/lab01_self_consistency_tot                      # reference
cd D05-cognition-planning-memory/labs/lab01_self_consistency_tot && python solution.py              # demo
```

## Live mode
Export `NVIDIA_API_KEY` (build.nvidia.com) or `NIM_BASE_URL=http://localhost:8000/v1`, then run `python solution.py`. The demo sends the word problem to a real model five times at temperature 0.7. Observe:
* how often the samples actually disagree on an easy question (early stopping usually ends at 3 samples);
* the token bill for five samples compared with one;
* with a hybrid Nemotron model (`NIM_MODEL=nvidia/nvidia-nemotron-nano-9b-v2`, for example), add `/think` or `/no_think` as the system prompt and compare agreement and tokens. Check the model card for its current toggle and recommended sampling settings.

## Checkpoints
1. Why does the unparseable sample count in the agreement denominator but not in the vote?
2. With the weak `closeness_score`, which beam width first solves `[2, 3, 5, 12]`, and how many evaluations does it cost compared with `lookahead_score` at beam 1? What does that say about where to invest: breadth or a better evaluator?
3. `lookahead_score` is cheap here because it is a program. If each evaluation were an LLM call, how would you cap ToT's cost?
4. Which of these would you *not* use self-consistency for: a SQL row count, a ticket category, a marketing email? Why?

## Stretch goals
* Add parallel sampling with `concurrent.futures` and measure the wall-clock difference against sequential sampling with a real endpoint.
* Implement "universal self-consistency" for free-text answers: send all samples to a judge prompt that picks the most consistent one.
* Replace `lookahead_score` with an LLM value prompt ("sure / likely / impossible") in live mode and count the calls.
* Add a DFS variant with backtracking and a max-evaluations budget.
