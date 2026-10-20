from labs_common.testing import load_target
lab = load_target(__file__)

import json

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, tool_result_message

GOOD = ('{"category": "billing", "priority": 2, "summary": "Charged twice", '
        '"order_id": "A1", "needs_human": false}')


def test_guided_json_request_uses_nvext_with_pydantic_schema():
    kw = lab.guided_json_kwargs(lab.TicketTriage)
    schema = kw["extra_body"]["nvext"]["guided_json"]
    assert schema == lab.TicketTriage.model_json_schema()
    assert set(schema["required"]) >= {"category", "priority", "summary", "needs_human"}
    assert kw["max_tokens"] > 0
    json.dumps(kw)                                                   # serialisable request body


def test_extract_json_handles_fences_prose_braces_in_strings_and_truncation():
    fenced = f"Sure!\n```json\n{GOOD}\n```\nAnything else?"
    assert json.loads(lab.extract_json(fenced))["priority"] == 2
    tricky = 'Result: {"summary": "use {curly} and \\"quotes\\"", "n": {"a": 1}} trailing'
    assert json.loads(lab.extract_json(tricky))["n"] == {"a": 1}
    assert lab.extract_json('{"category": "billing", "summary": "cut off mid') is None
    assert lab.extract_json("no json here") is None


def test_parse_structured_returns_field_level_errors():
    obj, errs = lab.parse_structured(GOOD, lab.TicketTriage)
    assert obj is not None and errs == [] and obj.category == lab.Category.billing
    bad = GOOD.replace('"priority": 2', '"priority": 9').replace('"billing"', '"refund"')
    obj, errs = lab.parse_structured(bad, lab.TicketTriage)
    assert obj is None
    joined = " | ".join(errs)
    assert "priority" in joined and "category" in joined
    obj, errs = lab.parse_structured(GOOD[:-1] + ', "urgency": "high"}', lab.TicketTriage)
    assert obj is None and any("urgency" in e for e in errs)          # extra field rejected


def test_repair_loop_feeds_errors_back_and_succeeds():
    llm = ScriptedLLM([GOOD.replace('"priority": 2', '"priority": 0'), GOOD])
    res = lab.structured_call(llm, [{"role": "user", "content": "triage"}], lab.TicketTriage)
    assert res.value is not None and res.attempts == 2
    repair_msg = llm.calls[1]["messages"][-1]["content"]
    assert "priority" in repair_msg                                   # exact validator feedback


def test_repair_loop_is_bounded_and_guided_kwargs_are_sent():
    llm = ScriptedLLM(["not json at all"], loop=True)
    res = lab.structured_call(llm, [{"role": "user", "content": "x"}], lab.TicketTriage,
                              max_repairs=2, guided=True)
    assert res.value is None and res.attempts == 3 and len(llm.calls) == 3 and res.errors
    assert "guided_json" in llm.calls[0]["kwargs"]["extra_body"]["nvext"]


def _history(n_turns=6, size=5000):
    msgs = [{"role": "system", "content": "SYS"}, {"role": "user", "content": "TASK"}]
    for i in range(n_turns):
        calls = [ToolCall("search", {"q": f"q{i}"}, id=f"c{i}a"),
                 ToolCall("fetch", {"id": i}, id=f"c{i}b")]
        msgs.append(LLMReply(tool_calls=calls).to_message())
        msgs += [tool_result_message(c, f"{c.id}:" + "x" * size) for c in calls]
    return msgs


def test_truncate_middle_marks_elision():
    out = lab.truncate_middle("A" * 50 + "B" * 1000 + "C" * 50, 200)
    assert len(out) <= 200 and out.startswith("A") and out.endswith("C") and "truncated" in out
    assert lab.truncate_middle("short", 200) == "short"


def test_compaction_fits_budget_keeps_task_and_latest_and_never_orphans():
    msgs = _history()
    original = json.dumps(msgs)
    budget = 3000
    out = lab.compact_history(msgs, budget, keep_last_units=1, max_tool_chars=300)
    assert json.dumps(msgs) == original                              # input not mutated
    assert lab.estimate_tokens(out) <= budget < lab.estimate_tokens(msgs)
    assert out[0] == {"role": "system", "content": "SYS"}
    assert out[1] == {"role": "user", "content": "TASK"}
    assert lab.orphaned_tool_messages(out) == []                     # protocol still valid
    last_two = out[-2:]                                              # latest unit verbatim
    assert [m["tool_call_id"] for m in last_two] == ["c5a", "c5b"]
    assert all(len(m["content"]) > 5000 for m in last_two)
    assert any("[compacted history]" in (m.get("content") or "") for m in out)


def test_orphan_checker_detects_broken_histories():
    msgs = _history(n_turns=2, size=10)
    assert lab.orphaned_tool_messages(msgs) == []
    broken = [m for m in msgs if not (m["role"] == "assistant" and m["tool_calls"][0]["id"] == "c0a")]
    assert any(p.startswith("orphan:") for p in lab.orphaned_tool_messages(broken))
    missing_result = [m for m in msgs if m.get("tool_call_id") != "c1b"]
    assert "unanswered:c1b" in lab.orphaned_tool_messages(missing_result)
