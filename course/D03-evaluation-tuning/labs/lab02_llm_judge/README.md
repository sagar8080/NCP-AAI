---
id: D03-LAB02
title: "LLM-as-a-judge: position-swap debiasing and human calibration"
subtopics: [D3.2, D3.12]
minutes: 45
live: optional
---
# Lab 2 · LLM-as-a-judge: position-swap debiasing and human calibration

## Goal
Build a pairwise judge harness that (1) parses verdicts robustly, (2) asks twice with the answer slots swapped and only keeps verdicts that survive, and (3) measures agreement with human labels using Cohen's kappa. Then see which bias swapping fixes (position) and which it does not (verbosity).

## Exam mapping
- Position, verbosity and self-preference bias — which mitigation addresses which. (D3.2)
- Pairwise vs pointwise judging; why ties and "inconsistent" must be explicit outcomes. (D3.2)
- "Calibrate the judge against humans before trusting it": raw agreement vs chance-corrected kappa. (D3.2, D3.12)
- Win rate with ties as half-wins, the usual A/B summary for pairwise evals. (D3.12)

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 — `parse_verdict`.** Return `A`, `B` or `TIE` from the **last** `VERDICT: x` match (judges often restate the format while reasoning), tolerate case and markdown bold, else `INVALID`.
2. **TODO 2 — `judge_once` and `judge_debiased`.** `judge_once` puts answer 1 in slot A. `judge_debiased` also runs the swapped order, maps the second verdict back to original labels, and returns a `PairResult` — the agreed label if both orders agree, otherwise `tie` with `consistent=False`. Always call the judge with `temperature=0.0`.
3. **TODO 3 — `cohens_kappa`.** `(p_o - p_e) / (1 - p_e)`, with chance agreement `p_e` from each rater's label frequencies; return 1.0 in the degenerate `p_e == 1` case.
4. **TODO 4 — `position_consistency` and `win_rate`.** Share of pairs that survived the swap; candidate win rate with ties as 0.5.

`BiasedJudge` (given) simulates a judge that spots clearly better answers but breaks close calls in favour of slot A — and that also prefers a longer answer in one pair (verbosity bias).

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D03-evaluation-tuning/labs/lab02_llm_judge
python -m pytest D03-evaluation-tuning/labs/lab02_llm_judge
cd D03-evaluation-tuning/labs/lab02_llm_judge && PYTHONPATH=../../.. python solution.py
```
Expected shape of the demo: naive kappa ≈ 0.3, debiased kappa ≈ 0.85, position consistency ≈ 0.55, naive candidate win rate well below the human one.

## Live mode
With `NVIDIA_API_KEY` or a local NIM set, `python solution.py` also runs the calibration with a real model as the judge. Observe:
- position consistency of a real judge on near-tie pairs (it is rarely 100%);
- whether a bigger judge model raises kappa; whether changing the rubric ("penalise unnecessary length") fixes the verbosity pair;
- that the same model family judging its own outputs is a self-preference risk — use a different family as judge for model-selection decisions.

## Checkpoints
1. The judge answers `A` in both orders. What does that tell you, and what label should the pair get?
2. Raw agreement is 80% but kappa is 0.375. Explain the gap in one sentence.
3. Which bias survives position swapping in the demo, and name two mitigations for it.
4. Your judge's kappa vs. humans is 0.45. Would you gate releases on it? What would you change first?

## Stretch goals
- Add a pointwise mode (`SCORE: 1-5` with a rubric) and compare pointwise-derived preferences with pairwise ones on the same pairs.
- Implement a length-controlled win rate: bucket pairs by length ratio and report win rate per bucket.
- Bootstrap a CI for kappa (resample pairs) — with 11 pairs, how wide is it?
