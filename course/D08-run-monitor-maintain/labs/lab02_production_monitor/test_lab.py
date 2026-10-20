from labs_common.testing import load_target
lab = load_target(__file__)

import math

import pytest


def rec(i, success=True, *, steps=4, tin=1000, tout=200, calls=2, errs=0, lat=1.0, topic="billing",
        prompt="v7", failure=None, failed_tool=None):
    return lab.RunRecord(f"r{i}", success, steps, tin, tout, calls, errs, lat, topic,
                         {"prompt": prompt}, failure, failed_tool)


def test_compute_metrics_uses_the_right_denominators():
    runs = [rec(0, True, calls=4, errs=1, lat=1.0), rec(1, False, calls=0, lat=3.0, steps=8),
            rec(2, True, calls=6, errs=0, lat=2.0), rec(3, False, calls=10, errs=4, lat=10.0, steps=10)]
    m = lab.compute_metrics(runs, lab.Pricing(input_per_1m=1.0, output_per_1m=5.0))
    assert m.runs == 4 and m.task_success_rate == 0.5
    assert m.tool_error_rate == pytest.approx(5 / 20)          # per tool call, not per run
    assert m.steps_per_task == pytest.approx(6.5)
    assert m.tokens_per_task == pytest.approx(1200)
    per_run = 1000 / 1e6 * 1.0 + 200 / 1e6 * 5.0
    assert m.cost_per_task == pytest.approx(per_run)
    assert m.cost_per_successful_task == pytest.approx(2 * per_run)  # failures still cost money
    assert m.p95_latency_s == 10.0 and m.p50_latency_s == 2.0
    assert lab.percentile(list(range(1, 101)), 95) == 95
    assert lab.compute_metrics([]).runs == 0


def test_loop_guard_stops_repeats_budget_and_steps():
    g = lab.LoopGuard(max_steps=10, max_tokens=5000, repeat_limit=3, window=4)
    assert g.check("search", {"q": "a"}, 100) is None
    assert g.check("search", {"q": "b"}, 200) is None       # different args: not a repeat
    assert g.check("search", {"q": "a"}, 300) is None
    assert g.check("search", {"q": "a"}, 400) == "repeated_call"
    g2 = lab.LoopGuard(max_steps=10, max_tokens=5000)
    assert g2.check("t", {}, 6000) == "token_budget"
    g3 = lab.LoopGuard(max_steps=2, repeat_limit=99)
    assert [g3.check("t", {"i": i}, 0) for i in range(3)] == [None, None, "max_steps"]
    # repeats that fall out of the sliding window are forgiven
    g4 = lab.LoopGuard(repeat_limit=2, window=2)
    assert [g4.check(n, {}, 0) for n in ("a", "b", "a", "c", "a")] == [None] * 5


def test_cost_anomaly_is_robust_to_a_past_spike():
    history = [1.0, 1.02, 0.98, 1.01, 0.99, 1.03, 0.97, 1.0, 1.01, 0.99, 25.0]  # one old incident
    assert not lab.is_cost_anomaly(history, 1.05)
    assert lab.is_cost_anomaly(history, 3.0)          # a mean/stddev detector would miss this
    mean, sd = sum(history) / len(history), (sum((h - sum(history) / len(history)) ** 2 for h in history) / len(history)) ** 0.5
    assert (3.0 - mean) / sd < 3, "sanity: the naive z-score really would miss it"
    assert not lab.is_cost_anomaly(history[:5], 50.0), "too little history: do not alert"
    assert not lab.is_cost_anomaly(history, 0.2), "cheaper is not a cost anomaly"


def test_psi_detects_topic_drift_and_handles_unseen_categories():
    base = {"billing": 50, "orders": 40, "returns": 10}
    assert lab.psi(base, dict(base)) == pytest.approx(0.0, abs=1e-12)
    assert lab.psi(base, {"billing": 100, "orders": 80, "returns": 20}) == pytest.approx(0.0, abs=1e-12)
    small = lab.psi(base, {"billing": 48, "orders": 42, "returns": 10})
    big = lab.psi(base, {"billing": 20, "orders": 20, "returns": 60})
    assert lab.drift_status(small) == "stable" and lab.drift_status(big) == "significant"
    unseen = lab.psi(base, ["billing"] * 50 + ["orders"] * 40 + ["gdpr_request"] * 10)
    assert math.isfinite(unseen) and unseen > 0.25   # new intent appeared, no ZeroDivisionError
    assert lab.psi(base, {"billing": 1}) > 0


@pytest.mark.parametrize("sig, expected", [
    ("HTTP 503 Service Unavailable", "infra"),
    ("ReadTimeout: request timed out after 30s", "infra"),
    ("HTTP 429 rate limit exceeded", "infra"),
    ("CUDA out of memory", "infra"),
    ("HTTP 422 unexpected field 'customerId'", "dependency"),
    ("pydantic ValidationError: missing field 'sku'", "dependency"),
    ("final answer contradicted retrieved policy", "model"),
    ("agent called unknown tool 'refund_all'", "model"),
    (None, "none"),
])
def test_classify_failure_infra_vs_dependency_vs_model(sig, expected):
    assert lab.classify_failure(sig) == expected


