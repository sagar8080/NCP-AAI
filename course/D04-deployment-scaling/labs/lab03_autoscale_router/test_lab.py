from labs_common.testing import load_target
lab = load_target(__file__)

import math

from labs_common.llm import ScriptedLLM


# ----------------------------------------------------------------- Part A
def test_hpa_formula_and_tolerance():
    assert lab.hpa_desired(4, 16.0, 8.0) == 8           # ceil(4 * 16/8)
    assert lab.hpa_desired(3, 10.0, 8.0) == 4           # ceil(3 * 1.25) = ceil(3.75)
    assert lab.hpa_desired(5, 8.6, 8.0) == 5            # ratio 1.075 inside 10 % tolerance
    assert lab.hpa_desired(4, 2.0, 8.0) == 1            # ceil(4 * 0.25)


def test_cpu_hpa_never_scales_a_gpu_bound_llm_server():
    ticks = lab.simulate_hpa(lab.burst_profile(), lab.HPAConfig("cpu", 0.7))
    assert max(k.ready for k in ticks) == 1              # CPU stays far below 70 %
    assert max(k.queue for k in ticks) > 1000             # while the queue explodes


def test_queue_and_kv_metrics_scale_out_and_cut_slo_violations():
    load = lab.burst_profile()
    cpu = lab.simulate_hpa(load, lab.HPAConfig("cpu", 0.7))
    for cfg in (lab.HPAConfig("queue_depth", 8.0), lab.HPAConfig("kv_cache", 0.7)):
        ticks = lab.simulate_hpa(load, cfg)
        assert max(k.ready for k in ticks) >= 6            # 12 req/s / 2 req/s per replica
        assert lab.slo_violations(ticks) < lab.slo_violations(cpu) / 2


def test_faster_startup_reduces_violations():
    load = lab.burst_profile()
    slow = lab.simulate_hpa(load, lab.HPAConfig("queue_depth", 8.0, startup_ticks=8))
    fast = lab.simulate_hpa(load, lab.HPAConfig("queue_depth", 8.0, startup_ticks=2))
    assert lab.slo_violations(fast) < lab.slo_violations(slow)   # pre-cached weights matter


def test_scale_down_waits_for_stabilization_window():
    load = [12.0] * 30 + [0.5] * 10 + [12.0] * 5          # short lull inside the 20-tick window
    ticks = lab.simulate_hpa(load, lab.HPAConfig("kv_cache", 0.7, scale_down_window_ticks=20))
    held = ticks[29].spec_replicas
    assert held >= 6
    assert all(k.spec_replicas >= held for k in ticks[30:40])   # no scale-in during the lull
    long = [12.0] * 30 + [0.5] * 40
    ticks = lab.simulate_hpa(long, lab.HPAConfig("kv_cache", 0.7, scale_down_window_ticks=20))
    assert ticks[-1].spec_replicas == 1                          # eventually scales in


def test_queue_depth_alone_flaps_under_steady_load_but_max_of_metrics_holds():
    steady = [12.0] * 120
    q = lab.simulate_hpa(steady, lab.HPAConfig("queue_depth", 8.0))
    combo = lab.simulate_hpa(steady, lab.HPAConfig("queue_depth", 8.0, extra=[("kv_cache", 0.7)]))
    assert min(k.spec_replicas for k in q[20:]) == 1              # queue reads 0 -> scale in -> backlog
    assert min(k.spec_replicas for k in combo[20:]) >= 6          # HPA takes the max proposal
    assert lab.replica_changes(combo) < lab.replica_changes(q)
    assert lab.slo_violations(combo) < lab.slo_violations(q)


# ----------------------------------------------------------------- Part B
def test_token_bucket_burst_then_refill():
    now = [0.0]
    b = lab.TokenBucket(rate=100, capacity=500, clock=lambda: now[0])
    assert b.try_take(400) == (True, 0.0)
    ok, retry = b.try_take(300)
    assert not ok and math.isclose(retry, 2.0)            # needs 200 more at 100/s
    now[0] = 2.0
    assert b.try_take(300)[0]
    assert b.try_take(10_000) == (False, math.inf)          # larger than the bucket: never fits


def test_admission_429_vs_503_backpressure():
    now = [0.0]
    ac = lab.AdmissionController(max_queue=2, tenant_tokens_per_s=100, tenant_burst_tokens=1000,
                                 clock=lambda: now[0], drain_rps=0.5)
    assert ac.submit("noisy", 900).status == 202
    d = ac.submit("noisy", 900)
    assert d.status == 429 and d.retry_after_s > 0           # tenant limit: other tenants unaffected
    assert ac.submit("quiet", 50).status == 202
    full = ac.submit("quiet", 50)
    assert full.status == 503 and full.retry_after_s == 2.0   # bounded queue sheds load
    ac.pop()
    assert ac.submit("quiet", 50).status == 202


# ----------------------------------------------------------------- Part C
def test_cascade_escalates_on_low_confidence_or_bad_json_and_counts_both_costs():
    small = lab.Tier("s", ScriptedLLM(['{"answer": "4", "confidence": 0.9}',
                                       '{"answer": "?", "confidence": 0.2}',
                                       'not json'], tokens_per_call=(100, 0)), 1.0)
    large = lab.Tier("l", ScriptedLLM(["L1", "L2"], tokens_per_call=(100, 0)), 10.0)
    r1 = lab.cascade("2+2?", small, large)
    assert (r1.tier, r1.escalated, r1.answer) == ("s", False, "4")
    assert math.isclose(r1.cost_usd, 100 * 1.0 / 1e6)
    r2 = lab.cascade("hard", small, large)
    assert r2.escalated and r2.answer == "L1"
    assert math.isclose(r2.cost_usd, (100 * 1.0 + 100 * 10.0) / 1e6)   # the failed try is not free
    r3 = lab.cascade("hard", small, large)
    assert r3.escalated and "unparseable" in r3.trace[0]
    assert len(large.llm.calls) == 2


def test_rule_router_needs_no_llm_call():
    assert lab.route_by_rules("What is the capital of France?") == "small"
    assert lab.route_by_rules("Diagnose why the pipeline failed") == "large"
    assert lab.route_by_rules("word " * 60) == "large"
