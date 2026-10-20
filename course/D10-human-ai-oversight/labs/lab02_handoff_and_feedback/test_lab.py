from labs_common.testing import load_target
lab = load_target(__file__)

import json

import pytest

from labs_common.llm import ScriptedLLM


def _conv(*turns, facts=None):
    c = lab.Conversation(case_id="C1", trace_id="tr-1", verified_facts=facts or {"order_id": "A-1"})
    c.turns.extend(turns)
    return c


def T(user="hi", conf=0.9, intent="", tools=()):
    return lab.Turn(user=user, agent="ok", confidence=conf, intent=intent, tools=list(tools))


ok = lambda tool="t": lab.ToolOutcome(tool, True, "fine")        # noqa: E731
bad = lambda tool="t": lab.ToolOutcome(tool, False, "HTTP 503")  # noqa: E731
R = lab.EscalationReason


# ------------------------------------------------------------------ TODO 1: escalation triggers
def test_no_escalation_on_healthy_conversation():
    assert lab.EscalationPolicy().check(_conv(T(tools=[ok()]), T(conf=0.8))).escalate is False


def test_explicit_human_request_wins_even_when_confident():
    d = lab.EscalationPolicy().check(_conv(T("Can I talk to a real person please?", conf=0.99)))
    assert d.escalate and d.reason is R.USER_REQUEST
    assert not lab.EscalationPolicy().check(_conv(T("Is my agent code valid?", conf=0.95))).escalate


def test_policy_intent_and_priority_order():
    p = lab.EscalationPolicy()
    d = p.check(_conv(T(intent="legal_threat", conf=0.95)))
    assert d.reason is R.POLICY
    # user request outranks everything else in the same turn
    d = p.check(_conv(T(tools=[bad()]), T("get me a human", conf=0.1, intent="legal_threat", tools=[bad()])))
    assert d.reason is R.USER_REQUEST


def test_repeated_failure_counts_trailing_failures_across_turns():
    p = lab.EscalationPolicy(max_consecutive_failures=2)
    assert p.check(_conv(T(tools=[bad()]), T(tools=[bad()]))).reason is R.REPEATED_FAILURE
    # a success in between resets the streak
    assert not p.check(_conv(T(tools=[bad()]), T(tools=[ok(), bad()]))).escalate


def test_low_confidence_floor_and_streak():
    p = lab.EscalationPolicy(confidence_floor=0.35, low_confidence=0.6, low_conf_streak=2)
    assert p.check(_conv(T(conf=0.2))).reason is R.LOW_CONFIDENCE                 # single very low turn
    assert not p.check(_conv(T(conf=0.9), T(conf=0.5))).escalate                  # one mediocre turn is fine
    assert p.check(_conv(T(conf=0.55), T(conf=0.5))).reason is R.LOW_CONFIDENCE   # sustained doubt


# ------------------------------------------------------------------ TODO 2: clarify vs assume
def test_clarify_asks_only_high_impact_ambiguity_and_discloses_assumptions():
    d = lab.decide_clarification([
        lab.Slot("account", {"checking": 0.5, "savings": 0.5}, impact="high"),
        lab.Slot("amount", {"$50": 0.7, "$500": 0.3}, impact="high"),
        lab.Slot("chart", {"bar": 0.4, "line": 0.35}, impact="low", default="bar"),
        lab.Slot("currency", {"USD": 0.95}, impact="high"),
    ], threshold=0.8, max_questions=1)
    assert d.action == "ask"
    assert d.questions == ["Which account did you mean: checking or savings?"]  # highest (1-p) first, only one
    assert d.values == {"currency": "USD"}
    assert d.assumptions == {"chart": "bar"}


def test_clarify_proceeds_when_nothing_material_is_ambiguous():
    d = lab.decide_clarification([lab.Slot("region", {"EMEA": 0.5, "APAC": 0.5}, impact="low"),
                                  lab.Slot("year", {"2025": 0.9}, impact="high")])
    assert d.action == "proceed" and d.questions == []
    assert d.assumptions == {"region": "EMEA"} and d.values == {"year": "2025"}
    open_q = lab.decide_clarification([lab.Slot("destination", {}, impact="high")])
    assert open_q.questions == ["What destination should I use?"]


