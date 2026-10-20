"""Lab 3 (solution) - Autoscaling on the right signal, backpressure, and a model cascade.

Three pieces that together keep a bursty agent platform inside its latency SLO and budget:

Part A  HPA simulator. A fluid queue model of N NIM replicas behind a Service, scaled by the
        Kubernetes HPA formula  desired = ceil(current * metric / target)  with the default 10 %
        tolerance, a pod start-up delay (model load) and a scale-down stabilization window.
        Compare CPU utilisation (the default HPA metric) with queue depth per pod
        (NIM `num_requests_waiting`) and KV-cache utilisation (NIM `gpu_cache_usage_perc`).
Part B  Admission control. Per-tenant token buckets (limit tokens, not only requests) plus a
        bounded queue that sheds load with 429/503 + Retry-After instead of queueing forever.
Part C  Model cascade. Try a small model first; escalate to a large model when the small
        model's self-reported confidence is low or its output does not parse. Also a cheap
        rule-based router for comparison (route BEFORE calling any model).
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

Metric = Literal["cpu", "queue_depth", "kv_cache"]


# =========================================================================== Part A: HPA
@dataclass
class HPAConfig:
    metric: Metric = "queue_depth"
    target: float = 8.0                 # cpu: 0.7 (70 %); queue_depth: waiting req/pod; kv_cache: 0.7
    min_replicas: int = 1
    max_replicas: int = 10
    tolerance: float = 0.1              # Kubernetes default: skip scaling if |ratio - 1| <= 0.1
    scale_down_window_ticks: int = 20   # 20 x 15 s = 300 s, the Kubernetes default window
    startup_ticks: int = 8              # 8 x 15 s = 2 min to pull/load weights (less with a warm cache)
    extra: list[tuple[Metric, float]] = field(default_factory=list)  # more (metric, target) pairs

    def all_metrics(self) -> list[tuple[Metric, float]]:
        return [(self.metric, self.target), *self.extra]


@dataclass
class ClusterConfig:
    tick_s: float = 15.0                # HPA sync period default is 15 s
    replica_rps: float = 2.0            # requests/s one replica sustains at its concurrency limit
    slo_wait_s: float = 10.0            # max acceptable queueing delay before first token


@dataclass
class Tick:
    t: int
    arrival_rps: float
    ready: int
    spec_replicas: int
    queue: float
    metric_value: float
    wait_s: float


def hpa_desired(current: int, metric_value: float, target: float, tolerance: float = 0.1) -> int:
    """Kubernetes HPA core formula with tolerance (min/max clamping is done by the caller)."""
    if current <= 0:
        return 1
    ratio = metric_value / target
    if abs(ratio - 1.0) <= tolerance:
        return current
    return max(1, math.ceil(current * ratio))


def observe_metric(metric: Metric, queue: float, demand: float, capacity: float,
                   ready: int) -> float:
    """What each metric reads for one tick.

    cpu:         LLM serving is GPU-bound; the pod's CPU mostly tokenises and handles HTTP, so it
                 stays low and nearly flat whatever the load (this is the trap).
    queue_depth: requests waiting per ready pod (NIM exposes num_requests_waiting). Great
                 scale-UP trigger, but it reads ~0 whenever capacity is sufficient, so on its
                 own it recommends scaling in under steady load -> oscillation.
    kv_cache:    fraction of KV-cache blocks in use; tracks how full the running batch is.
    """
    ready = max(ready, 1)
    busy = min(1.0, demand / capacity) if capacity > 0 else 1.0
    if metric == "cpu":
        return 0.10 + 0.15 * busy
    if metric == "queue_depth":
        return queue / ready
    if metric == "kv_cache":
        return min(1.0, demand / capacity) if capacity > 0 else 1.0
    raise ValueError(metric)


def simulate_hpa(load_rps: list[float], hpa: HPAConfig, cluster: ClusterConfig | None = None,
                 initial_replicas: int | None = None) -> list[Tick]:
    cluster = cluster or ClusterConfig()
    spec = initial_replicas or hpa.min_replicas
    ready_at: list[int] = [0] * spec             # tick at which each pod becomes Ready
    history: deque[int] = deque(maxlen=hpa.scale_down_window_ticks)
    queue = 0.0
    out: list[Tick] = []
    for t, rps in enumerate(load_rps):
        ready = sum(1 for r in ready_at if r <= t)
        arrivals = rps * cluster.tick_s
        capacity = ready * cluster.replica_rps * cluster.tick_s
        demand = queue + arrivals
        served = min(demand, capacity)
        queue = demand - served
        wait = queue / (ready * cluster.replica_rps) if ready else float("inf")
        value = observe_metric(hpa.metric, queue, demand, capacity, ready)
        out.append(Tick(t, rps, ready, spec, queue, value, wait))

        # With several metrics the HPA computes a proposal per metric and takes the LARGEST.
        raw = max(hpa_desired(spec, observe_metric(m, queue, demand, capacity, ready), tgt,
                              hpa.tolerance) for m, tgt in hpa.all_metrics())
        raw = min(hpa.max_replicas, max(hpa.min_replicas, raw))
        history.append(raw)
        if raw > spec:                           # scale up immediately
            new = raw
        else:                                    # scale down only to the max recent recommendation
            new = min(spec, max(history))
        if new > spec:
            ready_at.extend([t + hpa.startup_ticks] * (new - spec))
        elif new < spec:
            ready_at = sorted(ready_at)[: new]
        spec = new
    return out


def slo_violations(ticks: list[Tick], cluster: ClusterConfig | None = None) -> int:
    cluster = cluster or ClusterConfig()
    return sum(1 for k in ticks if k.wait_s > cluster.slo_wait_s)


def replica_changes(ticks: list[Tick]) -> int:
    """How often spec.replicas changed: a flapping indicator (each scale-up is a cold start)."""
    return sum(1 for a, b in zip(ticks, ticks[1:]) if a.spec_replicas != b.spec_replicas)


def burst_profile(base: float = 1.5, peak: float = 12.0, warm: int = 10, burst: int = 40,
                  cool: int = 40) -> list[float]:
    return [base] * warm + [peak] * burst + [base] * cool


# =========================================================================== Part B: admission
class TokenBucket:
    """Refills `rate` units/s up to `capacity`. Units can be requests or (better) LLM tokens."""

    def __init__(self, rate: float, capacity: float, clock: Callable[[], float]):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.tokens = capacity
        self.last = clock()

    def _refill(self) -> None:
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def try_take(self, cost: float) -> tuple[bool, float]:
        """(allowed, retry_after_s). Never partially consumes."""
        self._refill()
        if cost <= self.tokens:
            self.tokens -= cost
            return True, 0.0
        if cost > self.capacity:
            return False, math.inf                   # can never fit: reject permanently
        return False, (cost - self.tokens) / self.rate


@dataclass
class Decision:
    accepted: bool
    status: int                    # 202 queued, 429 tenant over limit, 503 server saturated
    retry_after_s: float = 0.0
    reason: str = ""


@dataclass
class AdmissionController:
    """Per-tenant token-rate limit + global bounded queue (backpressure)."""
    max_queue: int
    tenant_tokens_per_s: float
    tenant_burst_tokens: float
    clock: Callable[[], float]
    drain_rps: float = 1.0                          # used to estimate Retry-After when full
    queue: deque = field(default_factory=deque)
    buckets: dict[str, TokenBucket] = field(default_factory=dict)

    def submit(self, tenant: str, est_tokens: int, payload: Any = None) -> Decision:
        bucket = self.buckets.setdefault(tenant, TokenBucket(
            self.tenant_tokens_per_s, self.tenant_burst_tokens, self.clock))
        if len(self.queue) >= self.max_queue:     # check global saturation first: don't burn quota
            return Decision(False, 503, 1.0 / self.drain_rps, "queue full")
        ok, retry = bucket.try_take(est_tokens)
        if not ok:
            return Decision(False, 429, retry, "tenant token rate exceeded")
        self.queue.append((tenant, est_tokens, payload))
        return Decision(True, 202)

    def pop(self) -> Any:
        return self.queue.popleft() if self.queue else None


# =========================================================================== Part C: routing
@dataclass
class Tier:
    name: str
    llm: Any                        # anything with .chat(messages) -> LLMReply
    usd_per_m_tokens: float         # blended price, input+output (hypothetical in the demo)


@dataclass
class CascadeResult:
    answer: str
    tier: str
    escalated: bool
    cost_usd: float
    trace: list[str]


CASCADE_SYSTEM = ('Answer the task. Reply ONLY with JSON: {"answer": <string>, '
                  '"confidence": <number 0..1>}.')


def parse_confident(text: str | None) -> tuple[str, float] | None:
    """Parse the small model's JSON. None if malformed (malformed output is a reason to escalate)."""
    try:
        obj = json.loads(text or "")
        return str(obj["answer"]), float(obj["confidence"])
    except (ValueError, KeyError, TypeError):
        return None


