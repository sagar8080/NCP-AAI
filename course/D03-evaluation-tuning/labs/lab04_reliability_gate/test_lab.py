import math

import numpy as np
import pytest

from labs_common.testing import load_target

lab = load_target(__file__)


def test_pass_at_k_unbiased_estimator():
    assert lab.pass_at_k(5, 1, 1) == pytest.approx(0.2)
    assert lab.pass_at_k(5, 1, 5) == 1.0
    assert lab.pass_at_k(5, 0, 3) == 0.0
    assert lab.pass_at_k(10, 3, 2) == pytest.approx(1 - math.comb(7, 2) / math.comb(10, 2))
    with pytest.raises(ValueError):
        lab.pass_at_k(3, 1, 4)


def test_pass_hat_k_measures_consistency_and_orders_correctly():
    assert lab.pass_hat_k(5, 4, 2) == pytest.approx(0.6)       # C(4,2)/C(5,2)
    assert lab.pass_hat_k(5, 1, 2) == 0.0                       # can't succeed twice with 1 success
    assert lab.pass_hat_k(8, 8, 8) == 1.0
    n, c = 8, 5
    for k in range(2, n + 1):
        assert lab.pass_hat_k(n, c, k) <= lab.pass_at_k(n, c, 1) <= lab.pass_at_k(n, c, k)
    # pass@1 == pass^1 == c/n
    assert lab.pass_at_k(n, c, 1) == pytest.approx(lab.pass_hat_k(n, c, 1)) == pytest.approx(c / n)
    trials = [[True, True, False, True], [False, False, False, True]]
    assert lab.suite_metric(trials, 2, "pass^k") == pytest.approx((3 / 6 + 0) / 2)


def test_bootstrap_ci_is_deterministic_contains_mean_and_shrinks_with_n():
    rng = np.random.default_rng(0)
    small = list(rng.random(25) < 0.7)
    big = small * 4
    m, lo, hi = lab.bootstrap_ci(small, seed=1)
    assert lo <= m <= hi
    assert lab.bootstrap_ci(small, seed=1) == (m, lo, hi)        # seeded -> reproducible in CI
    _, blo, bhi = lab.bootstrap_ci(big, seed=1)
    assert (bhi - blo) < 0.7 * (hi - lo)                         # ~1/sqrt(4) = half as wide


def test_paired_delta_and_mcnemar():
    base = [1.0, 0.0, 1.0, 1.0, 0.0] * 6
    d, lo, hi = lab.paired_bootstrap_delta(base, base)
    assert (d, lo, hi) == (0.0, 0.0, 0.0)                        # pairing removes task variance
    with pytest.raises(ValueError):
        lab.paired_bootstrap_delta([1.0, 0.0], [1.0])
    b = [True] * 10 + [False] * 10
    c = [False] * 10 + [False] * 10                              # 10 discordant, all against cand
    assert lab.mcnemar_exact_p(b, c) == pytest.approx(2 * 0.5 ** 10)
    assert lab.mcnemar_exact_p(b, b) == 1.0
    mixed = [True, False] * 5
    assert lab.mcnemar_exact_p(mixed, [not x for x in mixed]) == 1.0   # 5 vs 5 discordant


def test_regression_gate_three_way_decisions():
    base = [1.0] * 30 + [0.5] * 30
    assert lab.regression_gate(base, list(base)).decision == "pass"
    worse = [0.6] * 30 + [0.2] * 30
    g = lab.regression_gate(base, worse)
    assert g.decision == "fail" and g.hi < 0 and g.delta == pytest.approx(-0.35)
    assert lab.regression_gate(base[:10], worse[:10]).decision == "inconclusive"   # below min_n
    rng = np.random.default_rng(3)
    noisy_b = list((rng.random(40) < 0.6).astype(float))
    noisy_c = list((rng.random(40) < 0.6).astype(float))
    assert lab.regression_gate(noisy_b, noisy_c).decision == "inconclusive"


def test_gate_on_simulated_agents():
    p = np.linspace(0.3, 0.95, 60)
    base = lab.per_task_rate(lab.simulate_trials(p, 8, seed=1))
    bad = lab.per_task_rate(lab.simulate_trials(np.clip(p - 0.2, 0, 1), 8, seed=2))
    assert lab.regression_gate(base, bad).decision == "fail"
