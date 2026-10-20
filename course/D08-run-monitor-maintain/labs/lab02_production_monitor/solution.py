"""Lab 2 · Production monitor with alerts, kill switch and rollback (reference solution).

Turns a stream of per-run records (what you would aggregate from traces) into:

1. the agent KPIs: task success, tool-error rate, steps/tokens/cost per task, p95 latency
2. a runtime loop/budget guard (stop a runaway *during* the run)
3. a robust cost-anomaly detector (median/MAD modified z-score)
4. input drift via the Population Stability Index over the topic mix
5. failure triage: infra vs dependency (upstream API/schema change) vs model
6. SLO multi-window burn-rate alerting (page vs ticket)
7. automated first response: kill switch / feature flags / version rollback, with an audit log

Everything is deterministic and offline. Run: PYTHONPATH=../../.. python solution.py
"""
from __future__ import annotations

import math
import re
import statistics
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

from labs_common.llm import get_llm, live_mode


# --------------------------------------------------------------------------- records & metrics
@dataclass
class RunRecord:
    """One agent task, rolled up from its trace."""
    run_id: str
    success: bool
    steps: int
    input_tokens: int
    output_tokens: int
    tool_calls: int
    tool_errors: int
    latency_s: float
    topic: str = "other"
    versions: dict[str, str] = field(default_factory=dict)   # {"prompt": "v7", "model": "...", "tool:crm": "2"}
    failure: str | None = None       # error signature of the first fault, e.g. "HTTP 503", "ValidationError"
    failed_tool: str | None = None   # which tool the failure came from, if any


@dataclass
class Pricing:
    """Illustrative prices per 1M tokens (plug in your own contract / GPU-hour model)."""
    input_per_1m: float = 0.50
    output_per_1m: float = 1.50

    def cost(self, r: RunRecord) -> float:
        return r.input_tokens / 1e6 * self.input_per_1m + r.output_tokens / 1e6 * self.output_per_1m


