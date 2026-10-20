from labs_common.testing import load_target
lab = load_target(__file__)

import pytest


def test_percentile_nearest_rank():
    vals = [float(v) for v in range(1, 21)]          # 1..20
    assert lab.percentile(vals, 50) == 10.0
    assert lab.percentile(vals, 95) == 19.0
    assert lab.percentile(vals, 99) == 20.0
    assert lab.percentile([5.0], 99) == 5.0
    with pytest.raises(ValueError):
        lab.percentile([], 50)


def test_itl_excludes_ttft():
    # 10 output tokens, TTFT 500 ms, e2e 590 ms -> 9 gaps of 10 ms
    assert lab.inter_token_latency(590.0, 500.0, 10) == pytest.approx(10.0)
    assert lab.inter_token_latency(500.0, 500.0, 1) == 0.0


def test_single_request_ttft_is_prefill_iteration():
    cfg = lab.ServerConfig(max_batch=4, prefill_ms_per_token=0.1, decode_base_ms=10.0,
                           decode_per_seq_ms=1.0)
    r = lab.Request(rid=0, arrival_ms=0.0, prompt_tokens=1000, output_tokens=5)
    rec = lab.simulate([r], cfg, "continuous").records[0]
    assert rec.ttft_ms == pytest.approx(10.0 + 0.1 * 1000)       # base + prefill, no decode width
    assert rec.itl_ms == pytest.approx(10.0 + 1.0)               # one sequence decoding alone


def test_iteration_cost_components():
    cfg = lab.ServerConfig(max_batch=8, prefill_ms_per_token=0.05, decode_base_ms=8.0,
                           decode_per_seq_ms=0.5)
    assert lab.iteration_ms(cfg, 0, 0) == pytest.approx(8.0)
    assert lab.iteration_ms(cfg, 4, 200) == pytest.approx(8.0 + 2.0 + 10.0)


def test_admission_policies():
    cfg = lab.ServerConfig(max_batch=4)
    reqs = [lab.Request(i, 0.0, 10, 10) for i in range(6)]
    w = list(reqs)
    assert [r.rid for r in lab.admit(w, 1, cfg, "continuous")] == [0, 1, 2]   # fill free slots now
    w = list(reqs)
    assert lab.admit(w, 1, cfg, "static") == []                               # wait for batch to drain
    assert len(lab.admit(w, 0, cfg, "static")) == 4
    assert len(w) == 2


def test_continuous_beats_static_under_load():
    wl = lab.make_workload(n=60, rate_per_s=8.0, seed=3)
    cfg = lab.ServerConfig(max_batch=8)
    st = lab.simulate(wl, cfg, "static").summary()
    co = lab.simulate(wl, cfg, "continuous").summary()
    assert co["throughput_tok_s"] > st["throughput_tok_s"] * 1.2
    assert co["ttft_p95_ms"] < st["ttft_p95_ms"]


def test_prefix_cache_cuts_ttft_only_when_prefix_is_shared():
    cfg = lab.ServerConfig(max_batch=8)
    shared = lab.make_workload(n=40, rate_per_s=6.0, seed=5, shared=True)
    off = lab.simulate(shared, cfg, "continuous", prefix_cache=False).summary()
    on = lab.simulate(shared, cfg, "continuous", prefix_cache=True).summary()
    assert on["ttft_mean_ms"] < off["ttft_mean_ms"]
    assert on["prefilled_tokens"] < off["prefilled_tokens"] - 30 * 1000   # 39 hits x 1000 tokens
    unique = lab.make_workload(n=40, rate_per_s=6.0, seed=5, shared=False)
    a = lab.simulate(unique, cfg, "continuous", prefix_cache=False).summary()
    b = lab.simulate(unique, cfg, "continuous", prefix_cache=True).summary()
    assert a["prefilled_tokens"] == b["prefilled_tokens"]                  # nothing to reuse


def test_bigger_batch_raises_throughput_and_itl():
    wl = lab.make_workload(n=60, rate_per_s=8.0, seed=11)
    rows = lab.sweep_concurrency(wl, [1, 4, 16])
    thr = [r["throughput_tok_s"] for r in rows]
    itl = [r["itl_mean_ms"] for r in rows]
    assert thr[0] < thr[1] < thr[2]          # batching amortises the weight reads
    assert itl[0] < itl[1] < itl[2]          # ...at the cost of per-user token speed
