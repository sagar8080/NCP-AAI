from labs_common.testing import load_target
lab = load_target(__file__)

import json
import time

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall


def _payload(msg):
    return json.loads(msg["content"])


def test_openai_tool_format_hides_runtime_metadata():
    reg = lab.build_registry()
    spec = lab.to_openai_tool(reg.tools["get_order"])
    assert spec["type"] == "function"
    assert set(spec["function"]) == {"name", "description", "parameters"}
    assert spec["function"]["parameters"]["required"] == ["order_id"]
    json.dumps(spec)                                   # must be JSON-serialisable (no callables)
    assert "side_effect" not in json.dumps(spec) and "result_schema" not in json.dumps(spec)


def test_validate_args_catches_missing_type_enum_and_extra():
    schema = lab.build_registry().tools["get_order"].parameters
    assert lab.validate_args(schema, {"order_id": "A17"}) == []
    errs = lab.validate_args(schema, {"include": ["items", "gift_wrap"], "priority": 1})
    text = " | ".join(errs)
    assert "order_id" in text and "required" in text              # missing required
    assert "gift_wrap" in text                                     # enum violation inside array
    assert "priority" in text and "unexpected" in text             # hallucinated argument
    assert lab.validate_args(schema, {"order_id": 17})             # wrong type
    assert lab.validate_args({"type": "integer"}, True)            # bool is not an integer


def test_hallucinated_tool_is_detected_with_suggestion_and_not_executed():
    reg = lab.build_registry()
    check = reg.check_call(ToolCall("get_orders", {"order_id": "A17"}))
    assert not check.ok and check.hallucinated_tool
    assert check.suggestion == "get_order"
    msgs = lab.execute_parallel(reg, [ToolCall("delete_everything", {}, id="x1")])
    assert msgs[0]["tool_call_id"] == "x1"
    p = _payload(msgs[0])
    assert p["ok"] is False and "Unknown tool" in p["error"]


def test_parallel_results_keep_ids_and_emission_order():
    order = []

    def slow(n: int):
        time.sleep(0.02 * n)
        order.append(n)
        return n

    reg = lab.ToolRegistry([lab.Tool("slow", "sleep n", {
        "type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]}, slow)])
    calls = [ToolCall("slow", {"n": 3}, id="c3"), ToolCall("slow", {"n": 1}, id="c1"),
             ToolCall("slow", {"n": 2}, id="c2")]
    t0 = time.perf_counter()
    msgs = lab.execute_parallel(reg, calls)
    elapsed = time.perf_counter() - t0
    assert [m["tool_call_id"] for m in msgs] == ["c3", "c1", "c2"]      # emission order
    assert [_payload(m)["result"] for m in msgs] == [3, 1, 2]
    assert order == [1, 2, 3]                                            # really ran concurrently
    assert elapsed < 0.02 * 6                                            # faster than sequential


def test_tool_exception_and_bad_result_become_error_observations():
    reg = lab.build_registry()
    reg.tools["broken"] = lab.Tool("broken", "returns junk", {"type": "object", "properties": {}},
                                   lambda: {"status": "ok"},
                                   result_schema={"type": "object", "required": ["order_id"]})
    msgs = lab.execute_parallel(reg, [ToolCall("get_order", {"order_id": "A99"}, id="a"),
                                      ToolCall("get_policy", {"region": "EU"}, id="b"),
                                      ToolCall("broken", {}, id="c")])
    a, b, c = (_payload(m) for m in msgs)
    assert a["ok"] is False and "KeyError" in a["error"]                # tool raised
    assert b["ok"] is True and b["result"]["refund_window_days"] == 30  # sibling unaffected
    assert c["ok"] is False and "invalid result" in c["error"]          # result validation


def test_loop_feeds_errors_back_and_model_repairs():
    llm = ScriptedLLM([
        LLMReply(tool_calls=[ToolCall("get_policy", {"region": "Europe"}, id="c1")]),
        LLMReply(tool_calls=[ToolCall("get_policy", {"region": "EU"}, id="c2")]),
        "30 days.",
    ])
    res = lab.run_agent(llm, lab.build_registry(), "refund window in EU?")
    assert res.answer == "30 days." and res.stopped_reason == "answered"
    assert res.invalid_calls == 1
    second_prompt = llm.calls[1]["messages"]
    err = [m for m in second_prompt if m["role"] == "tool"][0]
    assert err["tool_call_id"] == "c1" and "Europe" in err["content"]


def test_loop_stops_on_repeated_invalid_calls_and_forces_text_on_last_step():
    bad = LLMReply(tool_calls=[ToolCall("search_web", {"q": "x"}, id="h")])
    llm = ScriptedLLM([bad], loop=True)
    res = lab.run_agent(llm, lab.build_registry(), "hi", max_consecutive_invalid=2)
    assert res.stopped_reason == "too_many_invalid_calls" and res.steps == 2

    ok_call = LLMReply(tool_calls=[ToolCall("get_policy", {"region": "US"}, id="p")])
    llm2 = ScriptedLLM([ok_call, ok_call, "done"])
    res2 = lab.run_agent(llm2, lab.build_registry(), "hi", max_steps=3)
    assert [c["kwargs"].get("tool_choice") for c in llm2.calls] == ["auto", "auto", "none"]
    assert res2.answer == "done"
