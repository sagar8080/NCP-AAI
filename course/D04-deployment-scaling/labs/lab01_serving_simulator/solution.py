"""Lab 1 (solution) - LLM serving simulator: static vs continuous batching, prefix caching.

A tiny, deterministic, iteration-level model of an LLM inference engine (think TensorRT-LLM /
vLLM inside a NIM). It is not a performance predictor for real hardware; it reproduces the
*shape* of the trade-offs the exam asks about:

* TTFT  = queueing + prefill (grows with prompt length and with queueing under load)
* ITL   = time between output tokens (grows with how many sequences share each decode step)
* throughput (output tokens/s across all requests) grows with batch size until saturation
* static batching wastes decode slots on finished sequences and makes new arrivals wait
* continuous (in-flight) batching admits new requests at every iteration boundary
* prefix caching (KV cache reuse) skips prefill for a shared prompt prefix -> lower TTFT

Engine model (one "iteration" = one forward pass of the batch):
    iteration_ms = decode_base_ms
                 + decode_per_seq_ms * (#sequences in the decode batch)
                 + prefill_ms_per_token * (#prompt tokens prefilled this iteration)
A newly admitted request is prefilled in the iteration it joins; that iteration emits its
first token. Every later iteration emits one more token per running sequence.
"""
from __future__ import annotations

import math
import os
import random
import statistics
import sys
from dataclasses import dataclass, field
from typing import Literal

Policy = Literal["static", "continuous"]


# --------------------------------------------------------------------------- data types
@dataclass
class Request:
    rid: int
    arrival_ms: float
    prompt_tokens: int
    output_tokens: int
    prefix_id: str | None = None      # requests sharing a prefix_id share the first prefix_tokens
    prefix_tokens: int = 0            # e.g. the agent's system prompt + tool schemas


@dataclass
class ServerConfig:
    max_batch: int = 8                # concurrent sequences the engine runs (KV-cache bound)
    prefill_ms_per_token: float = 0.05
    decode_base_ms: float = 8.0       # fixed per-iteration cost (weights streamed from HBM once)
    decode_per_seq_ms: float = 0.6    # marginal cost of one more sequence in the batch


@dataclass
class RequestRecord:
    rid: int
    arrival_ms: float
    first_token_ms: float
    finish_ms: float
    output_tokens: int
    prefilled_tokens: int

    @property
    def ttft_ms(self) -> float:
        return self.first_token_ms - self.arrival_ms

    @property
    def e2e_ms(self) -> float:
        return self.finish_ms - self.arrival_ms

    @property
    def itl_ms(self) -> float:
        return inter_token_latency(self.e2e_ms, self.ttft_ms, self.output_tokens)


@dataclass
class SimResult:
    records: list[RequestRecord] = field(default_factory=list)
    makespan_ms: float = 0.0
    iterations: int = 0

    def summary(self) -> dict[str, float]:
        ttfts = [r.ttft_ms for r in self.records]
        itls = [r.itl_ms for r in self.records if r.output_tokens > 1]
        out_tokens = sum(r.output_tokens for r in self.records)
        span_s = self.makespan_ms / 1000.0 or 1e-9
        return {
            "requests": float(len(self.records)),
            "ttft_mean_ms": statistics.fmean(ttfts),
            "ttft_p50_ms": percentile(ttfts, 50),
            "ttft_p95_ms": percentile(ttfts, 95),
            "ttft_p99_ms": percentile(ttfts, 99),
            "itl_mean_ms": statistics.fmean(itls) if itls else 0.0,
            "e2e_p95_ms": percentile([r.e2e_ms for r in self.records], 95),
            "throughput_tok_s": out_tokens / span_s,
            "requests_per_s": len(self.records) / span_s,
            "prefilled_tokens": float(sum(r.prefilled_tokens for r in self.records)),
        }


