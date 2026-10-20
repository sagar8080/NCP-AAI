"""Lab 3 (reference solution): an LLMCompiler-style DAG planner with parallel execution,
event-driven replanning and an ask-vs-act gate.

    planner LLM --JSON plan--> validate --> DAGExecutor (waves run concurrently) --> joiner LLM
         ^                                        | failure                              |
         +-------- replan (failure + completed results carried forward) <--------------+ replan
    low confidence / ambiguity --> return a clarifying question, execute nothing

Run the demo:  cd course/D05-cognition-planning-memory/labs/lab03_dag_planner && python solution.py
"""
from __future__ import annotations

import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from labs_common.llm import LLM, ScriptedLLM, get_llm, live_mode

_REF = re.compile(r"\$(\d+)")


class PlanError(ValueError):
    """The plan is malformed (unknown tool, dangling reference, cycle)."""


@dataclass
class Task:
    id: int
    tool: str
    args: dict[str, Any]
    deps: list[int] = field(default_factory=list)


@dataclass
class Plan:
    tasks: list[Task]
    confidence: float = 1.0
    clarify: Optional[str] = None


# ------------------------------------------------------------------------------ parsing
def _refs_in(value: Any) -> set[int]:
    if isinstance(value, str):
        return {int(x) for x in _REF.findall(value)}
    if isinstance(value, dict):
        return set().union(*(_refs_in(v) for v in value.values())) if value else set()
    if isinstance(value, (list, tuple)):
        return set().union(*(_refs_in(v) for v in value)) if value else set()
    return set()


def parse_plan(text: str) -> Plan:
    """Parse the planner's JSON. deps = explicit deps UNION every $n placeholder in args."""
    m = re.search(r"\{.*\}", text or "", re.DOTALL)          # tolerate prose around the JSON
    if not m:
        raise PlanError("planner reply contains no JSON object")
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise PlanError(f"invalid plan JSON: {e}") from e
    tasks = []
    for t in data.get("tasks", []):
        args = t.get("args", {}) or {}
        deps = sorted(set(int(d) for d in t.get("deps", [])) | _refs_in(args))
        tasks.append(Task(id=int(t["id"]), tool=str(t["tool"]), args=args, deps=deps))
    return Plan(tasks=tasks, confidence=float(data.get("confidence", 1.0)),
                clarify=data.get("clarify") or None)


def topological_waves(tasks: list[Task]) -> list[list[int]]:
    """Kahn's algorithm, grouped into waves of mutually independent tasks. Raises on a cycle."""
    remaining = {t.id: set(t.deps) for t in tasks}
    done: set[int] = set()
    waves: list[list[int]] = []
    while remaining:
        ready = sorted(tid for tid, deps in remaining.items() if deps <= done)
        if not ready:
            raise PlanError(f"cycle among tasks {sorted(remaining)}")
        waves.append(ready)
        done.update(ready)
        for tid in ready:
            del remaining[tid]
    return waves


def validate_plan(plan: Plan, tools: dict[str, Callable[..., Any]]) -> None:
    """Reject the WHOLE plan before executing anything if any part is invalid."""
    ids = [t.id for t in plan.tasks]
    if len(ids) != len(set(ids)):
        raise PlanError("duplicate task ids")
    known = set(ids)
    for t in plan.tasks:
        if t.tool not in tools:
            raise PlanError(f"task {t.id}: unknown tool {t.tool!r}")
        if t.id in t.deps:
            raise PlanError(f"task {t.id} depends on itself")
        dangling = set(t.deps) - known
        if dangling:
            raise PlanError(f"task {t.id} references missing tasks {sorted(dangling)}")
    topological_waves(plan.tasks)


def substitute(value: Any, results: dict[int, Any]) -> Any:
    """Replace $n with task n's result: a bare "$n" keeps the raw value, embedded refs become str."""
    if isinstance(value, str):
        whole = re.fullmatch(r"\$(\d+)", value.strip())
        if whole:
            return results[int(whole.group(1))]
        return _REF.sub(lambda m: str(results[int(m.group(1))]), value)
    if isinstance(value, dict):
        return {k: substitute(v, results) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute(v, results) for v in value]
    return value


# ------------------------------------------------------------------------------ executor
@dataclass
class ExecutionReport:
    results: dict[int, Any]
    failed: Optional[tuple[int, str]] = None        # (task id, error message)
    waves: list[list[int]] = field(default_factory=list)
    max_concurrency: int = 0


