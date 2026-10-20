from labs_common.testing import load_target
lab = load_target(__file__)

import re

import pytest

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall


def call(name, cid="c1", **args):
    return LLMReply(tool_calls=[ToolCall(name, args, id=cid)])


def tools():
    def search_docs(query):
        if "refund" in query:
            return {"documents": ["Refunds within 14 days."], "scores": [0.9]}
        return {"documents": [], "scores": []}

    def lookup_order(order_id):
        raise TimeoutError("orders API timed out")

    def calculator(expression):
        return "42"

    return {"search_docs": search_docs, "lookup_order": lookup_order, "calculator": calculator}


def fake_clock():
    t = [0.0]

    def clock():
        t[0] += 0.01
        return t[0]
    return clock


def test_span_tree_shares_trace_id_and_records_tokens():
    tr = lab.Tracer("svc", seed=0, clock=fake_clock())
    llm = ScriptedLLM([call("search_docs", query="refund policy"), "14 days"], tokens_per_call=(120, 30))
    assert lab.run_agent(tr, llm, tools(), "refund window?", agent_name="a") == "14 days"
    spans = tr.spans
    root = [s for s in spans if s.parent_id is None]
    assert len(root) == 1 and root[0].kind == "agent" and root[0].name == "invoke_agent a"
    assert {s.trace_id for s in spans} == {root[0].trace_id}
    assert all(s.parent_id == root[0].span_id for s in spans if s is not root[0])
    llm_spans = [s for s in spans if s.kind == "llm"]
    assert len(llm_spans) == 2 and llm_spans[0].name == "chat scripted"
    assert llm_spans[0].attributes["gen_ai.usage.input_tokens"] == 120
    assert llm_spans[0].attributes["gen_ai.usage.output_tokens"] == 30
    assert llm_spans[0].attributes["gen_ai.response.finish_reasons"] == ["tool_calls"]
    retr = [s for s in spans if s.kind == "retrieval"]
    assert retr and retr[0].attributes["retrieval.top_score"] == pytest.approx(0.9)
    assert all(s.end is not None and s.end >= s.start for s in spans)
    summary = lab.trace_summary(spans)
    assert summary["input_tokens"] == 240 and summary["llm_calls"] == 2 and summary["tool_calls"] == 1


def test_tool_exception_marks_span_error_but_agent_continues():
    tr = lab.Tracer("svc", seed=0)
    llm = ScriptedLLM([call("lookup_order", order_id="A1"), "Sorry, orders are unavailable."])
    out = lab.run_agent(tr, llm, tools(), "where is A1?", agent_name="a")
    assert out.startswith("Sorry")
    tool_span = next(s for s in tr.spans if s.kind == "tool")
    assert tool_span.status == "ERROR" and tool_span.attributes["error.type"] == "TimeoutError"
    # the error was fed back to the model as an observation, not raised
    assert "TimeoutError" in llm.calls[1]["messages"][-1]["content"]
    # direct span use re-raises: tracing must never swallow exceptions
    with pytest.raises(ValueError):
        with tr.start_span("boom", "internal"):
            raise ValueError("x")
    assert tr.spans[-1].status == "ERROR"


def test_traceparent_inject_extract():
    tr = lab.Tracer("svc", seed=5)
    assert tr.inject() == {}  # no active span, nothing to propagate
    with tr.start_span("root", "agent") as span:
        headers = tr.inject()
    assert re.fullmatch(r"00-[0-9a-f]{32}-[0-9a-f]{16}-01", headers["traceparent"])
    ctx = lab.Tracer.extract({"TraceParent": headers["traceparent"]})
    assert ctx == lab.SpanContext(span.trace_id, span.span_id)
    for bad in ("garbage", "00-" + "0" * 32 + "-" + "1" * 16 + "-01", "00-abc-def-01"):
        assert lab.Tracer.extract({"traceparent": bad}) is None


