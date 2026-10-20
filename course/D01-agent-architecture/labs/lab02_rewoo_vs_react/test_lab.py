from labs_common.testing import load_target
lab = load_target(__file__)

import pytest  # noqa: E402

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall  # noqa: E402

PLAN = """Here is my plan.
Plan: Paris population. #E1 = lookup[population of Paris]
Plan: Berlin population. #E2 = lookup[population of Berlin]

Plan: Sum them. #E3 = calculator[#E1 + #E2]"""


def _steps(*specs):
    """Build PlanSteps directly so TODO 2/3 can be graded without TODO 1."""
    return [lab.PlanStep(f"E{i}", tool, arg, "") for i, (tool, arg) in enumerate(specs, 1)]


PLAN_STEPS = _steps(("lookup", "population of Paris"), ("lookup", "population of Berlin"),
                    ("calculator", "#E1 + #E2"))


def test_parse_plan_extracts_steps_and_ignores_prose():
    steps = lab.parse_plan(PLAN)
    assert [s.id for s in steps] == ["E1", "E2", "E3"]
    assert steps[2].tool == "calculator" and steps[2].arg == "#E1 + #E2"
    assert steps[0].description == "Paris population."
    with pytest.raises(ValueError):
        lab.parse_plan("I will just answer directly: 42")


def test_independent_steps_share_a_wave_dependent_steps_wait():
    waves = lab.execution_waves(PLAN_STEPS)
    assert waves == [["E1", "E2"], ["E3"]]
    chain = _steps(("lookup", "x"), ("lookup", "#E1"), ("lookup", "#E2"))
    assert lab.execution_waves(chain) == [["E1"], ["E2"], ["E3"]]


def test_forward_or_unknown_references_are_rejected():
    fwd = _steps(("lookup", "#E2"), ("lookup", "x"))
    with pytest.raises(ValueError):
        lab.execution_waves(fwd)
    with pytest.raises(ValueError):
        lab.execution_waves(_steps(("lookup", "#E9")))


def test_worker_substitutes_evidence_and_records_resolved_inputs():
    log = []
    ev = lab.run_worker(PLAN_STEPS, lab.TOOLS, log)
    assert ev == {"E1": "2100000", "E2": "3800000", "E3": "5900000"}
    assert log[-1] == ("calculator", "2100000 + 3800000")


def test_rewoo_uses_two_llm_calls_react_uses_n_plus_one():
    llm = ScriptedLLM([PLAN, "5.9 million"])
    r = lab.rewoo(llm, "Paris + Berlin population?", lab.TOOLS, lab.TOOL_DESCRIPTIONS)
    assert len(llm.calls) == 2 and r.llm_calls == 2
    assert r.answer == "5.9 million" and len(r.tool_calls) == 3
    # the planner saw the tools, the solver saw the evidence
    assert "lookup" in llm.calls[0]["messages"][0]["content"]
    assert "5900000" in llm.calls[1]["messages"][0]["content"]

    react_llm = ScriptedLLM([
        LLMReply(None, [ToolCall("lookup", {"input": "population of Paris"}, "a")]),
        LLMReply(None, [ToolCall("lookup", {"input": "population of Berlin"}, "b")]),
        LLMReply(None, [ToolCall("calculator", {"input": "2100000+3800000"}, "c")]),
        "5.9 million",
    ])
    _, n = lab.react_baseline(react_llm, "q", lab.TOOLS, lab.TOOL_SCHEMAS)
    assert n == 4                          # 3 tool steps + 1 answer


def test_no_replanning_when_a_step_fails():
    """A failed lookup does NOT trigger a new plan: ReWOO still makes exactly 2 calls and
    the solver must cope with the error evidence. This is the trade-off vs ReAct."""
    plan = "Plan: a #E1 = lookup[population of Atlantis]\nPlan: b #E2 = calculator[#E1 * 2]"
    llm = ScriptedLLM([plan, "Unknown."])
    r = lab.rewoo(llm, "Twice the population of Atlantis?", lab.TOOLS, lab.TOOL_DESCRIPTIONS)
    assert len(llm.calls) == 2
    assert r.evidence["E1"] == "no result"
    assert r.evidence["E2"].startswith("ERROR:")            # 'no result * 2' is not arithmetic
    assert "ERROR:" in llm.calls[1]["messages"][0]["content"]
