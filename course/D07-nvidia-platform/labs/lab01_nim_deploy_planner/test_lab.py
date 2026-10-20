from labs_common.testing import load_target
lab = load_target(__file__)

import pytest

H100x2 = lab.GPUInventory("NVIDIA H100 80GB HBM3", 80, 2)
H100x8 = lab.GPUInventory("NVIDIA H100 80GB HBM3", 80, 8)
L40S = lab.GPUInventory("NVIDIA L40S", 48, 1)
A10G = lab.GPUInventory("NVIDIA A10G", 24, 1)


@pytest.fixture(scope="module")
def profiles():
    return lab.load_manifest()


def test_weights_sizing_by_precision():
    assert lab.weights_gb(70, "bf16") == pytest.approx(140)
    assert lab.weights_gb(70, "fp8") == pytest.approx(70)
    assert lab.weights_gb(8, "int4_awq") == pytest.approx(4)
    with pytest.raises(ValueError):
        lab.weights_gb(8, "fp3")


def test_optimized_profile_requires_matching_gpu_and_enough_gpus(profiles):
    by = {p.description: p for p in profiles}
    assert lab.is_compatible(by["tensorrt_llm-H100-fp8-tp2-latency"], H100x2)
    assert not lab.is_compatible(by["tensorrt_llm-H100-fp8-tp2-latency"], L40S)       # wrong GPU model
    assert not lab.is_compatible(by["tensorrt_llm-L40S-fp8-tp1-throughput"], H100x2)  # built for L40S
    assert not lab.is_compatible(by["vllm-bf16-tp2"], L40S)                            # needs 2 GPUs
    assert lab.is_compatible(by["vllm-bf16-tp1"], L40S)                                # generic runs anywhere it fits


def test_auto_selection_follows_documented_order(profiles):
    # optimized > generic, TRT-LLM first, fp8 over bf16, highest TP, latency over throughput
    s = lab.select_profile(profiles, H100x2)
    assert s.profile.description == "tensorrt_llm-H100-fp8-tp2-latency"
    assert s.replicas == 1


def test_generic_fallback_when_no_optimized_profile_matches(profiles):
    s = lab.select_profile(profiles, A10G)
    assert not s.profile.optimized
    assert s.profile.engine == "vllm"          # vllm ranks above sglang among generic profiles


def test_throughput_objective_uses_fewest_gpus_and_replicates(profiles):
    auto = lab.select_profile(profiles, H100x8)
    tput = lab.select_profile(profiles, H100x8, objective="throughput")
    assert auto.profile.optimization == "latency"            # NIM default is NOT throughput
    assert tput.profile.optimization == "throughput"
    assert tput.profile.tp == 1 and tput.replicas == 8
    assert tput.replicas > auto.replicas


def test_pinned_profile_on_wrong_hardware_fails_with_alternatives(profiles):
    with pytest.raises(lab.ProfileError) as e:
        lab.select_profile(profiles, L40S, env_profile="tensorrt_llm-H100-fp8-tp2-latency")
    assert "tensorrt_llm-L40S-fp8-tp1-throughput" in str(e.value)


def test_pin_by_id_or_description_and_default_means_auto(profiles):
    target = next(p for p in profiles if p.description == "vllm-bf16-tp1")
    assert lab.select_profile(profiles, H100x2, env_profile=target.id).profile == target
    assert lab.select_profile(profiles, H100x2, env_profile="vllm-bf16-tp1").profile == target
    assert lab.select_profile(profiles, H100x2, env_profile="default").profile.description == \
        "tensorrt_llm-H100-fp8-tp2-latency"
    with pytest.raises(lab.ProfileError):
        lab.select_profile(profiles, H100x2, env_profile="does-not-exist")


def test_lora_requires_lora_capable_profile(profiles):
    s = lab.select_profile(profiles, H100x2, lora=True)
    assert s.profile.lora
    no_lora = [p for p in profiles if not p.lora]
    with pytest.raises(lab.ProfileError):
        lab.select_profile(no_lora, H100x2, lora=True)


def test_mig_picks_smallest_fitting_instance_and_packs():
    services = [lab.Service("guard-a", 17), lab.Service("guard-b", 17), lab.Service("embed", 6),
                lab.Service("rerank", 5), lab.Service("jailbreak", 3)]
    plan = lab.plan_mig(services, "H100-80GB", 1)
    by = {p.service: p.mig_profile for p in plan}
    assert by["embed"] == "1g.10gb" and by["guard-a"] == "1g.20gb"
    assert {p.gpu_index for p in plan} == {0}


def test_mig_overflow_and_unsupported_gpu():
    big = [lab.Service(f"svc{i}", 30) for i in range(3)]         # 3x 3g.40gb cannot share one GPU
    with pytest.raises(lab.PlacementError):
        lab.plan_mig(big, "H100-80GB", 1)
    assert len({p.gpu_index for p in lab.plan_mig(big, "H100-80GB", 2)}) == 2
    with pytest.raises(lab.PlacementError):
        lab.plan_mig([lab.Service("x", 5)], "L40S", 1)
    with pytest.raises(lab.PlacementError):
        lab.plan_mig([lab.Service("too-big", 90)], "H100-80GB", 1)