def percentile(values: Sequence[float], q: float) -> float:
    """Nearest-rank percentile (q in 0..100). Deterministic and exact on small windows."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(ordered)))
    return float(ordered[rank - 1])


@dataclass
class Metrics:
    runs: int
    task_success_rate: float
    tool_error_rate: float          # failed tool calls / tool calls  (NOT / runs)
    steps_per_task: float
    tokens_per_task: float
    cost_per_task: float
    cost_per_successful_task: float  # the number finance actually cares about
    p50_latency_s: float
    p95_latency_s: float


def compute_metrics(runs: Sequence[RunRecord], pricing: Pricing | None = None) -> Metrics:
    """TODO 1: aggregate the core agent KPIs over a window of runs."""
    pricing = pricing or Pricing()
    n = len(runs)
    if n == 0:
        return Metrics(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    successes = sum(r.success for r in runs)
    tool_calls = sum(r.tool_calls for r in runs)
    total_cost = sum(pricing.cost(r) for r in runs)
    latencies = [r.latency_s for r in runs]
    return Metrics(
        runs=n,
        task_success_rate=successes / n,
        tool_error_rate=(sum(r.tool_errors for r in runs) / tool_calls) if tool_calls else 0.0,
        steps_per_task=sum(r.steps for r in runs) / n,
        tokens_per_task=sum(r.input_tokens + r.output_tokens for r in runs) / n,
        cost_per_task=total_cost / n,
        cost_per_successful_task=(total_cost / successes) if successes else math.inf,
        p50_latency_s=percentile(latencies, 50),
        p95_latency_s=percentile(latencies, 95),
    )


# --------------------------------------------------------------------------- runtime guard
class LoopGuard:
    """In-loop circuit breaker: call ``check`` before every tool call.

    Returns a halt reason (``max_steps`` | ``token_budget`` | ``repeated_call``) or None.
    Monitoring *after* the fact finds runaways; this guard *stops* them. You need both.
    """

    def __init__(self, max_steps: int = 12, max_tokens: int = 40_000,
                 repeat_limit: int = 3, window: int = 6) -> None:
        self.max_steps, self.max_tokens = max_steps, max_tokens
        self.repeat_limit, self.window = repeat_limit, window
        self.steps = 0
        self.recent: deque[str] = deque(maxlen=window)

    def check(self, tool_name: str, arguments: Mapping[str, object], tokens_used: int) -> str | None:
        """TODO 2: count the step, then test step budget, token budget, and repeats in the window."""
        self.steps += 1
        if self.steps > self.max_steps:
            return "max_steps"
        if tokens_used > self.max_tokens:
            return "token_budget"
        sig = tool_name + "|" + repr(sorted(arguments.items()))
        self.recent.append(sig)
        if Counter(self.recent)[sig] >= self.repeat_limit:
            return "repeated_call"
        return None


# --------------------------------------------------------------------------- anomaly & drift
def modified_z(history: Sequence[float], value: float) -> float:
    """Iglewicz-Hoaglin modified z-score: 0.6745 * (x - median) / MAD.

    Median/MAD are robust: one past spike in the history does not inflate the baseline
    the way it inflates mean/stddev.
    """
    med = statistics.median(history)
    mad = statistics.median(abs(h - med) for h in history)
    if mad == 0:
        mad = max(1e-9, 0.01 * abs(med))  # flat history: treat 1% of the median as the scale
    return 0.6745 * (value - med) / mad


def is_cost_anomaly(history: Sequence[float], value: float, *, threshold: float = 3.5,
                    min_history: int = 10) -> bool:
    """TODO 3: flag an upward cost-per-task anomaly (needs enough history to judge)."""
    if len(history) < min_history:
        return False
    return modified_z(history, value) > threshold


def psi(baseline: Mapping[str, int] | Iterable[str], current: Mapping[str, int] | Iterable[str],
        eps: float = 1e-4) -> float:
    """TODO 4: Population Stability Index over categorical bins.

    PSI = sum_i (a_i - e_i) * ln(a_i / e_i) over the union of categories, with
    proportions clipped at ``eps`` so an unseen category does not divide by zero.
    """
    b = baseline if isinstance(baseline, Mapping) else Counter(baseline)
    c = current if isinstance(current, Mapping) else Counter(current)
    nb, nc = sum(b.values()), sum(c.values())
    if nb == 0 or nc == 0:
        return 0.0
    total = 0.0
    for cat in set(b) | set(c):
        e = max(b.get(cat, 0) / nb, eps)
        a = max(c.get(cat, 0) / nc, eps)
        total += (a - e) * math.log(a / e)
    return total


def drift_status(value: float) -> str:
    """Common rule of thumb (credit-risk heritage, not a standard): <0.1 stable,
    0.1-0.25 moderate, >0.25 significant. Calibrate on your own traffic."""
    return "stable" if value < 0.1 else ("moderate" if value <= 0.25 else "significant")


# --------------------------------------------------------------------------- triage
_INFRA = re.compile(r"(?i)\b(timeout|timed out|http 5\d\d|50[234]|connection (reset|refused)|"
                    r"out of memory|oom|cuda|http 429|rate limit|unavailable)\b")
_DEPENDENCY = re.compile(r"(?i)\b(http 4(00|04|09|10|22)|validationerror|schema|unexpected field|"
                         r"missing field|keyerror|deprecated|unknown parameter)\b")


def classify_failure(signature: str | None) -> str:
    """TODO 5: infra | dependency | model | none.

    * infra      - the platform could not serve (timeouts, 5xx, 429, OOM): page infra, do NOT roll back the prompt
    * dependency - an upstream tool/API answered but the contract broke (4xx, schema/validation): disable or
                   pin the tool, fix the adapter
    * model      - everything responded, the agent was wrong (bad answer, wrong tool, parse error): quality
                   regression, candidate for rollback of prompt/model
    Order matters: a "timeout" containing the word schema is still infra.
    """
    if not signature:
        return "none"
    if _INFRA.search(signature):
        return "infra"
    if _DEPENDENCY.search(signature):
        return "dependency"
    return "model"


def burn_rate(bad: int, total: int, slo_target: float) -> float:
    """How fast the error budget is being spent: observed error ratio / allowed error ratio."""
    if total == 0:
        return 0.0
    return (bad / total) / (1.0 - slo_target)


def burn_rate_alert(long_window: Sequence[RunRecord], short_window: Sequence[RunRecord], *,
                    slo_target: float, threshold: float = 14.4) -> bool:
    """TODO 6: multi-window burn-rate alert (Google SRE workbook pattern).

    Fire only if BOTH the long window (e.g. 1 h) and the short window (e.g. 5 min) burn faster
    than ``threshold``: the long window proves it is significant, the short one proves it is
    still happening (so the page resolves quickly after a fix).
    """
    def br(runs: Sequence[RunRecord]) -> float:
        return burn_rate(sum(not r.success for r in runs), len(runs), slo_target)
    return br(long_window) >= threshold and br(short_window) >= threshold


# --------------------------------------------------------------------------- alerts
@dataclass
class Alert:
    name: str
    severity: str        # page | ticket
    category: str        # infra | dependency | model | cost | drift | loop
    detail: str


def dominant_failure_class(runs: Sequence[RunRecord]) -> str:
    classes = Counter(classify_failure(r.failure) for r in runs if not r.success)
    classes.pop("none", None)
    return classes.most_common(1)[0][0] if classes else "model"


class Monitor:
    def __init__(self, *, slo_target: float, baseline_topics: Mapping[str, int],
                 cost_history: Sequence[float], pricing: Pricing | None = None,
                 tool_error_threshold: float = 0.10, runaway_steps: int = 12) -> None:
        self.slo_target = slo_target
        self.baseline_topics = dict(baseline_topics)
        self.cost_history = list(cost_history)
        self.pricing = pricing or Pricing()
        self.tool_error_threshold = tool_error_threshold
        self.runaway_steps = runaway_steps

    def evaluate(self, long_window: Sequence[RunRecord], short_window: Sequence[RunRecord]) -> list[Alert]:
        """TODO 7: produce alerts. Pages are for user-visible, urgent, actionable conditions;
        drift is a ticket (investigate, re-baseline, extend the eval set), not a 3 a.m. page."""
        alerts: list[Alert] = []
        if burn_rate_alert(long_window, short_window, slo_target=self.slo_target):
            cat = dominant_failure_class(short_window)
            alerts.append(Alert("task_success_slo_burn", "page", cat,
                                f"task-success SLO {self.slo_target:.0%} burning fast; failures mostly {cat}"))
        m = compute_metrics(short_window, self.pricing)
        if m.tool_error_rate > self.tool_error_threshold:
            tool_failures = [r for r in short_window if r.failed_tool]
            cat = dominant_failure_class(tool_failures) if tool_failures else "dependency"
            alerts.append(Alert("tool_error_rate", "page", cat, f"tool error rate {m.tool_error_rate:.0%}"))
        runaway = [r.run_id for r in short_window if r.steps >= self.runaway_steps]
        if runaway:
            alerts.append(Alert("runaway_loop", "page", "loop", f"runs hit step limit: {runaway}"))
        if is_cost_anomaly(self.cost_history, m.cost_per_task):
            alerts.append(Alert("cost_anomaly", "page", "cost",
                                f"cost/task {m.cost_per_task:.5f} vs median {statistics.median(self.cost_history):.5f}"))
        value = psi(self.baseline_topics, Counter(r.topic for r in long_window))
        if drift_status(value) != "stable":
            alerts.append(Alert("input_drift", "ticket", "drift", f"topic PSI {value:.3f} ({drift_status(value)})"))
        return alerts


# --------------------------------------------------------------------------- flags, rollback, response
class FlagStore:
    """Feature flags + pinned version history per component, with an audit log.

    In production this is a flag service / config store read at request time, so a flip
    takes effect without a redeploy. That is what makes it a *kill switch*.
    """

    def __init__(self, flags: Mapping[str, bool], versions: Mapping[str, Sequence[str]]) -> None:
        self.flags = dict(flags)
        self.history = {k: list(v) for k, v in versions.items()}   # last element = active
        self.audit: list[tuple[str, str, str]] = []

    def is_enabled(self, name: str) -> bool:
        return self.flags.get(name, False)

    def set(self, name: str, value: bool, reason: str) -> None:
        self.flags[name] = value
        self.audit.append(("flag", f"{name}={value}", reason))

    def active(self, component: str) -> str:
        return self.history[component][-1]

    def deploy(self, component: str, version: str, reason: str = "release") -> None:
        self.history.setdefault(component, []).append(version)
        self.audit.append(("deploy", f"{component}@{version}", reason))

    def rollback(self, component: str, reason: str) -> str:
        """TODO 8: re-activate the previous version (keep the bad one in the audit trail)."""
        hist = self.history.get(component, [])
        if len(hist) < 2:
            raise RuntimeError(f"no previous version of {component} to roll back to")
        bad = hist.pop()
        self.audit.append(("rollback", f"{component}: {bad} -> {hist[-1]}", reason))
        return hist[-1]


def find_regressing_component(runs: Sequence[RunRecord], flags: FlagStore, *,
                              margin: float = 0.2, min_runs: int = 5) -> str | None:
    """Which versioned component (prompt/model/tool) is newly worse? Compare the failure rate of
    the ACTIVE version with the previous version inside the same window (the canary view)."""
    for component in flags.history:
        if len(flags.history[component]) < 2:
            continue
        active, previous = flags.history[component][-1], flags.history[component][-2]
        by_version: dict[str, list[bool]] = defaultdict(list)
        for r in runs:
            if component in r.versions:
                by_version[r.versions[component]].append(r.success)
        new, old = by_version.get(active, []), by_version.get(previous, [])
        if len(new) >= min_runs and len(old) >= min_runs:
            fail_new = 1 - sum(new) / len(new)
            fail_old = 1 - sum(old) / len(old)
            if fail_new - fail_old >= margin:
                return component
    return None


def respond(alerts: Sequence[Alert], flags: FlagStore, runs: Sequence[RunRecord]) -> list[str]:
    """TODO 9: first automated response. Mitigate first, diagnose later.

    * loop / cost pages  -> kill switch: turn off autonomous tool use (degrade to answer-only / human handoff)
    * model-class SLO page and a component whose new version regressed -> roll that component back
    * dependency page    -> disable the failing tool's flag (the agent should then route around it)
    * infra page         -> page the platform on-call; never "fix" infra by rolling back a prompt
    * tickets            -> open a ticket, no automated change
    """
    actions: list[str] = []
    for a in alerts:
        if a.severity == "ticket":
            actions.append(f"ticket:{a.name}")
        elif a.category in ("loop", "cost"):
            if flags.is_enabled("autonomous_tools"):
                flags.set("autonomous_tools", False, f"kill switch: {a.name}")
                actions.append("kill_switch:autonomous_tools")
        elif a.category == "infra":
            actions.append("page:infra-oncall")
        elif a.category == "dependency":
            tools = Counter(r.failed_tool for r in runs if r.failed_tool)
            if tools:
                tool = tools.most_common(1)[0][0]
                if flags.is_enabled(f"tool:{tool}"):
                    flags.set(f"tool:{tool}", False, f"{a.name}: upstream contract broken")
                actions.append(f"disable_tool:{tool}")
            actions.append("page:tool-owner")
        elif a.category == "model":
            component = find_regressing_component(runs, flags)
            if component and any(x.startswith(f"rollback:{component}") for x in actions):
                continue
            if component:
                flags.rollback(component, a.name)
                actions.append(f"rollback:{component}->{flags.active(component)}")
            else:
                actions.append("page:agent-oncall")
    return list(dict.fromkeys(actions))   # de-duplicate, keep order


# --------------------------------------------------------------------------- demo
def _window(n: int, *, fail_every: int = 0, failure: str | None = None, prompt: str = "v7",
            steps: int = 4, tokens: tuple[int, int] = (3000, 400), topic_cycle: Sequence[str] = ("billing", "orders", "billing", "orders", "returns"),
            failed_tool: str | None = None, start: int = 0) -> list[RunRecord]:
    out = []
    for i in range(n):
        bad = bool(fail_every) and i % fail_every == 0
        out.append(RunRecord(f"r{start + i}", success=not bad, steps=steps, input_tokens=tokens[0],
                             output_tokens=tokens[1], tool_calls=3, tool_errors=1 if bad and failed_tool else 0,
                             latency_s=2.0 + (i % 5) * 0.3, topic=topic_cycle[i % len(topic_cycle)],
                             versions={"prompt": prompt}, failure=failure if bad else None,
                             failed_tool=failed_tool if bad else None))
    return out


def main() -> None:
    pricing = Pricing()
    # 30 recent windows of cost/task with normal jitter (about +-9%)
    base = pricing.cost(_window(1)[0])
    history = [base * (1 + 0.03 * ((i % 7) - 3)) for i in range(30)]
    monitor = Monitor(slo_target=0.99, baseline_topics={"billing": 45, "orders": 45, "returns": 10},
                      cost_history=history, pricing=pricing)

    scenarios = {
        "healthy": (_window(60), _window(12)),
        "prompt v7 regression (canary mix v6/v7)":
            (_window(30, prompt="v6") + _window(30, fail_every=2, failure="wrong answer", prompt="v7"),
             _window(6, prompt="v6") + _window(6, fail_every=1, failure="wrong answer", prompt="v7")),
        "upstream CRM API changed its schema":
            (_window(60, fail_every=2, failure="HTTP 422 unexpected field 'customerId'", failed_tool="crm_lookup"),
             _window(12, fail_every=1, failure="HTTP 422 unexpected field 'customerId'", failed_tool="crm_lookup")),
        "NIM overloaded":
            (_window(60, fail_every=2, failure="HTTP 503 unavailable"),
             _window(12, fail_every=1, failure="HTTP 503 unavailable")),
        "runaway loop + cost spike":
            (_window(60), _window(12, steps=25, tokens=(30000, 3000))),
        "new product launch shifts topics":
            (_window(60, topic_cycle=("returns", "returns", "billing", "orders")), _window(12)),
    }
    for name, (long_w, short_w) in scenarios.items():
        f = FlagStore({"autonomous_tools": True, "tool:crm_lookup": True},
                      {"prompt": ["v6", "v7"], "model": ["model-a"]})
        m = compute_metrics(short_w, pricing)
        alerts = monitor.evaluate(long_w, short_w)
        actions = respond(alerts, f, long_w + short_w)
        print(f"\n## {name}")
        print(f"  success={m.task_success_rate:.0%} tool_err={m.tool_error_rate:.0%} steps={m.steps_per_task:.1f} "
              f"tokens={m.tokens_per_task:.0f} cost/task=${m.cost_per_task:.4f} p95={m.p95_latency_s:.1f}s")
        for a in alerts:
            print(f"  ALERT [{a.severity}/{a.category}] {a.name}: {a.detail}")
        print(f"  actions: {actions or ['none']}")

    guard = LoopGuard(max_steps=8, repeat_limit=3)
    reasons = [guard.check("search", {"q": "warranty"}, tokens_used=1000 * i) for i in range(1, 4)]
    print("\nLoopGuard on 3 identical calls:", reasons)

    if live_mode():
        # Live: have a real model write the incident summary from the alert list (it is an
        # assistant for the on-call human, not an actor: it takes no remediation action).
        long_w, short_w = scenarios["upstream CRM API changed its schema"]
        alerts = monitor.evaluate(long_w, short_w)
        prompt = ("Write a 5-line incident summary for the on-call engineer from these alerts. "
                  "State impact, likely cause class, and next diagnostic step.\n"
                  + "\n".join(f"{a.severity} {a.category} {a.name}: {a.detail}" for a in alerts))
        print("\n--- live incident summary ---\n", get_llm().chat([{"role": "user", "content": prompt}]).content)


if __name__ == "__main__":
    main()