# --------------------------------------------------------------------------- metric helpers
def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile (p in (0, 100]). p95 of 20 values is the 19th smallest."""
    if not values:
        raise ValueError("percentile of empty list")
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100.0 * len(ordered)))
    return ordered[rank - 1]


def inter_token_latency(e2e_ms: float, ttft_ms: float, output_tokens: int) -> float:
    """ITL as benchmarking tools define it: decode time / (output_tokens - 1). Excludes TTFT."""
    if output_tokens <= 1:
        return 0.0
    return (e2e_ms - ttft_ms) / (output_tokens - 1)


# --------------------------------------------------------------------------- engine pieces
class PrefixCache:
    """Unbounded toy KV-cache reuse: the first request with a prefix_id pays for it; later ones don't."""

    def __init__(self, enabled: bool):
        self.enabled = enabled
        self._seen: set[str] = set()

    def tokens_to_prefill(self, req: Request) -> int:
        if self.enabled and req.prefix_id is not None and req.prefix_id in self._seen:
            return req.prompt_tokens - min(req.prefix_tokens, req.prompt_tokens)
        if self.enabled and req.prefix_id is not None:
            self._seen.add(req.prefix_id)
        return req.prompt_tokens


def iteration_ms(cfg: ServerConfig, decode_seqs: int, prefill_tokens: int) -> float:
    """Cost of one forward pass over the batch (see module docstring)."""
    return (cfg.decode_base_ms
            + cfg.decode_per_seq_ms * decode_seqs
            + cfg.prefill_ms_per_token * prefill_tokens)


def admit(waiting: list[Request], running_count: int, cfg: ServerConfig,
          policy: Policy) -> list[Request]:
    """Pop and return the requests that join the batch at this iteration boundary.

    continuous: fill every free slot now (in-flight batching).
    static:     only when the previous batch has fully drained, take up to max_batch.
    """
    if policy == "continuous":
        free = cfg.max_batch - running_count
    elif policy == "static":
        free = cfg.max_batch if running_count == 0 else 0
    else:
        raise ValueError(policy)
    taken = waiting[:max(0, free)]
    del waiting[:len(taken)]
    return taken


# --------------------------------------------------------------------------- simulator
@dataclass
class _Seq:
    req: Request
    prefilled: int
    generated: int = 0
    first_token_ms: float = 0.0


def simulate(requests: list[Request], cfg: ServerConfig, policy: Policy = "continuous",
             prefix_cache: bool = False) -> SimResult:
    pending = sorted(requests, key=lambda r: (r.arrival_ms, r.rid))
    waiting: list[Request] = []
    running: list[_Seq] = []
    static_batch_size = 0          # static batching pays decode cost for the whole original batch
    cache = PrefixCache(prefix_cache)
    result = SimResult()
    t = 0.0
    i = 0
    while i < len(pending) or waiting or running:
        while i < len(pending) and pending[i].arrival_ms <= t:
            waiting.append(pending[i]); i += 1
        if not waiting and not running:
            t = pending[i].arrival_ms       # idle: jump to next arrival
            continue

        new = admit(waiting, len(running), cfg, policy)
        new_seqs = [_Seq(r, cache.tokens_to_prefill(r)) for r in new]
        if policy == "static" and new_seqs:
            static_batch_size = len(new_seqs)
        decoding = [s for s in running]
        decode_width = static_batch_size if policy == "static" else len(decoding)
        dur = iteration_ms(cfg, decode_width if decoding else 0,
                           sum(s.prefilled for s in new_seqs))
        t += dur
        result.iterations += 1

        for s in decoding:
            s.generated += 1
        for s in new_seqs:
            s.generated = 1
            s.first_token_ms = t
        running.extend(new_seqs)

        still: list[_Seq] = []
        for s in running:
            if s.generated >= s.req.output_tokens:
                result.records.append(RequestRecord(
                    s.req.rid, s.req.arrival_ms, s.first_token_ms, t,
                    s.req.output_tokens, s.prefilled))
            else:
                still.append(s)
        running = still
    result.makespan_ms = t - (pending[0].arrival_ms if pending else 0.0)
    result.records.sort(key=lambda r: r.rid)
    return result


