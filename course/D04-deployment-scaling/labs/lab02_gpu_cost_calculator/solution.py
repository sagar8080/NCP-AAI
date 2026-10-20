"""Lab 2 (solution) - GPU memory, sizing and cost calculator for an agent workload.

Answers the sizing questions the exam asks in words, with arithmetic:

1. How much GPU memory do the weights need at FP16 / FP8 / INT4 / NVFP4?
2. How much KV cache does one token cost, and how many concurrent sequences fit?
3. What is the smallest tensor-parallel GPU count that serves a target concurrency?
4. How many tokens does ONE agent task burn when the loop re-sends its growing context?
5. Self-host vs API: at what monthly task volume do they break even?

All prices are INPUTS you supply (the demo uses clearly hypothetical numbers). Nothing here is a
vendor quote. Architecture numbers for the presets are the published model configs.
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass

GB = 1e9   # decimal GB, as GPU spec sheets use (an "80 GB" GPU)


# --------------------------------------------------------------------------- model + precision
@dataclass(frozen=True)
class ModelSpec:
    name: str
    params_b: float           # parameters in billions
    n_layers: int
    n_kv_heads: int           # GQA: KV heads, not attention heads
    head_dim: int


# Published architecture configs (config.json on Hugging Face).
LLAMA_3_1_8B = ModelSpec("llama-3.1-8b", 8.03, 32, 8, 128)
LLAMA_3_1_70B = ModelSpec("llama-3.1-70b", 70.6, 80, 8, 128)

# Bytes per weight element, including per-block scale overhead where the format has one:
#   int4_awq: 4-bit weights + one FP16 scale per group of 128  -> 0.5 + 2/128
#   nvfp4:    4-bit E2M1 values + one FP8 (E4M3) scale per 16  -> 0.5 + 1/16  (+ a per-tensor FP32, negligible)
BYTES_PER_PARAM: dict[str, float] = {
    "fp32": 4.0,
    "bf16": 2.0,
    "fp16": 2.0,
    "fp8": 1.0,
    "int8": 1.0,
    "int4_awq": 0.5 + 2 / 128,
    "nvfp4": 0.5 + 1 / 16,
}


def weights_gb(model: ModelSpec, precision: str) -> float:
    """Weight memory in GB = params x bytes/param."""
    return model.params_b * 1e9 * BYTES_PER_PARAM[precision] / GB


def kv_bytes_per_token(model: ModelSpec, kv_precision: str = "fp16") -> int:
    """K and V, for every layer, for every KV head: 2 x layers x kv_heads x head_dim x bytes."""
    return int(2 * model.n_layers * model.n_kv_heads * model.head_dim * BYTES_PER_PARAM[kv_precision])


# --------------------------------------------------------------------------- capacity
@dataclass(frozen=True)
class GPU:
    name: str
    mem_gb: float


def max_concurrent_sequences(model: ModelSpec, precision: str, gpu: GPU, n_gpus: int,
                             tokens_per_seq: int, kv_precision: str = "fp16",
                             usable_frac: float = 0.9, overhead_gb_per_gpu: float = 2.0) -> int:
    """How many sequences of `tokens_per_seq` (prompt + output) fit in the KV budget.

    budget = n_gpus x (mem x usable_frac - overhead) - weights. Tensor parallelism shards both the
    weights and the KV cache across the n_gpus, so the pool is simply summed. Returns 0 if the
    weights alone do not fit.
    """
    budget_gb = n_gpus * (gpu.mem_gb * usable_frac - overhead_gb_per_gpu) - weights_gb(model, precision)
    if budget_gb <= 0:
        return 0
    per_seq_bytes = kv_bytes_per_token(model, kv_precision) * tokens_per_seq
    return int(budget_gb * GB // per_seq_bytes)


def min_tensor_parallel(model: ModelSpec, precision: str, gpu: GPU, tokens_per_seq: int,
                        target_concurrency: int, kv_precision: str = "fp16",
                        choices: tuple[int, ...] = (1, 2, 4, 8)) -> int | None:
    """Smallest TP size (powers of two, as engines require) meeting the concurrency target."""
    for tp in choices:
        if max_concurrent_sequences(model, precision, gpu, tp, tokens_per_seq,
                                    kv_precision) >= target_concurrency:
            return tp
    return None


# --------------------------------------------------------------------------- agent token math
@dataclass(frozen=True)
class AgentTaskShape:
    steps: int                   # LLM calls per task (ReAct iterations)
    system_tokens: int           # system prompt + tool schemas, re-sent every call
    user_tokens: int             # the task itself
    output_per_step: int         # thought + tool call
    observation_per_step: int    # tool result appended to the context


def task_tokens(shape: AgentTaskShape) -> dict[str, int]:
    """Tokens for ONE task when each step re-sends the whole growing transcript.

    Step i (0-based) input = system + user + i x (output + observation).
    Total input therefore grows ~quadratically with steps; output grows linearly.
    `cacheable_input` = the part repeated from the previous call (prefix-cache / cached-input
    discount candidates): the system prompt plus everything already in the transcript.
    """
    per_turn = shape.output_per_step + shape.observation_per_step
    inputs = [shape.system_tokens + shape.user_tokens + i * per_turn for i in range(shape.steps)]
    total_in = sum(inputs)
    fresh = shape.user_tokens + shape.system_tokens + (shape.steps - 1) * shape.observation_per_step
    return {
        "input": total_in,
        "output": shape.steps * shape.output_per_step,
        "cacheable_input": total_in - fresh,
        "last_call_context": inputs[-1] + shape.output_per_step,
    }


# --------------------------------------------------------------------------- cost
@dataclass(frozen=True)
class ApiPrice:
    usd_per_m_input: float
    usd_per_m_output: float
    cached_input_discount: float = 0.0     # 0.5 => cached input billed at half price


def api_cost_per_task(tokens: dict[str, int], price: ApiPrice, use_cache: bool = False) -> float:
    cached = tokens["cacheable_input"] if use_cache else 0
    uncached = tokens["input"] - cached
    return (uncached * price.usd_per_m_input
            + cached * price.usd_per_m_input * (1 - price.cached_input_discount)
            + tokens["output"] * price.usd_per_m_output) / 1e6


def self_host_monthly_usd(gpu_hour_usd: float, gpus_per_replica: int, replicas: int,
                          hours: float = 730.0, fixed_monthly_usd: float = 0.0) -> float:
    """GPUs are paid for whether busy or idle; fixed covers ops/on-call/storage/licences."""
    return gpu_hour_usd * gpus_per_replica * replicas * hours + fixed_monthly_usd


def self_host_capacity_tasks(throughput_tok_s_per_replica: float, replicas: int,
                             tokens_per_task: int, utilization: float = 0.6,
                             hours: float = 730.0) -> int:
    """Tasks/month the fleet can serve at a realistic average utilisation (traffic is not flat)."""
    return int(throughput_tok_s_per_replica * replicas * utilization * hours * 3600 // tokens_per_task)


def break_even_tasks(monthly_self_host_usd: float, api_usd_per_task: float) -> float:
    """Monthly task volume above which self-hosting is cheaper (ignoring capacity limits)."""
    return monthly_self_host_usd / api_usd_per_task


def replicas_needed(tasks_per_month: int, throughput_tok_s_per_replica: float,
                    tokens_per_task: int, utilization: float = 0.6, min_replicas: int = 1) -> int:
    """Replicas to serve the volume; at least min_replicas (e.g. 2 for availability)."""
    per_replica = self_host_capacity_tasks(throughput_tok_s_per_replica, 1, tokens_per_task,
                                           utilization)
    return max(min_replicas, math.ceil(tasks_per_month / per_replica))


def compare(tasks_per_month: int, api_usd_per_task: float, gpu_hour_usd: float,
            gpus_per_replica: int, throughput_tok_s_per_replica: float, tokens_per_task: int,
            utilization: float = 0.6, fixed_monthly_usd: float = 0.0,
            min_replicas: int = 1) -> dict[str, float | str]:
    """Self-host cost is a STEP function of volume (whole replicas); API cost is linear."""
    reps = replicas_needed(tasks_per_month, throughput_tok_s_per_replica, tokens_per_task,
                           utilization, min_replicas)
    self_usd = self_host_monthly_usd(gpu_hour_usd, gpus_per_replica, reps,
                                     fixed_monthly_usd=fixed_monthly_usd)
    api_usd = tasks_per_month * api_usd_per_task
    return {"replicas": reps, "self_host_usd": self_usd, "api_usd": api_usd,
            "winner": "self-host" if self_usd < api_usd else "api"}


# --------------------------------------------------------------------------- demo
if __name__ == "__main__":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
    gpu80 = GPU("80GB-class", 80.0)
    print("== weight memory (GB) ==")
    for m in (LLAMA_3_1_8B, LLAMA_3_1_70B):
        row = "  ".join(f"{p}={weights_gb(m, p):6.1f}" for p in ("bf16", "fp8", "int4_awq", "nvfp4"))
        print(f"{m.name:14s} {row}")
    for m in (LLAMA_3_1_8B, LLAMA_3_1_70B):
        print(f"KV/token {m.name}: {kv_bytes_per_token(m) / 1024:.0f} KiB fp16, "
              f"{kv_bytes_per_token(m, 'fp8') / 1024:.0f} KiB fp8")

    print("\n== 70B, 8k-token sequences, target 32 concurrent ==")
    for p in ("bf16", "fp8", "nvfp4"):
        tp = min_tensor_parallel(LLAMA_3_1_70B, p, gpu80, 8192, 32)
        seqs = max_concurrent_sequences(LLAMA_3_1_70B, p, gpu80, tp or 8, 8192) if tp else 0
        print(f"{p:6s}: min TP = {tp}  (fits {seqs} seqs)")

    shape = AgentTaskShape(steps=8, system_tokens=2500, user_tokens=300,
                           output_per_step=150, observation_per_step=600)
    tk = task_tokens(shape)
    print(f"\n== one 8-step agent task == {tk}")
    for s in (2, 4, 8, 16):
        t = task_tokens(AgentTaskShape(s, 2500, 300, 150, 600))
        print(f"steps={s:2d}  input={t['input']:7d}  output={t['output']:5d}")

    # HYPOTHETICAL prices and throughput (6000 output+input tok/s per replica), for arithmetic only.
    price = ApiPrice(usd_per_m_input=0.60, usd_per_m_output=1.80, cached_input_discount=0.5)
    per_task = api_cost_per_task(tk, price)
    per_task_cached = api_cost_per_task(tk, price, use_cache=True)
    tpt = tk["input"] + tk["output"]
    monthly = self_host_monthly_usd(gpu_hour_usd=3.0, gpus_per_replica=2, replicas=2,
                                    fixed_monthly_usd=4000)
    print(f"\nAPI $/task={per_task:.4f} (with cached-input discount {per_task_cached:.4f})")
    print(f"2 replicas x 2 GPUs: ${monthly:,.0f}/month, capacity "
          f"{self_host_capacity_tasks(6000, 2, tpt):,} tasks/month, naive break-even "
          f"{break_even_tasks(monthly, per_task):,.0f} tasks/month")
    for vol in (50_000, 500_000, 2_000_000, 10_000_000):
        c = compare(vol, per_task, 3.0, 2, 6000, tpt, fixed_monthly_usd=4000, min_replicas=2)
        print(f"  {vol:>10,} tasks/month -> replicas={c['replicas']:3d} self=${c['self_host_usd']:>10,.0f} "
              f"api=${c['api_usd']:>10,.0f} -> {c['winner']}")