class DAGExecutor:
    """Runs each wave of independent tasks concurrently in a thread pool.

    Tasks already present in `prior_results` are skipped: after a replan, completed
    (possibly side-effecting) work is reused, never re-executed.
    """

    def __init__(self, tools: dict[str, Callable[..., Any]], max_workers: int = 8):
        self.tools = tools
        self.max_workers = max_workers
        self._lock = threading.Lock()
        self._running = 0
        self._peak = 0

    def _call(self, task: Task, results: dict[int, Any]) -> Any:
        with self._lock:
            self._running += 1
            self._peak = max(self._peak, self._running)
        try:
            return self.tools[task.tool](**substitute(task.args, results))
        finally:
            with self._lock:
                self._running -= 1

    def run(self, plan: Plan, prior_results: Optional[dict[int, Any]] = None) -> ExecutionReport:
        results: dict[int, Any] = dict(prior_results or {})
        by_id = {t.id: t for t in plan.tasks}
        self._peak = 0
        executed_waves: list[list[int]] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            for wave in topological_waves(plan.tasks):
                todo = [tid for tid in wave if tid not in results]
                if not todo:
                    continue
                futures = {tid: pool.submit(self._call, by_id[tid], results) for tid in todo}
                failure: Optional[tuple[int, str]] = None
                for tid, fut in futures.items():          # wait for the whole wave
                    try:
                        results[tid] = fut.result()
                    except Exception as e:                # noqa: BLE001 - reported to the joiner/planner
                        failure = failure or (tid, f"{type(e).__name__}: {e}")
                executed_waves.append(todo)
                if failure:                               # stop: downstream tasks depend on bad data
                    return ExecutionReport(results, failure, executed_waves, self._peak)
        return ExecutionReport(results, None, executed_waves, self._peak)


# ------------------------------------------------------------------------------ agent
PLANNER_SYSTEM = """You are a planner. Decompose the user's request into tool calls.
Tools: {tools}
Reply with JSON only:
{{"confidence": <0..1>, "clarify": null or "<one targeted question>",
  "tasks": [{{"id": 1, "tool": "<name>", "args": {{...}}, "deps": [<ids>]}}]}}
Reference an earlier result as "$<id>" inside args. Independent tasks must not depend on each other.
If the request is ambiguous and no tool can resolve it, set "clarify"."""

JOINER_SYSTEM = """Given the question and tool results, reply with JSON only:
{"action": "finish", "answer": "<final answer>"}  or  {"action": "replan", "reason": "<what is missing>"}"""


@dataclass
class AgentResult:
    status: str                                     # answered | clarify | failed
    answer: Optional[str] = None
    clarification: Optional[str] = None
    replans: int = 0
    llm_calls: int = 0
    results: dict[int, Any] = field(default_factory=dict)
    history: list[str] = field(default_factory=list)
    signatures: dict[int, str] = field(default_factory=dict)   # id -> tool+args already executed


class LLMCompilerAgent:
    def __init__(self, llm: LLM, tools: dict[str, Callable[..., Any]], *,
                 max_replans: int = 2, act_threshold: float = 0.6):
        self.llm = llm
        self.tools = tools
        self.executor = DAGExecutor(tools)
        self.max_replans = max_replans
        self.act_threshold = act_threshold

    def _plan(self, question: str, results: dict[int, Any], feedback: list[str]) -> Plan:
        user = question
        if results or feedback:
            user += ("\n\nCompleted task results (reuse these ids, do not redo them): "
                     + json.dumps({str(k): v for k, v in results.items()}, default=str))
            user += "\nWhy the previous plan failed:\n- " + "\n- ".join(feedback)
        reply = self.llm.chat([{"role": "system",
                                "content": PLANNER_SYSTEM.format(tools=", ".join(sorted(self.tools)))},
                               {"role": "user", "content": user}], temperature=0.0)
        return parse_plan(reply.content or "")

    def _join(self, question: str, results: dict[int, Any]) -> dict[str, Any]:
        reply = self.llm.chat([{"role": "system", "content": JOINER_SYSTEM},
                               {"role": "user", "content": f"Question: {question}\nResults: "
                                + json.dumps({str(k): v for k, v in results.items()}, default=str)}],
                              temperature=0.0)
        m = re.search(r"\{.*\}", reply.content or "", re.DOTALL)
        try:
            return json.loads(m.group(0)) if m else {"action": "finish", "answer": reply.content}
        except json.JSONDecodeError:                   # a malformed verdict is treated as an answer
            return {"action": "finish", "answer": reply.content}

    def run(self, question: str) -> AgentResult:
        out = AgentResult(status="failed")
        feedback: list[str] = []
        attempt = 0
        while True:
            try:
                plan = self._plan(question, out.results, feedback)
                out.llm_calls += 1
            except PlanError as e:
                out.llm_calls += 1
                plan, err = None, f"invalid plan: {e}"
            else:
                # ask-vs-act gate BEFORE any tool runs
                if plan.clarify or plan.confidence < self.act_threshold:
                    out.status = "clarify"
                    out.clarification = plan.clarify or "Could you clarify what exactly you need?"
                    return out
                try:
                    validate_plan(plan, self.tools)
                    for t in plan.tasks:        # a reused id must mean the same call, or results get mixed up
                        sig = json.dumps([t.tool, t.args], sort_keys=True)
                        if t.id in out.signatures and out.signatures[t.id] != sig:
                            raise PlanError(f"task id {t.id} was reused for a different call")
                    err = None
                except PlanError as e:
                    err = f"invalid plan: {e}"
            if err is None:
                report = self.executor.run(plan, prior_results=out.results)
                out.results = report.results
                for t in plan.tasks:
                    if t.id in out.results:
                        out.signatures.setdefault(t.id, json.dumps([t.tool, t.args], sort_keys=True))
                out.history.append(f"waves={report.waves} peak={report.max_concurrency}")
                if report.failed:
                    tid, msg = report.failed
                    err = f"task {tid} failed: {msg}"
                else:
                    verdict = self._join(question, out.results)
                    out.llm_calls += 1
                    if verdict.get("action") == "finish":
                        out.status, out.answer = "answered", str(verdict.get("answer"))
                        return out
                    err = f"joiner requested replan: {verdict.get('reason', 'unspecified')}"
            # ---- replan trigger reached
            out.history.append(err)
            feedback.append(err)
            attempt += 1
            if attempt > self.max_replans:
                out.status = "failed"
                return out
            out.replans = attempt


