from labs_common.testing import load_target
lab = load_target(__file__)

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall  # noqa: E402


def route(worker, task="t", answer=None, id_="x"):
    args = {"worker": worker, "task": task}
    if answer is not None:
        args["answer"] = answer
    return LLMReply(None, [ToolCall("route", args, id_)])


def test_intent_router_picks_one_branch_and_falls_back_when_unsure():
    team = lab.make_specialists()
    assert lab.route_intent("My login shows an error", team, "generalist") == "tech"
    assert lab.route_intent("Refund my invoice please", team, "generalist") == "billing"
    assert lab.route_intent("Tell me a joke", team, "generalist") == "generalist"
    # a multi-intent request still yields exactly ONE branch: the router's limitation
    assert lab.route_intent("refund invoice and where is my package", team, "generalist") == "billing"
    assert lab.route_intent("refund", team, "generalist", min_hits=2) == "generalist"


def test_route_tool_constrains_workers_with_an_enum():
    team = lab.make_specialists()
    fn = lab.make_route_tool(team)["function"]
    params = fn["parameters"]
    assert fn["name"] == "route"
    assert params["properties"]["worker"]["enum"] == ["billing", "shipping", "tech", "FINISH"]
    assert set(params["required"]) == {"worker", "task"}
    assert params["additionalProperties"] is False
    assert "invoices, refunds" in fn["description"]


def test_supervisor_delegates_and_isolates_worker_context():
    team = lab.make_specialists()
    llm = ScriptedLLM([route("billing", "Refund INV-7", id_="a"),
                       route("shipping", "Track 1Z999", id_="b"),
                       route("FINISH", "done", answer="All sorted.", id_="c")])
    user_request = "SECRET-CONTEXT: I was charged twice and my package is late"
    r = lab.run_supervisor(llm, user_request, team)
    assert r.stop_reason == "finish" and r.answer == "All sorted."
    assert r.llm_calls == 3
    assert [t for t in r.trace if t != "supervisor"] == ["billing", "shipping"]
    # context isolation: the worker received the focused sub-task, not the conversation
    assert team[0].seen == ["Refund INV-7"]
    assert all("SECRET-CONTEXT" not in s for s in team[0].seen + team[1].seen)
    # results flow back to the supervisor as tool messages with the matching id
    third_call_msgs = llm.calls[2]["messages"]
    assert third_call_msgs[-1] == {"role": "tool", "tool_call_id": "b",
                                   "content": "Package 1Z999 is out for delivery, ETA today 6pm."}


def test_supervisor_recovers_from_invalid_worker_and_is_bounded():
    team = lab.make_specialists()
    llm = ScriptedLLM([route("legal", id_="a"), route("FINISH", answer="ok", id_="b")])
    r = lab.run_supervisor(llm, "q", team)
    assert r.answer == "ok"
    err = llm.calls[1]["messages"][-1]["content"]
    assert err.startswith("ERROR: unknown worker 'legal'")

    looping = ScriptedLLM([route("tech", "again")], loop=True)
    r2 = lab.run_supervisor(looping, "q", lab.make_specialists(), max_turns=4)
    assert r2.stop_reason == "max_turns" and r2.llm_calls == 4


def _agent(name, script, peers):
    return lab.SwarmAgent(name, ScriptedLLM(script, loop=True), f"{name} instructions", peers)


def test_swarm_hands_off_over_a_shared_history_without_a_coordinator():
    agents = {
        "triage": _agent("triage", [LLMReply(None, [ToolCall("transfer_to_billing", {}, "h")])], ["billing"]),
        "billing": _agent("billing", ["Refund issued."], ["triage"]),
    }
    r = lab.run_swarm(agents, "triage", "double charge on INV-7")
    assert r.stop_reason == "answered" and r.answer == "Refund issued."
    assert r.trace == ["triage", "billing"] and r.llm_calls == 2        # no supervisor calls
    billing_view = agents["billing"].llm.calls[0]["messages"]
    assert billing_view[0]["content"].startswith("You are billing.")
    # shared blackboard: billing sees the user's original message and triage's handoff
    assert any(m.get("content") == "double charge on INV-7" for m in billing_view)
    assert any(m.get("content") == "transferred to billing" for m in billing_view)
    # tools offered are the agent's handoffs only
    assert [t["function"]["name"] for t in agents["billing"].llm.calls[0]["tools"]] == ["transfer_to_triage"]


def test_swarm_ping_pong_is_stopped_and_illegal_handoffs_are_refused():
    agents = {
        "a": _agent("a", [LLMReply(None, [ToolCall("transfer_to_b", {})])], ["b"]),
        "b": _agent("b", [LLMReply(None, [ToolCall("transfer_to_a", {})])], ["a"]),
    }
    r = lab.run_swarm(agents, "a", "hi", max_handoffs=3)
    assert r.stop_reason == "max_handoffs"
    assert r.trace == ["a", "b", "a", "b"]

    agents2 = {
        "a": lab.SwarmAgent("a", ScriptedLLM([LLMReply(None, [ToolCall("transfer_to_z", {}, "q")]), "handled myself"]),
                            "", ["b"]),
        "b": _agent("b", ["never"], ["a"]),
    }
    r2 = lab.run_swarm(agents2, "a", "hi")
    assert r2.answer == "handled myself" and r2.trace == ["a", "a"]
    assert agents2["a"].llm.calls[1]["messages"][-1]["content"] == "ERROR: cannot transfer to z"
