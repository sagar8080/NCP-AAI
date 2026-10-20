from labs_common.testing import load_target
lab = load_target(__file__)

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall  # noqa: E402


def _run(llm, budget=None, registry=None, q="q"):
    return lab.run_react(llm, q, registry or lab.REGISTRY, lab.TOOL_SCHEMAS, budget or lab.Budget())


def test_final_answer_path_appends_observation_with_matching_id():
    llm = ScriptedLLM([
        LLMReply("compute", [ToolCall("calculator", {"expression": "6*7"}, "call_42")]),
        "The answer is 42.",
    ])
    res = _run(llm)
    assert res.stop_reason == "final_answer"
    assert res.answer == "The answer is 42."
    assert res.llm_calls == 2
    assert [s.observation for s in res.steps] == ["42"]
    # The second model call must see the Observation, tied to the right tool call id.
    last = llm.calls[1]["messages"][-1]
    assert last["role"] == "tool" and last["tool_call_id"] == "call_42" and last["content"] == "42"
    assert llm.calls[1]["messages"][-2]["tool_calls"][0]["id"] == "call_42"


def test_max_steps_caps_llm_calls_for_a_never_finishing_agent():
    counter = {"i": 0}

    def always_new_search(messages, tools):
        counter["i"] += 1
        return LLMReply("keep looking", [ToolCall("lookup", {"query": f"page {counter['i']}"})])

    llm = ScriptedLLM([always_new_search], loop=True)
    res = _run(llm, lab.Budget(max_steps=5, max_repeat=99))
    assert res.stop_reason == "max_steps"
    assert res.llm_calls == 5 and len(llm.calls) == 5
    assert res.answer is None


def test_repeated_identical_action_is_detected_even_with_reordered_args():
    a = LLMReply("again", [ToolCall("lookup", {"query": "x"})])
    llm = ScriptedLLM([a], loop=True)
    res = _run(llm, lab.Budget(max_steps=20, max_repeat=2))
    assert res.stop_reason == "loop_detected"
    assert res.llm_calls == 3            # 2 allowed repeats, the 3rd identical call trips the guard

    det = lab.LoopDetector(max_repeat=1)
    assert det.record("t", {"a": 1, "b": 2}) is False
    assert det.record("t", {"b": 2, "a": 1}) is True   # same action, different key order


def test_token_budget_stops_the_run():
    llm = ScriptedLLM([lambda m, t: LLMReply("more", [ToolCall("lookup", {"query": str(len(m))})])],
                      loop=True, tokens_per_call=(1000, 200))
    res = _run(llm, lab.Budget(max_steps=50, max_tokens=2500, max_repeat=99))
    assert res.stop_reason == "budget"
    assert res.llm_calls == 3 and res.tokens == 3600


def test_tool_errors_become_observations_and_the_agent_recovers():
    llm = ScriptedLLM([
        LLMReply("try it", [ToolCall("calculator", {"expression": "import os"})]),
        LLMReply("unknown tool?", [ToolCall("web_search", {"q": "x"})]),
        "I could not compute that safely.",
    ])
    res = _run(llm)
    assert res.stop_reason == "final_answer"
    assert res.steps[0].observation.startswith("ERROR: ValueError")
    assert "unknown tool 'web_search'" in res.steps[1].observation
    assert "calculator" in res.steps[1].observation and "lookup" in res.steps[1].observation


def test_execute_tool_json_encodes_structured_results():
    reg = {"info": lambda: {"ok": True, "n": 3}}
    out = lab.execute_tool(reg, ToolCall("info", {}))
    assert out == '{"ok": true, "n": 3}'
