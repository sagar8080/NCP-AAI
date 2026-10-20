---
id: D03-LAB04
title: "pass@k vs pass^k, bootstrap CIs and a CI regression gate"
subtopics: [D3.5, D3.6, D3.12]
minutes: 45
live: none
---
# Lab 4 · pass@k vs pass^k, bootstrap CIs and a CI regression gate

## Goal
Quantify agent reliability from repeated runs (pass@k vs pass^k), put confidence intervals on small-sample eval scores, and build a paired, non-inferiority regression gate that returns **pass / fail / inconclusive** for a CI pipeline.

## Exam mapping
- pass@k (any of k succeeds — best-of-k with a verifier) vs pass^k (all k succeed — consistency, τ-bench). (D3.5)
- Why a golden-set regression suite needs repeated runs (`nat eval --reps`) and paired comparison. (D3.6)
- Statistical significance on small eval sets: bootstrap CI, paired deltas, McNemar's exact test, and why "the score dropped 2 points" is not evidence. (D3.12)

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 — `pass_at_k`, `pass_hat_k`, `suite_metric`.** Unbiased pass@k `1 − C(n−c,k)/C(n,k)` and pass^k `C(c,k)/C(n,k)` from n runs with c successes; average per-task values over the suite.
2. **TODO 2 — `bootstrap_ci`.** Percentile bootstrap of the mean with a seeded `numpy` RNG (reproducible in CI), vectorised.
3. **TODO 3 — `paired_bootstrap_delta`, `mcnemar_exact_p`.** Bootstrap per-task differences (resample tasks, keep pairs). McNemar: only discordant tasks count; two-sided exact binomial p.
4. **TODO 4 — `regression_gate`.** Inconclusive below `min_n`; pass if the CI lower bound ≥ −margin; fail if the upper bound < 0; else inconclusive.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D03-evaluation-tuning/labs/lab04_reliability_gate
python -m pytest D03-evaluation-tuning/labs/lab04_reliability_gate
cd D03-evaluation-tuning/labs/lab04_reliability_gate && PYTHONPATH=../../.. python solution.py
```
The demo simulates 60 tasks × 8 reps and shows pass@k rising and pass^k falling with k, then runs the gate for an unchanged agent, a 12-point regression and a 3-point dip at 15 and 60 tasks.

## Live mode
None needed — the statistics are model-agnostic. To use it for real, feed it per-task scores from `nat eval --reps=N` (average each item's evaluator score across reps), with baseline and candidate evaluated on the same dataset.

## Checkpoints
1. A coding agent is deployed with 5 samples and a unit-test verifier. Which metric predicts production success? A refund agent that acts once per customer?
2. Why does pairing make the delta CI narrower than two independent CIs?
3. The gate says "inconclusive". List three things you can do, in order of cost.
4. 10 tasks flipped from pass to fail and 2 from fail to pass. Is that significant at α = 0.05 (McNemar)?

## Stretch goals
- Add a Wilson score interval for a single pass rate and compare with the bootstrap on n = 20.
- Add a multiple-comparisons correction (Bonferroni) when the gate checks 6 metrics at once.
- Wire the gate into a pytest test that reads two JSON result files and fails the build on `"fail"`.