def _cost(reply: Any, tier: Tier) -> float:
    u = reply.usage or {}
    return (u.get("prompt_tokens", 0) + u.get("completion_tokens", 0)) * tier.usd_per_m_tokens / 1e6


def cascade(task: str, small: Tier, large: Tier, threshold: float = 0.7) -> CascadeResult:
    """Small first; escalate on low confidence or unparseable output. Costs of both calls count."""
    msgs = [{"role": "system", "content": CASCADE_SYSTEM}, {"role": "user", "content": task}]
    r1 = small.llm.chat(msgs)
    cost = _cost(r1, small)
    parsed = parse_confident(r1.content)
    if parsed is not None and parsed[1] >= threshold:
        return CascadeResult(parsed[0], small.name, False, cost, [f"{small.name}:{parsed[1]:.2f}"])
    why = "unparseable" if parsed is None else f"low confidence {parsed[1]:.2f}"
    r2 = large.llm.chat([{"role": "user", "content": task}])
    cost += _cost(r2, large)
    return CascadeResult(r2.content or "", large.name, True, cost,
                         [f"{small.name}:{why}", f"{large.name}:answered"])


HARD_HINTS = ("prove", "plan", "multi-step", "reconcile", "legal", "diagnose", "compare")


def route_by_rules(task: str, max_easy_words: int = 40) -> str:
    """Pre-routing with zero LLM calls: cheap, but only as good as its rules."""
    words = task.lower().split()
    if len(words) > max_easy_words or any(h in task.lower() for h in HARD_HINTS):
        return "large"
    return "small"