# ------------------------------------------------------------------ TODO 3: handoff packet
def _escalated_conv():
    return _conv(T("Refund order A-1, my card is 4111-1111-1111-1234, email me at x@y.com", conf=0.7,
                   tools=[ok("lookup_order")]),
                 T("hello??", conf=0.5, tools=[bad("refund_api"), bad("refund_api")]))


def test_handoff_uses_recorded_state_and_llm_only_for_narrative():
    conv = _escalated_conv()
    d = lab.EscalationPolicy().check(conv)
    llm = ScriptedLLM([json.dumps({"customer_goal": "Refund for A-1 to card 4111111111111234",
                                   "needs_human": "Process refund manually", "agent_recommendation": "Refund in full",
                                   "steps_taken": ["invented step"]})])
    p = lab.build_handoff(conv, d, summarizer=llm)
    assert p.reason is R.REPEATED_FAILURE
    assert p.steps_taken == ["lookup_order: ok - fine", "refund_api: FAILED - HTTP 503",
                             "refund_api: FAILED - HTTP 503"]           # from tool records, not the LLM
    assert p.verified_facts == {"order_id": "A-1"}
    assert p.needs_human == "Process refund manually"
    assert "4111111111111234" not in p.customer_goal and "****1234" in p.customer_goal
    assert p.transcript_ref.endswith("tr-1")
    sent = llm.calls[0]["messages"][-1]["content"]
    assert "x@y.com" not in sent and "4111-1111-1111-1234" not in sent   # PII never reaches the summarizer


def test_handoff_falls_back_when_summary_is_invalid_and_redacts():
    conv = _escalated_conv()
    d = lab.EscalationPolicy().check(conv)
    p = lab.build_handoff(conv, d, summarizer=ScriptedLLM(["Sure! Here's a summary: the user wants money"]))
    assert p.needs_human == d.detail and p.agent_recommendation is None
    assert "x@y.com" not in p.customer_goal and "[EMAIL]" in p.customer_goal
    with pytest.raises(ValueError):
        lab.build_handoff(conv, lab.EscalationDecision(False))


# ------------------------------------------------------------------ TODO 4 + 5: feedback -> eval cases
def _store():
    fb = lab.FeedbackStore()
    fb.log_trace("t1", "How do I return an item?", "Returns are not possible.", "returns")
    fb.log_trace("t2", "how do I RETURN an item", "No returns.", "returns")
    fb.log_trace("t3", "Where is my order?", "Tomorrow.", "tracking")
    fb.log_trace("t4", "Cancel my plan", "Cancelled.", "billing")
    return fb


def test_feedback_validation():
    fb = _store()
    with pytest.raises(KeyError):
        fb.record_explicit("nope", -1)
    with pytest.raises(ValueError):
        fb.record_explicit("t1", 5)
    with pytest.raises(ValueError):
        fb.record_explicit("t1", -1, reason="meh")
    fb.record_explicit("t1", -1, "inaccurate", "mail me at bob@corp.com")
    assert "bob@corp.com" not in fb.explicit[-1]["comment"]


def test_negative_feedback_becomes_deduped_prioritised_eval_cases():
    fb = _store()
    fb.record_explicit("t1", -1, "inaccurate")
    fb.record_explicit("t2", -1, "unhelpful")
    fb.record_implicit("t2", "escalated")
    fb.record_explicit("t3", +1)                       # positive: no case
    fb.record_implicit("t4", "undo")
    cases = fb.to_eval_cases()
    assert [c.input for c in cases] == ["How do I return an item?", "Cancel my plan"]
    top = cases[0]
    assert top.trace_ids == ["t1", "t2"]
    assert top.signals == {"thumbs_down": 2, "escalated": 1}
    assert top.reason_codes == ["inaccurate", "unhelpful"]
    assert top.status == "needs_label" and top.expected_behavior is None
    assert top.case_id.startswith("ev-") and len(top.case_id) == 13
    assert fb.negative_rate_by_intent() == {"returns": 1.0, "tracking": 0.0}