# --------------------------------------------------------------------------- workloads
def make_workload(n: int = 60, rate_per_s: float = 8.0, seed: int = 7,
                  prompt_tokens: tuple[int, int] = (1200, 2000),
                  output_tokens: tuple[int, int] = (20, 200),
                  shared_prefix_tokens: int = 1000, shared: bool = True) -> list[Request]:
    """Poisson arrivals; highly variable output lengths (the case that hurts static batching).

    shared=True models an agent: every call starts with the same system prompt + tool schemas.
    """
    rng = random.Random(seed)
    t = 0.0
    out = []
    for rid in range(n):
        t += rng.expovariate(rate_per_s) * 1000.0
        out.append(Request(
            rid=rid, arrival_ms=t,
            prompt_tokens=rng.randint(*prompt_tokens),
            output_tokens=rng.randint(*output_tokens),
            prefix_id="agent-v1" if shared else f"user-{rid}",
            prefix_tokens=shared_prefix_tokens))
    return out


def sweep_concurrency(requests: list[Request], batch_sizes: list[int],
                      base: ServerConfig | None = None) -> list[dict[str, float]]:
    """Throughput/latency curve: the knee is where you set max concurrency per replica."""
    base = base or ServerConfig()
    rows = []
    for b in batch_sizes:
        cfg = ServerConfig(b, base.prefill_ms_per_token, base.decode_base_ms, base.decode_per_seq_ms)
        s = simulate(requests, cfg, "continuous", prefix_cache=True).summary()
        rows.append({"max_batch": float(b), **s})
    return rows


# --------------------------------------------------------------------------- live mode
def measure_live(prompt: str = "Explain continuous batching in two sentences.", runs: int = 3) -> None:
    """Measure real TTFT / ITL against a NIM with streaming (needs NVIDIA_API_KEY or NIM_BASE_URL)."""
    import time
    from openai import OpenAI  # lazy: only live mode needs it
    from labs_common.llm import DEFAULT_BASE_URL, DEFAULT_CHAT_MODEL
    client = OpenAI(base_url=os.getenv("NIM_BASE_URL", DEFAULT_BASE_URL),
                    api_key=os.getenv("NVIDIA_API_KEY") or "not-needed-for-local-nim")
    model = os.getenv("NIM_MODEL", DEFAULT_CHAT_MODEL)
    for k in range(runs):
        t0 = time.perf_counter(); first = None; chunks = 0
        stream = client.chat.completions.create(
            model=model, messages=[{"role": "user", "content": prompt}],
            max_tokens=128, temperature=0.0, stream=True)
        for ch in stream:
            if ch.choices and ch.choices[0].delta.content:
                chunks += 1
                if first is None:
                    first = time.perf_counter()
        end = time.perf_counter()
        ttft = (first or end) - t0
        itl = (end - (first or end)) / max(1, chunks - 1)
        print(f"run {k}: TTFT={ttft*1000:.0f} ms  ITL~{itl*1000:.1f} ms/chunk  chunks={chunks}")


# --------------------------------------------------------------------------- demo
def _fmt(s: dict[str, float]) -> str:
    return (f"TTFT p50={s['ttft_p50_ms']:7.0f} p95={s['ttft_p95_ms']:7.0f} ms | "
            f"ITL={s['itl_mean_ms']:5.1f} ms | thr={s['throughput_tok_s']:6.0f} tok/s")


if __name__ == "__main__":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
    wl = make_workload()
    cfg = ServerConfig(max_batch=8)
    print("== policy comparison (60 req, 8 req/s, shared 1000-token agent prefix) ==")
    for pol in ("static", "continuous"):
        for pc in (False, True):
            print(f"{pol:10s} prefix_cache={str(pc):5s} {_fmt(simulate(wl, cfg, pol, pc).summary())}")
    print("\n== concurrency sweep (continuous + prefix cache) ==")
    for row in sweep_concurrency(wl, [1, 2, 4, 8, 16, 32]):
        print(f"max_batch={int(row['max_batch']):3d}  {_fmt(row)}")
    from labs_common.llm import live_mode
    if live_mode():
        print("\n== live NIM measurement ==")
        measure_live()
