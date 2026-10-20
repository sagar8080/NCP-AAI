"""STARTER - fill in the TODOs (see README Steps). Lab 1 (D7.1, D7.7, D7.11) - NIM deployment planner: profile selection + MIG placement.

Two decisions a platform engineer makes before a single token is served:

1. **Which NIM model profile runs on this hardware?**  A profile is a validated combination
   of inference engine (TensorRT-LLM / vLLM / SGLang), precision, tensor/pipeline parallelism,
   latency-vs-throughput tuning and LoRA support.  NIM auto-selects one at start-up; you can
   pin one with ``NIM_MODEL_PROFILE`` (by ID or by its human-readable description).
   The ranking implemented here follows the documented NIM for LLMs 1.x rules:
       optimized (GPU-specific TensorRT-LLM) profiles before generic ones, then
       engine tensorrt_llm > vllm > sglang, then precision int4_awq > fp8 > int8 > fp16 > bf16,
       then the highest TP, then latency before throughput.
   (NIM 2.x changed some details - backend follows the image variant, profiles carry a
   per-GPU memory estimate - always check the docs for the version you deploy.)

2. **How do several small NIMs share one GPU?**  With Multi-Instance GPU (MIG) a supported
   GPU (A100, A30, H100, H200, B200 ...) is split into hardware-isolated instances.  The
   planner picks the smallest MIG profile that fits each service and packs instances onto
   GPUs using a simplified slice budget (compute slices + memory slices).  Real placement has
   extra positional rules - confirm a plan with ``nvidia-smi mig -lgipp`` before applying it.

Everything is pure Python and offline; ``python solution.py`` prints a demo.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "profiles_manifest.json"

# Documented preference orders (NIM for LLMs 1.x "Model Profiles" page). Lower index = preferred.
ENGINE_ORDER = ["tensorrt_llm", "vllm", "sglang"]
PRECISION_ORDER = ["int4_awq", "fp8", "int8", "fp16", "bf16"]
BYTES_PER_PARAM = {"fp32": 4.0, "bf16": 2.0, "fp16": 2.0, "fp8": 1.0, "int8": 1.0,
                   "int4_awq": 0.5, "nvfp4": 0.5}


class ProfileError(RuntimeError):
    """Raised when no profile can run, or an explicitly pinned profile is unusable."""


class PlacementError(RuntimeError):
    """Raised when MIG placement is impossible on the given GPUs."""


# --------------------------------------------------------------------------- data model
@dataclass(frozen=True)
class GPUInventory:
    """GPUs visible to one NIM container (one node)."""
    name: str            # e.g. "NVIDIA H100 80GB HBM3" (what nvidia-smi reports)
    memory_gb: float     # per GPU
    count: int


@dataclass(frozen=True)
class Profile:
    id: str
    description: str
    engine: str
    precision: str
    tp: int
    pp: int
    gpu: str | None              # None => generic profile (not tied to a GPU model)
    optimization: str | None     # "latency" | "throughput" | None for generic profiles
    lora: bool
    min_gpu_mem_gb: float

    @property
    def optimized(self) -> bool:
        return self.gpu is not None

    @property
    def gpus_needed(self) -> int:
        return self.tp * self.pp


@dataclass
class Selection:
    profile: Profile
    replicas: int                # how many copies fit on the node (count // gpus_needed)
    reason: str


# --------------------------------------------------------------------------- TODO 1
def weights_gb(params_billion: float, precision: str) -> float:
    """Approximate GPU memory for the weights alone (no KV cache, no activations).

    params x bytes/param.  70B in bf16 -> 140 GB, in fp8 -> 70 GB.  KV cache comes on top
    and grows with context length x concurrency, which is why profiles need headroom.
    """
    # TODO 1: return params_billion x BYTES_PER_PARAM[precision]; ValueError for unknown precision
    raise NotImplementedError("TODO 1: return params_billion x BYTES_PER_PARAM[precision]; ValueError for unknown precision")


def load_manifest(path: Path | str = MANIFEST_PATH) -> list[Profile]:
    """Parse the lab manifest (tags modelled on `list-model-profiles` metadata)."""
    raw = json.loads(Path(path).read_text())
    out = []
    for p in raw["profiles"]:
        t = p["tags"]
        out.append(Profile(
            id=p["id"], description=p["description"], engine=t["llm_engine"],
            precision=t["precision"], tp=int(t["tp"]), pp=int(t.get("pp", 1)),
            gpu=t.get("gpu"), optimization=t.get("profile"), lora=bool(t.get("feat_lora", False)),
            min_gpu_mem_gb=float(p["min_gpu_mem_gb"])))
    return out


# --------------------------------------------------------------------------- TODO 2
def is_compatible(profile: Profile, inv: GPUInventory) -> bool:
    """Can this profile run on this node?

    * enough GPUs for TP x PP,
    * enough memory per GPU,
    * optimized profiles additionally need the GPU model they were built for
      (a TensorRT-LLM engine built for H100 does not run on L40S).
    """
    # TODO 2a: check GPU count (tp x pp), memory per GPU, and GPU model for optimized profiles
    raise NotImplementedError("TODO 2a: check GPU count (tp x pp), memory per GPU, and GPU model for optimized profiles")


def rank_key(profile: Profile) -> tuple:
    """Sort key: smaller is better. Mirrors the documented automatic-selection order."""
    # TODO 2b: return a sort key - optimized first, engine order, precision order, highest TP, latency before throughput
    raise NotImplementedError("TODO 2b: return a sort key - optimized first, engine order, precision order, highest TP, latency before throughput")


def compatible_profiles(profiles: Iterable[Profile], inv: GPUInventory,
                        lora: bool = False) -> list[Profile]:
    """Compatible profiles, best first. LoRA profiles only when LoRA is requested."""
    ok = [p for p in profiles if is_compatible(p, inv) and p.lora == lora]
    return sorted(ok, key=rank_key)


# --------------------------------------------------------------------------- TODO 3
def select_profile(profiles: list[Profile], inv: GPUInventory, *,
                   env_profile: str | None = None, objective: str = "auto",
                   lora: bool = False) -> Selection:
    """Decide the profile NIM should run.

    env_profile  value of NIM_MODEL_PROFILE: a profile ID or description. None/"default" = auto.
    objective    "auto" (NIM's default ranking, which prefers latency and high TP) or
                 "throughput" (offline/batch: fewest GPUs per replica, most replicas).
    lora         serve LoRA adapters -> only profiles with LoRA support qualify.
    """
    # TODO 3: honour NIM_MODEL_PROFILE (id or description, default=auto), throughput objective, LoRA filter, generic fallback
    raise NotImplementedError("TODO 3: honour NIM_MODEL_PROFILE (id or description, default=auto), throughput objective, LoRA filter, generic fallback")


# --------------------------------------------------------------------------- TODO 4: MIG
@dataclass(frozen=True)
class MigProfile:
    name: str
    compute_slices: int
    memory_slices: int
    memory_gb: float


@dataclass(frozen=True)
class MigGPU:
    compute_slices: int
    memory_slices: int
    profiles: tuple[MigProfile, ...]


def _h(name, c, m, gb):
    return MigProfile(name, c, m, gb)


# Profile names and max counts from the NVIDIA MIG User Guide ("Supported MIG Profiles").
MIG_GPUS: dict[str, MigGPU] = {
    "H100-80GB": MigGPU(7, 8, (_h("1g.10gb", 1, 1, 10), _h("1g.20gb", 1, 2, 20), _h("2g.20gb", 2, 2, 20),
                              _h("3g.40gb", 3, 4, 40), _h("4g.40gb", 4, 4, 40), _h("7g.80gb", 7, 8, 80))),
    "A100-80GB": MigGPU(7, 8, (_h("1g.10gb", 1, 1, 10), _h("1g.20gb", 1, 2, 20), _h("2g.20gb", 2, 2, 20),
                              _h("3g.40gb", 3, 4, 40), _h("4g.40gb", 4, 4, 40), _h("7g.80gb", 7, 8, 80))),
    "A30-24GB": MigGPU(4, 4, (_h("1g.6gb", 1, 1, 6), _h("2g.12gb", 2, 2, 12), _h("4g.24gb", 4, 4, 24))),
}
NOT_MIG_CAPABLE = {"L40S", "L4", "A10", "T4"}


@dataclass(frozen=True)
class Service:
    name: str
    mem_gb: float                 # steady-state GPU memory incl. KV cache for its target load
    min_compute_slices: int = 1


@dataclass
class Placement:
    service: str
    gpu_index: int
    mig_profile: str


def smallest_fitting_profile(gpu: MigGPU, svc: Service, headroom: float = 0.1) -> MigProfile:
    """Smallest MIG profile (by memory, then compute) with mem >= need x (1+headroom)."""
    # TODO 4a: smallest MIG profile whose memory >= need x (1+headroom) and compute >= min
    raise NotImplementedError("TODO 4a: smallest MIG profile whose memory >= need x (1+headroom) and compute >= min")


def plan_mig(services: list[Service], gpu_model: str, num_gpus: int,
             headroom: float = 0.1) -> list[Placement]:
    """First-fit-decreasing packing of services into MIG instances across `num_gpus` GPUs."""
    # TODO 4b: reject non-MIG GPUs, size each service, first-fit-decreasing pack into slice budgets
    raise NotImplementedError("TODO 4b: reject non-MIG GPUs, size each service, first-fit-decreasing pack into slice budgets")


# --------------------------------------------------------------------------- demo
def _demo() -> None:
    profiles = load_manifest()
    print(f"weights: 8B bf16 = {weights_gb(8, 'bf16'):.0f} GB, 70B fp8 = {weights_gb(70, 'fp8'):.0f} GB\n")
    nodes = [GPUInventory("NVIDIA H100 80GB HBM3", 80, 2), GPUInventory("NVIDIA L40S", 48, 1),
             GPUInventory("NVIDIA A10G", 24, 1), GPUInventory("NVIDIA H100 80GB HBM3", 80, 8)]
    for inv in nodes:
        s = select_profile(profiles, inv)
        print(f"{inv.count}x {inv.name:<24} auto       -> {s.profile.description:<38} x{s.replicas}  ({s.reason})")
    inv8 = nodes[-1]
    s = select_profile(profiles, inv8, objective="throughput")
    print(f"{inv8.count}x {inv8.name:<24} throughput -> {s.profile.description:<38} x{s.replicas}  ({s.reason})")
    s = select_profile(profiles, nodes[0], lora=True)
    print(f"2x H100 with LoRA adapters        -> {s.profile.description}")
    try:
        select_profile(profiles, nodes[1], env_profile="tensorrt_llm-H100-fp8-tp2-latency")
    except ProfileError as e:
        print(f"\nPinned H100 profile on L40S -> ProfileError: {e}\n")

    services = [Service("embed-nim", 6), Service("rerank-nim", 5), Service("contentsafety-nim", 17),
                Service("topiccontrol-nim", 17), Service("jailbreak-nim", 3)]
    for p in plan_mig(services, "H100-80GB", 1):
        print(f"MIG  gpu{p.gpu_index}  {p.mig_profile:<8} <- {p.service}")
    try:
        plan_mig(services, "L40S", 1)
    except PlacementError as e:
        print(f"L40S -> PlacementError: {e}")


if __name__ == "__main__":
    _demo()
