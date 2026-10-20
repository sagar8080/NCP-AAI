"""Lab 4 · Reliability (pass@k vs pass^k), bootstrap confidence intervals and a CI
regression gate — reference solution.

Agents are stochastic. Run each task n times and count c successes, then ask two different
questions:

* pass@k  — P(at least one of k attempts succeeds). Right for "generate k candidates and a
            verifier picks one" (code + unit tests). Grows with k.
* pass^k  — P(all k attempts succeed) (tau-bench). Right for "a customer-facing agent must
            succeed every time". Shrinks with k and exposes flakiness pass@1 hides.

Small eval sets make every average noisy, so a regression gate should compare a candidate to
the baseline on the SAME tasks (paired), put a confidence interval on the difference and
return pass / fail / inconclusive — not "the number went down by 2 points, block the merge".
"""
from __future__ import annotations

from dataclasses import dataclass
from math import comb
from typing import Sequence

import numpy as np


# --------------------------------------------------------------------------- TODO 1
def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator (Chen et al., 2021): 1 - C(n-c, k) / C(n, k).

    n attempts, c successes. Requires k <= n. If fewer than k failures exist, any k-subset
    contains a success -> 1.0.
    """
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """pass^k estimator (Yao et al., tau-bench): C(c, k) / C(n, k) — chance that k attempts
    drawn without replacement from the n observed ones ALL succeed."""
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return comb(c, k) / comb(n, k)


def suite_metric(trials: Sequence[Sequence[bool]], k: int, metric: str = "pass@k") -> float:
    """Average a per-task estimator over tasks. `trials[i]` = outcomes of task i's n runs."""
    fn = pass_at_k if metric == "pass@k" else pass_hat_k
    return float(np.mean([fn(len(t), sum(t), k) for t in trials]))


# --------------------------------------------------------------------------- TODO 2
def bootstrap_ci(values: Sequence[float], *, n_boot: int = 2000, alpha: float = 0.05,
                 seed: int = 0) -> tuple[float, float, float]:
    """(mean, lo, hi) percentile bootstrap CI of the mean. Resample tasks with replacement."""
    x = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    means = x[idx].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(x.mean()), float(lo), float(hi)


# --------------------------------------------------------------------------- TODO 3
def paired_bootstrap_delta(base: Sequence[float], cand: Sequence[float], *, n_boot: int = 2000,
                           alpha: float = 0.05, seed: int = 0) -> tuple[float, float, float]:
    """(delta, lo, hi) for mean(cand - base) resampling TASKS jointly (keeps the pairing).

    Pairing removes between-task variance (some tasks are just hard for every model), which
    makes the interval far tighter than comparing two independent CIs.
    """
    b, c = np.asarray(base, dtype=float), np.asarray(cand, dtype=float)
    if b.shape != c.shape:
        raise ValueError("paired comparison needs the same tasks in the same order")
    return bootstrap_ci(c - b, n_boot=n_boot, alpha=alpha, seed=seed)


def mcnemar_exact_p(base_pass: Sequence[bool], cand_pass: Sequence[bool]) -> float:
    """Two-sided exact McNemar test on paired pass/fail outcomes.

    Only discordant tasks carry information: b = base passes & cand fails, c = the reverse.
    Under H0 each discordant task is a fair coin: p = 2 * P(Binom(b+c, 0.5) <= min(b, c)).
    """
    b = sum(1 for x, y in zip(base_pass, cand_pass) if x and not y)
    c = sum(1 for x, y in zip(base_pass, cand_pass) if y and not x)
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


# --------------------------------------------------------------------------- TODO 4
@dataclass
class GateResult:
    decision: str        # "pass" | "fail" | "inconclusive"
    delta: float
    lo: float
    hi: float
    n: int
    reason: str


def regression_gate(base: Sequence[float], cand: Sequence[float], *, margin: float = 0.02,
                    alpha: float = 0.05, min_n: int = 20, seed: int = 0) -> GateResult:
    """Non-inferiority gate on per-task scores (e.g. per-task pass rate over n reps).

    * fewer than min_n tasks                      -> inconclusive (don't pretend)
    * CI lower bound >= -margin                   -> pass (at worst a tolerated dip)
    * CI upper bound < 0                          -> fail (confident regression beyond margin)
    * otherwise                                   -> inconclusive (add tasks or reps)
    """
    n = len(base)
    delta, lo, hi = paired_bootstrap_delta(base, cand, alpha=alpha, seed=seed)
    if n < min_n:
        return GateResult("inconclusive", delta, lo, hi, n, f"only {n} tasks (< {min_n})")
    if lo >= -margin:
        return GateResult("pass", delta, lo, hi, n, f"lower bound {lo:+.3f} >= -{margin}")
    if hi < 0:
        return GateResult("fail", delta, lo, hi, n, f"upper bound {hi:+.3f} < 0")
    return GateResult("inconclusive", delta, lo, hi, n, f"CI [{lo:+.3f}, {hi:+.3f}] spans the margin")


# --------------------------------------------------------------------------- demo simulation (given)
def simulate_trials(p_success: Sequence[float], n_reps: int, seed: int) -> list[list[bool]]:
    rng = np.random.default_rng(seed)
    return [list(rng.random(n_reps) < p) for p in p_success]


def per_task_rate(trials: Sequence[Sequence[bool]]) -> list[float]:
    return [sum(t) / len(t) for t in trials]


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    difficulty = rng.uniform(0.3, 0.98, size=60)            # per-task success prob of baseline
    base = simulate_trials(difficulty, 8, seed=1)
    for k in (1, 2, 4, 8):
        print(f"k={k}: pass@k={suite_metric(base, k):.3f}  pass^k={suite_metric(base, k, 'pass^k'):.3f}")
    print("pass@k rises with k (retry-with-verifier), pass^k falls (consistency).")

    m, lo, hi = bootstrap_ci(per_task_rate(base))
    print(f"\nBaseline mean per-task pass rate {m:.3f}, 95% CI [{lo:.3f}, {hi:.3f}] on 60 tasks")

    scenarios = {
        "same agent, new seed": difficulty,
        "real regression (-12 pts)": np.clip(difficulty - 0.12, 0, 1),
        "small dip (-3 pts)": np.clip(difficulty - 0.03, 0, 1),
    }
    for name, p in scenarios.items():
        cand = simulate_trials(p, 8, seed=2)
        for n_tasks, margin in ((15, 0.02), (60, 0.02), (60, 0.05)):
            g = regression_gate(per_task_rate(base[:n_tasks]), per_task_rate(cand[:n_tasks]),
                                margin=margin)
            print(f"{name:26s} n={n_tasks:2d} margin={margin:.2f}: {g.decision:12s} delta={g.delta:+.3f} "
                  f"CI=[{g.lo:+.3f}, {g.hi:+.3f}]")
    print("\nSmall sets are inconclusive by construction; a tolerated margin must be chosen up "
          "front (and justified), and a 3-point dip cannot be told apart from noise at n=60.")