# ------------------------------------------------------------------------------ demo
def demo_tools(latency: float = 0.2, fail_first_fx: bool = True) -> dict[str, Callable[..., Any]]:
    prices = {"NVDA": 120.0, "AMD": 150.0, "INTC": 30.0}
    state = {"fx_calls": 0}

    def get_price(ticker: str) -> float:
        time.sleep(latency)
        return prices[ticker]

    def fx_rate(pair: str) -> float:
        time.sleep(latency)
        state["fx_calls"] += 1
        if fail_first_fx and pair == "USD/EUR" and state["fx_calls"] == 1:
            raise TimeoutError("fx provider down; try 'fx_backup'")
        return 0.9

    def fx_backup(pair: str) -> float:
        time.sleep(latency)
        return 0.91

    def calc(expression: str) -> float:
        if not re.fullmatch(r"[\d.+\-*/() ]+", expression):
            raise ValueError("calc only accepts arithmetic")
        return round(eval(expression), 4)             # safe: arithmetic characters only

    return {"get_price": get_price, "fx_rate": fx_rate, "fx_backup": fx_backup, "calc": calc}


DEMO_SCRIPT = [
    json.dumps({"confidence": 0.9, "clarify": None, "tasks": [
        {"id": 1, "tool": "get_price", "args": {"ticker": "NVDA"}, "deps": []},
        {"id": 2, "tool": "get_price", "args": {"ticker": "AMD"}, "deps": []},
        {"id": 3, "tool": "fx_rate", "args": {"pair": "USD/EUR"}, "deps": []},
        {"id": 4, "tool": "calc", "args": {"expression": "($1 + $2) * $3"}, "deps": []}]}),
    json.dumps({"confidence": 0.9, "clarify": None, "tasks": [
        {"id": 1, "tool": "get_price", "args": {"ticker": "NVDA"}, "deps": []},
        {"id": 2, "tool": "get_price", "args": {"ticker": "AMD"}, "deps": []},
        {"id": 5, "tool": "fx_backup", "args": {"pair": "USD/EUR"}, "deps": []},
        {"id": 6, "tool": "calc", "args": {"expression": "($1 + $2) * $5"}, "deps": []}]}),
    '{"action": "finish", "answer": "One NVDA plus one AMD share is about 245.7 EUR."}',
]

if __name__ == "__main__":
    q = "What do one NVDA share and one AMD share cost together, in EUR?"
    if live_mode():
        print("[live] planner/joiner on a real model; tools are local fakes")
        agent = LLMCompilerAgent(get_llm(), demo_tools())
    else:
        print("[offline] scripted planner/joiner")
        agent = LLMCompilerAgent(ScriptedLLM(DEMO_SCRIPT), demo_tools())
    t0 = time.perf_counter()
    res = agent.run(q)
    print(f"status={res.status} replans={res.replans} llm_calls={res.llm_calls} "
          f"wall={time.perf_counter() - t0:.2f}s")
    for line in res.history:
        print("  ", line)
    print("answer:", res.answer)

    ambiguous = LLMCompilerAgent(ScriptedLLM([json.dumps(
        {"confidence": 0.4, "clarify": "Which account: checking (...1182) or savings (...1190)?",
         "tasks": [{"id": 1, "tool": "calc", "args": {"expression": "1+1"}, "deps": []}]})]),
        demo_tools())
    print("ambiguous ->", ambiguous.run("Move $500 out of my account").clarification)
