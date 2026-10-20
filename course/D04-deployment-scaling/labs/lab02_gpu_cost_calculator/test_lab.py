from labs_common.testing import load_target
lab = load_target(__file__)

import pytest


def test_weight_memory_scales_with_precision():
    m = lab.LLAMA_3_1_70B
    assert lab.weights_gb(m, "bf16") == pytest.approx(141.2, rel=1e-3)   # ~2 bytes/param
    assert lab.weights_gb(m, "fp8") == pytest.approx(lab.weights_gb(m, "bf16") / 2)
    # 4-bit formats carry scale overhead: more than a quarter of bf16, less than fp8
    for p in ("int4_awq", "nvfp4"):
        assert lab.weights_gb(m, "bf16") / 4 < lab.weights_gb(m, p) < lab.weights_gb(m, "fp8")
    assert lab.weights_gb(m, "nvfp4") > lab.weights_gb(m, "int4_awq")      # 1 scale/16 vs 1/128


def test_kv_bytes_per_token_uses_kv_heads():
    # 2 (K,V) x 32 layers x 8 KV heads x 128 dim x 2 bytes = 128 KiB (GQA, not 32 query heads)
    assert lab.kv_bytes_per_token(lab.LLAMA_3_1_8B) == 131072
    assert lab.kv_bytes_per_token(lab.LLAMA_3_1_70B) == 327680
    assert lab.kv_bytes_per_token(lab.LLAMA_3_1_70B, "fp8") == 327680 // 2


def test_concurrency_limited_by_kv_budget():
    gpu = lab.GPU("80", 80.0)
    m = lab.LLAMA_3_1_8B
    short = lab.max_concurrent_sequences(m, "bf16", gpu, 1, 2048)
    long = lab.max_concurrent_sequences(m, "bf16", gpu, 1, 8192)
    assert short >= 4 * long - 4                    # 4x longer context -> ~4x fewer sequences
    assert lab.max_concurrent_sequences(m, "fp8", gpu, 1, 8192) > long   # smaller weights -> more KV
    assert lab.max_concurrent_sequences(lab.LLAMA_3_1_70B, "bf16", gpu, 1, 4096) == 0  # doesn't fit


def test_min_tensor_parallel():
    gpu = lab.GPU("80", 80.0)
    m = lab.LLAMA_3_1_70B
    assert lab.min_tensor_parallel(m, "bf16", gpu, 8192, 32) == 4
    assert lab.min_tensor_parallel(m, "nvfp4", gpu, 8192, 32) == 2
    assert lab.min_tensor_parallel(m, "bf16", gpu, 131072, 1000) is None


def test_agent_tokens_grow_superlinearly_with_steps():
    def tin(steps):
        return lab.task_tokens(lab.AgentTaskShape(steps, 2000, 200, 100, 500))["input"]
    assert tin(1) == 2200
    assert tin(2) == 2200 + 2800
    assert tin(8) > 4 * tin(2)                        # re-sending history is the cost driver
    t = lab.task_tokens(lab.AgentTaskShape(4, 2000, 200, 100, 500))
    assert t["output"] == 400
    assert 0 < t["cacheable_input"] < t["input"]
    assert t["input"] - t["cacheable_input"] == 2200 + 3 * 500


def test_api_cost_and_cache_discount():
    tk = {"input": 1_000_000, "output": 100_000, "cacheable_input": 800_000}
    price = lab.ApiPrice(1.0, 4.0, cached_input_discount=0.5)
    assert lab.api_cost_per_task(tk, price) == pytest.approx(1.0 + 0.4)
    assert lab.api_cost_per_task(tk, price, use_cache=True) == pytest.approx(0.2 + 0.4 + 0.4)


def test_self_host_is_a_step_function_and_break_even():
    assert lab.self_host_monthly_usd(2.0, 4, 3, hours=100) == pytest.approx(2400)
    assert lab.break_even_tasks(10_000, 0.02) == pytest.approx(500_000)
    low = lab.compare(10_000, 0.02, 3.0, 2, 6000, 40_000, min_replicas=2)
    high = lab.compare(5_000_000, 0.02, 3.0, 2, 6000, 40_000, min_replicas=2)
    assert low["winner"] == "api" and low["replicas"] == 2       # idle GPUs still cost money
    assert high["winner"] == "self-host" and high["replicas"] > 2
    assert lab.replicas_needed(1, 6000, 40_000, min_replicas=2) == 2