def test_multiwindow_burn_rate_needs_both_windows():
    slo = 0.99                                  # 1% error budget
    bad_long = [rec(i, success=i % 5 != 0) for i in range(100)]      # 20% errors -> burn 20
    good_short = [rec(i) for i in range(20)]
    bad_short = [rec(i, success=i % 2 == 0) for i in range(20)]      # 50% errors -> burn 50
    assert lab.burn_rate(20, 100, slo) == pytest.approx(20.0)
    assert lab.burn_rate_alert(bad_long, bad_short, slo_target=slo)
    assert not lab.burn_rate_alert(bad_long, good_short, slo_target=slo), "already recovered: no page"
    assert not lab.burn_rate_alert(good_short * 5, bad_short, slo_target=slo), "short blip: no page"


def make_monitor(**kw):
    return lab.Monitor(slo_target=0.99, baseline_topics={"billing": 50, "orders": 50},
                       cost_history=[0.0008 * (1 + 0.02 * (i % 5 - 2)) for i in range(30)],
                       pricing=lab.Pricing(), **kw)


def healthy(n, start=0, **kw):
    return [rec(start + i, topic=("billing", "orders")[i % 2], **kw) for i in range(n)]


def test_monitor_pages_on_runaway_but_only_tickets_drift():
    mon = make_monitor(runaway_steps=12)
    drifted = [rec(i, topic="warranty") for i in range(60)]
    alerts = mon.evaluate(drifted, healthy(10))
    assert [(a.name, a.severity) for a in alerts] == [("input_drift", "ticket")]
    loopy = healthy(9) + [rec(99, steps=30, tin=40000, tout=4000)]
    names = {a.name: a for a in mon.evaluate(healthy(60), loopy)}
    assert names["runaway_loop"].severity == "page" and names["cost_anomaly"].severity == "page"
    assert mon.evaluate(healthy(60), healthy(10)) == []


def test_respond_rolls_back_the_regressing_prompt_not_the_infra():
    mon = make_monitor()
    flags = lab.FlagStore({"autonomous_tools": True}, {"prompt": ["v6", "v7"], "model": ["m1"]})
    long_w = healthy(30, prompt="v6") + [rec(100 + i, success=i % 2 == 0, prompt="v7",
                                             failure="wrong answer") for i in range(30)]
    short_w = healthy(5, prompt="v6") + [rec(200 + i, success=False, prompt="v7", failure="wrong answer")
                                         for i in range(5)]
    alerts = mon.evaluate(long_w, short_w)
    assert any(a.category == "model" and a.severity == "page" for a in alerts)
    actions = lab.respond(alerts, flags, long_w + short_w)
    assert "rollback:prompt->v6" in actions and flags.active("prompt") == "v6"
    assert flags.active("model") == "m1", "only the regressing component is rolled back"
    assert any(e[0] == "rollback" and "v7 -> v6" in e[1] for e in flags.audit)

    flags2 = lab.FlagStore({"autonomous_tools": True}, {"prompt": ["v6", "v7"]})
    infra_long = [rec(i, success=i % 2 == 0, failure="HTTP 503", topic=("billing", "orders")[i % 2])
                  for i in range(60)]
    infra_short = [rec(i, success=False, failure="HTTP 503") for i in range(10)]
    actions2 = lab.respond(mon.evaluate(infra_long, infra_short), flags2, infra_long + infra_short)
    assert actions2 == ["page:infra-oncall"] and flags2.active("prompt") == "v7"

    with pytest.raises(RuntimeError):
        lab.FlagStore({}, {"model": ["m1"]}).rollback("model", "nothing to go back to")


def test_respond_kill_switch_and_tool_disable():
    mon = make_monitor(runaway_steps=12)
    flags = lab.FlagStore({"autonomous_tools": True, "tool:crm": True}, {"prompt": ["v7"]})
    loopy = healthy(9) + [rec(99, steps=30, tin=40000, tout=4000)]
    actions = lab.respond(mon.evaluate(healthy(60), loopy), flags, loopy)
    assert actions == ["kill_switch:autonomous_tools"] and not flags.is_enabled("autonomous_tools")

    dep_long = [rec(i, success=i % 2 == 0, calls=3, errs=0 if i % 2 == 0 else 1,
                    failure=None if i % 2 == 0 else "HTTP 422 schema mismatch",
                    failed_tool=None if i % 2 == 0 else "crm") for i in range(60)]
    dep_short = [rec(i, success=False, calls=3, errs=1, failure="HTTP 422 schema mismatch", failed_tool="crm")
                 for i in range(10)]
    actions = lab.respond(mon.evaluate(dep_long, dep_short), flags, dep_long + dep_short)
    assert "disable_tool:crm" in actions and not flags.is_enabled("tool:crm")
    assert flags.active("prompt") == "v7"