def test_trace_id_propagates_across_two_agents_via_headers_only():
    exporter = []
    parent_t = lab.Tracer("supervisor", exporter, seed=1)
    child_t = lab.Tracer("researcher", exporter, seed=2)
    child_llm = ScriptedLLM([call("search_docs", query="refund"), "14 days"])
    delegate = lab.make_delegate_tool(parent_t, child_t, child_llm, tools(), "researcher")
    sup_llm = ScriptedLLM([call("ask", query="refund window?"), "It is 14 days."])
    lab.run_agent(parent_t, sup_llm, {"ask": delegate}, "q", agent_name="supervisor")
    assert len({s.trace_id for s in exporter}) == 1, "one request = one trace across both agents"
    ask_span = next(s for s in exporter if s.name == "execute_tool ask")
    child_root = next(s for s in exporter if s.name == "invoke_agent researcher")
    assert child_root.service == "researcher" and child_root.parent_id == ask_span.span_id
    tree = lab.build_tree(exporter)
    assert len(tree) == 1


def test_content_capture_is_opt_in_and_redacted():
    secret = "email bob@corp.com key nvapi-AbCdEf1234567890 card 4111 1111 1111 1111"
    llm = ScriptedLLM([call("calculator", expression=secret), "done"])
    off = lab.Tracer("svc", seed=0)
    lab.run_agent(off, llm, tools(), secret, agent_name="a")
    assert not any(k.startswith(("gen_ai.input", "gen_ai.output", "gen_ai.tool.call.arg"))
                   for s in off.spans for k in s.attributes), "content must be opt-in"
    on = lab.Tracer("svc", seed=0, capture_content=True)
    lab.run_agent(on, ScriptedLLM([call("calculator", expression=secret), "done"]), tools(), secret,
                  agent_name="a")
    blob = " ".join(str(v) for s in on.spans for v in s.attributes.values())
    assert "gen_ai.input.messages" in on.spans[0].attributes
    for leaked in ("bob@corp.com", "nvapi-AbCdEf1234567890", "4111 1111 1111 1111"):
        assert leaked not in blob
    assert "[REDACTED:EMAIL]" in blob and "[REDACTED:API_KEY]" in blob and "[REDACTED:CARD]" in blob
    assert lab.redact("call +1 415-555-0100") == "call [REDACTED:PHONE]"


@pytest.mark.parametrize("script, expected", [
    # empty retrieval retried until the step budget: cause is retrieval, loop is the symptom
    ([call("search_docs", f"c{i}", query="warranty") for i in range(6)], "bad_retrieval"),
    # tool timed out, model retried the same call: cause is the tool error
    ([call("lookup_order", f"c{i}", order_id="A1") for i in range(4)] + ["gave up"], "tool_error"),
    # healthy tool called with identical args again and again: a genuine loop
    ([call("search_docs", f"c{i}", query="refund") for i in range(6)], "loop"),
    # policy question answered with the calculator: wrong tool / bad plan
    ([call("calculator", expression="1+1"), "2"], "wrong_tool"),
    # good trajectory: nothing in the tool layer to blame
    ([call("search_docs", query="refund"), "14 days"], "no_fault_found"),
])
def test_diagnose_returns_first_causal_fault(script, expected):
    tr = lab.Tracer("svc", seed=0, clock=fake_clock())
    lab.run_agent(tr, ScriptedLLM(script), tools(), "q", agent_name="a", max_steps=6)
    d = lab.diagnose(tr.spans, allowed_tools={"search_docs", "lookup_order"})
    assert d.label == expected
    if expected != "no_fault_found":
        assert d.span_id in {s.span_id for s in tr.spans}


def test_max_steps_without_exact_repeat_is_a_loop():
    tr = lab.Tracer("svc", seed=0, clock=fake_clock())
    script = [call("search_docs", f"c{i}", query=f"refund {i}") for i in range(4)]
    lab.run_agent(tr, ScriptedLLM(script), tools(), "q", agent_name="a", max_steps=4)
    agent = next(s for s in tr.spans if s.kind == "agent")
    assert agent.status == "ERROR" and agent.attributes["agent.stop_reason"] == "max_steps"
    assert lab.diagnose(tr.spans).label == "loop"