# =========================================================================== demo
if __name__ == "__main__":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
    from labs_common.llm import LLMReply, ScriptedLLM, get_llm, live_mode

    load = burst_profile()
    cl = ClusterConfig()
    print("== Part A: HPA on a 10-minute burst (1.5 -> 12 req/s) ==")
    combo = HPAConfig("queue_depth", 8.0, extra=[("kv_cache", 0.7)])
    for cfg in (HPAConfig("cpu", 0.7), HPAConfig("queue_depth", 8.0), HPAConfig("kv_cache", 0.7),
                combo, HPAConfig("queue_depth", 8.0, startup_ticks=2, extra=[("kv_cache", 0.7)])):
        ticks = simulate_hpa(load, cfg, cl)
        names = "+".join(m for m, _ in cfg.all_metrics())
        label = f"{names} (startup={cfg.startup_ticks * 15:.0f}s)"
        print(f"{label:36s} max ready={max(k.ready for k in ticks):2d}  "
              f"SLO-violating ticks={slo_violations(ticks, cl):3d}  "
              f"replica changes={replica_changes(ticks):2d}")
    steady = [12.0] * 120
    print("steady 12 req/s for 30 min:")
    for cfg in (HPAConfig("queue_depth", 8.0), combo):
        ticks = simulate_hpa(steady, cfg, cl)
        print(f"  {'+'.join(m for m, _ in cfg.all_metrics()):22s} replica changes="
              f"{replica_changes(ticks):2d} min replicas after warm-up="
              f"{min(k.spec_replicas for k in ticks[20:])}")

    print("\n== Part B: admission control ==")
    now = [0.0]
    ac = AdmissionController(max_queue=3, tenant_tokens_per_s=1000, tenant_burst_tokens=4000,
                             clock=lambda: now[0])
    for tenant, tok in [("a", 3000), ("a", 3000), ("b", 500), ("b", 500), ("c", 100), ("c", 100)]:
        d = ac.submit(tenant, tok)
        print(f"tenant={tenant} tokens={tok:5d} -> {d.status} retry_after={d.retry_after_s:.1f}s {d.reason}")

    print("\n== Part C: cascade ==")
    small = Tier("small-8b", ScriptedLLM([
        '{"answer": "Paris", "confidence": 0.95}',
        '{"answer": "maybe 42?", "confidence": 0.30}',
        "Sure! The answer is...",                     # not JSON -> escalate
    ], tokens_per_call=(120, 20)), usd_per_m_tokens=0.2)
    large = Tier("large-70b", ScriptedLLM(["(large) detailed answer", "(large) detailed answer"],
                                          tokens_per_call=(120, 200)), usd_per_m_tokens=1.0)
    for q in ["Capital of France?", "Reconcile these two ledgers", "Plan a 5-step migration"]:
        r = cascade(q, small, large)
        print(f"{q:32s} rule-router={route_by_rules(q):5s} cascade->{r.tier:9s} "
              f"${r.cost_usd:.6f} {r.trace}")

    if live_mode():
        print("\n== live cascade (same model as both tiers unless NIM_MODEL is changed) ==")
        llm = get_llm()
        r = cascade("What is 17 * 23?", Tier("small", llm, 0.2), Tier("large", llm, 1.0))
        print(r)
