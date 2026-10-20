from labs_common.testing import load_target
lab = load_target(__file__)

import json
import threading
import time

import pytest

from labs_common.llm import ScriptedLLM


def plan_json(tasks, confidence=0.9, clarify=None):
    return json.dumps({"confidence": confidence, "clarify": clarify, "tasks": tasks})


def T(i, tool, args, deps=()):
    return {"id": i, "tool": tool, "args": args, "deps": list(deps)}


class Recorder:
    """Fake tools that record calls and can fail on demand."""

    def __init__(self, latency=0.05, fail=()):
        self.calls: list[tuple[str, dict]] = []
        self.latency = latency
        self.fail = set(fail)
        self.lock = threading.Lock()

    def make(self, name):
        def tool(**kw):
            with self.lock:
                self.calls.append((name, kw))
            time.sleep(self.latency)
            if (name, json.dumps(kw, sort_keys=True)) in self.fail or name in self.fail:
                raise RuntimeError(f"{name} failed")
            return f"{name}({','.join(str(v) for v in kw.values())})"
        return tool

    def tools(self, *names):
        return {n: self.make(n) for n in names}


# ------------------------------------------------------------------------------ plan structure
def test_parse_infers_deps_from_placeholders_and_waves_follow_critical_path():
    plan = lab.parse_plan("Here is the plan:\n" + plan_json([
        T(1, "search", {"q": "A"}), T(2, "search", {"q": "B"}), T(3, "search", {"q": "C"}),
        T(4, "compare", {"a": "$1", "b": "$2"}), T(5, "summarise", {"x": "$3 and $4"})]))
    assert plan.tasks[3].deps == [1, 2] and plan.tasks[4].deps == [3, 4]
    assert lab.topological_waves(plan.tasks) == [[1, 2, 3], [4], [5]]


@pytest.mark.parametrize("tasks,msg", [
    ([T(1, "search", {"q": "$2"}), T(2, "search", {"q": "$1"})], "cycle"),
    ([T(1, "search", {"q": "x"}), T(2, "delete_db", {})], "unknown tool"),
    ([T(1, "search", {"q": "$7"})], "missing"),
])
def test_invalid_plans_are_rejected_before_anything_runs(tasks, msg):
    plan = lab.parse_plan(plan_json(tasks))
    with pytest.raises(lab.PlanError, match=msg):
        lab.validate_plan(plan, {"search": lambda **k: k})


def test_substitute_keeps_raw_values_for_bare_refs():
    results = {1: 120.0, 2: [1, 2]}
    assert lab.substitute({"x": "$1", "y": "sum $1 and $2", "z": ["$2"]}, results) == \
        {"x": 120.0, "y": "sum 120.0 and [1, 2]", "z": [[1, 2]]}


# ------------------------------------------------------------------------------ execution
def test_independent_tasks_run_concurrently_and_dependents_see_results():
    rec = Recorder(latency=0.1)
    plan = lab.parse_plan(plan_json([
        T(1, "search", {"q": "A"}), T(2, "search", {"q": "B"}), T(3, "search", {"q": "C"}),
        T(4, "compare", {"a": "$1", "b": "$2"})]))
    report = lab.DAGExecutor(rec.tools("search", "compare")).run(plan)
    assert report.failed is None
    assert report.max_concurrency >= 3                       # wave 1 ran in parallel
    assert report.waves == [[1, 2, 3], [4]]
    assert report.results[4] == "compare(search(A),search(B))"
    assert rec.calls[-1][0] == "compare"                      # dependency respected


# ------------------------------------------------------------------------------ agent loop
def test_replan_on_failure_reuses_completed_results():
    rec = Recorder(fail={"fx_rate"})
    llm = ScriptedLLM([
        plan_json([T(1, "get_price", {"t": "NVDA"}), T(2, "fx_rate", {"p": "USD/EUR"}),
                   T(3, "calc", {"e": "$1 * $2"})]),
        plan_json([T(1, "get_price", {"t": "NVDA"}), T(4, "fx_backup", {"p": "USD/EUR"}),
                   T(5, "calc", {"e": "$1 * $4"})]),
        '{"action": "finish", "answer": "108 EUR"}'])
    agent = lab.LLMCompilerAgent(llm, rec.tools("get_price", "fx_rate", "fx_backup", "calc"))
    res = agent.run("NVDA in EUR?")
    assert res.status == "answered" and res.answer == "108 EUR"
    assert res.replans == 1 and res.llm_calls == 3            # plan, replan, join
    assert [n for n, _ in rec.calls].count("get_price") == 1  # completed work not redone
    replan_prompt = llm.calls[1]["messages"][-1]["content"]
    assert "task 2 failed" in replan_prompt and "fx_rate failed" in replan_prompt


def test_replanning_is_bounded():
    rec = Recorder(fail={"flaky"})
    llm = ScriptedLLM([plan_json([T(1, "flaky", {})])], loop=True)
    res = lab.LLMCompilerAgent(llm, rec.tools("flaky"), max_replans=2).run("q")
    assert res.status == "failed"
    assert res.replans == 2 and len(llm.calls) == 3           # initial plan + 2 replans, then stop
    assert len(rec.calls) == 3


def test_invalid_plan_triggers_replan_not_partial_execution():
    rec = Recorder()
    llm = ScriptedLLM([
        plan_json([T(1, "search", {"q": "A"}), T(2, "search", {"q": "$9"})]),   # dangling ref
        plan_json([T(1, "search", {"q": "A"})]),
        '{"action": "finish", "answer": "ok"}'])
    res = lab.LLMCompilerAgent(llm, rec.tools("search")).run("q")
    assert res.status == "answered" and res.replans == 1
    assert len(rec.calls) == 1                                 # nothing ran from the bad plan


def test_low_confidence_or_ambiguity_asks_instead_of_acting():
    rec = Recorder()
    for reply in (plan_json([T(1, "transfer", {"amt": 500})], confidence=0.3),
                  plan_json([T(1, "transfer", {"amt": 500})], confidence=0.95,
                            clarify="Checking (...1182) or savings (...1190)?")):
        res = lab.LLMCompilerAgent(ScriptedLLM([reply]), rec.tools("transfer"),
                                   act_threshold=0.6).run("move $500")
        assert res.status == "clarify" and res.clarification
    assert rec.calls == []                                     # no side effects before clarifying


def test_joiner_can_request_replan():
    rec = Recorder()
    llm = ScriptedLLM([
        plan_json([T(1, "search", {"q": "A"})]),
        '{"action": "replan", "reason": "need B as well"}',
        plan_json([T(1, "search", {"q": "A"}), T(2, "search", {"q": "B"})]),
        '{"action": "finish", "answer": "A and B"}'])
    res = lab.LLMCompilerAgent(llm, rec.tools("search")).run("q")
    assert res.status == "answered" and res.replans == 1
    assert [kw["q"] for _, kw in rec.calls] == ["A", "B"]
    assert "need B as well" in llm.calls[2]["messages"][-1]["content"]
