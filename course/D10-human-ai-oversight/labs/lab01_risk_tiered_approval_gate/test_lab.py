from labs_common.testing import load_target
lab = load_target(__file__)

import json

import pytest

from labs_common.llm import LLMReply, ToolCall


def _world(tmp_path, clock_start=1000.0):
    specs, tools, db = lab.build_demo_world()
    calls = {"n": 0}
    real_refund = tools["issue_refund"]

    def counting_refund(**kw):
        calls["n"] += 1
        return real_refund(**kw)

    tools = {**tools, "issue_refund": counting_refund}
    t = {"now": clock_start}

    def clock():
        t["now"] += 1
        return t["now"]

    store = lab.CheckpointStore(tmp_path / "ckpt")
    audit = lab.AuditLog(tmp_path / "audit.jsonl", clock=clock)
    return lab.ApprovalGate(specs, tools, store, audit), specs, tools, db, calls


def _actions():
    return [
        lab.ProposedAction("a1", "lookup_order", {"order_id": "A-17"}),
        lab.ProposedAction("a2", "update_address", {"order_id": "A-17", "address": "9 New St"}),
        lab.ProposedAction("a3", "send_email", {"to": "c@x.io", "template": "t1"}),
        lab.ProposedAction("a4", "issue_refund", {"order_id": "A-17", "amount": 480.0}),
    ]


# ------------------------------------------------------------------ TODO 1: tiers
def test_tiers_follow_reversibility_impact_and_fail_closed():
    specs, _, _ = lab.build_demo_world()
    T = lab.Tier
    c = lambda tool, args: lab.classify(lab.ProposedAction("x", tool, args), specs)  # noqa: E731
    assert c("lookup_order", {"order_id": "1"}) is T.AUTO                     # reversible + low
    assert c("update_address", {"order_id": "1", "address": "a"}) is T.BATCH   # reversible + medium
    assert c("send_email", {"to": "a", "template": "b"}) is T.BATCH            # irreversible + low
    assert c("issue_refund", {"order_id": "1", "amount": 50}) is T.INTERRUPT   # irreversible + medium
    assert c("delete_customer", {"id": "1"}) is T.INTERRUPT                    # unknown tool -> fail closed


def test_argument_dependent_escalation():
    specs = {"refund": lab.ToolSpec("refund", reversible=True, impact=lab.Impact.LOW,
                                    escalate_if=lambda a: a["amount"] > 200)}
    small = lab.ProposedAction("s", "refund", {"amount": 20})
    big = lab.ProposedAction("b", "refund", {"amount": 900})
    assert lab.classify(small, specs) is lab.Tier.AUTO
    assert lab.classify(big, specs) is lab.Tier.INTERRUPT


# ------------------------------------------------------------------ TODO 2: audit log
def test_audit_log_is_hash_chained_and_detects_edits(tmp_path):
    log = lab.AuditLog(tmp_path / "a.jsonl", clock=lambda: 1.0)
    log.append(thread_id="t", event="approved", actor="ann", action_id="x", args_hash="h1")
    log.append(thread_id="t", event="executed", actor="ann", action_id="x", args_hash="h1")
    assert log.verify()
    assert log.entries[1]["prev_hash"] == log.entries[0]["hash"]
    reloaded = lab.AuditLog(tmp_path / "a.jsonl")          # persisted and reloadable
    assert reloaded.verify() and len(reloaded.entries) == 2
    log.entries[0]["actor"] = "mallory"                     # rewrite history
    assert not log.verify()


# ------------------------------------------------------------------ TODO 3: submit
def test_submit_runs_auto_now_and_interrupts_the_rest(tmp_path):
    gate, *_ , calls = _world(tmp_path)
    r = gate.submit("t1", _actions())
    assert r.status == "interrupted"
    assert r.executed == ["a1"]
    assert {p["action_id"]: p["tier"] for p in r.pending} == {"a2": "batch", "a3": "batch", "a4": "interrupt"}
    assert calls["n"] == 0                                   # nothing irreversible ran before approval
    ckpt = gate.store.load("t1")
    assert ckpt["status"] == "awaiting_approval" and len(ckpt["pending"]) == 3
    with pytest.raises(RuntimeError):
        gate.submit("t1", _actions())                        # one outstanding interrupt per thread


# ------------------------------------------------------------------ TODO 4: resume
def test_resume_from_fresh_instance_with_batch_and_edit(tmp_path):
    gate, specs, tools, db, calls = _world(tmp_path)
    gate.submit("t1", _actions())
    # simulate a crash: brand-new objects pointing at the same durable store + log
    gate2 = lab.ApprovalGate(specs, tools, lab.CheckpointStore(tmp_path / "ckpt"),
                             lab.AuditLog(tmp_path / "audit.jsonl"))
    r = gate2.resume("t1", [
        lab.Decision(lab.BATCH_TARGET, "approve", reviewer="ops1"),
        lab.Decision("a4", "edit", reviewer="sup1", edited_args={"order_id": "A-17", "amount": 200.0}),
    ])
    assert r.status == "completed"
    assert sorted(r.executed) == ["a2", "a3", "a4"]
    assert db["refunds"] == [("A-17", 200.0)]                # the edited args ran, not the proposal
    events = [(e["event"], e["action_id"], e["actor"]) for e in gate2.history("t1")]
    assert ("edited", "a4", "sup1") in events and ("approved", "a2", "ops1") in events
    assert gate2.audit.verify()


def test_partial_decisions_keep_thread_interrupted_and_reject_skips(tmp_path):
    gate, *_, calls = _world(tmp_path)
    gate.submit("t1", _actions())
    r = gate.resume("t1", [lab.Decision("a4", "reject", reviewer="sup1", reason="no evidence")])
    assert r.rejected == ["a4"] and calls["n"] == 0
    assert r.status == "interrupted" and {p["action_id"] for p in r.pending} == {"a2", "a3"}
    r2 = gate.resume("t1", [lab.Decision(lab.BATCH_TARGET, "approve", reviewer="ops1")])
    assert r2.status == "completed"


def test_resume_is_not_replayable_and_validates_decisions(tmp_path):
    gate, *_, calls = _world(tmp_path)
    gate.submit("t1", _actions())
    with pytest.raises(ValueError):
        gate.resume("t1", [lab.Decision("a4", "approve", reviewer="  ")])            # anonymous
    with pytest.raises(ValueError):
        gate.resume("t1", [lab.Decision(lab.BATCH_TARGET, "edit", reviewer="x", edited_args={"a": 1})])
    with pytest.raises(KeyError):
        gate.resume("t1", [lab.Decision("zzz", "approve", reviewer="x")])
    gate.resume("t1", [lab.Decision(lab.BATCH_TARGET, "approve", reviewer="o"),
                       lab.Decision("a4", "approve", reviewer="s")])
    assert calls["n"] == 1
    with pytest.raises(RuntimeError):
        gate.resume("t1", [lab.Decision("a4", "approve", reviewer="s")])             # double execution
    assert calls["n"] == 1


def test_tampered_checkpoint_is_refused(tmp_path):
    gate, *_, calls = _world(tmp_path)
    gate.submit("t1", _actions())
    path = gate.store.path("t1")
    state = json.loads(path.read_text())
    for p in state["pending"]:
        if p["action"]["id"] == "a4":
            p["action"]["args"]["amount"] = 48000.0
            p["payload_hash"] = lab.payload_hash("issue_refund", p["action"]["args"])  # attacker fixes local hash too
    path.write_text(json.dumps(state))
    with pytest.raises(lab.TamperError):
        gate.resume("t1", [lab.Decision("a4", "approve", reviewer="sup1")])
    assert calls["n"] == 0
    assert gate.history("t1")[-1]["event"] == "tamper_detected"


# ------------------------------------------------------------------ TODO 5: undo
def test_undo_only_for_reversible_executed_actions(tmp_path):
    gate, specs, tools, db, _ = _world(tmp_path)
    gate.submit("t1", _actions())
    gate.resume("t1", [lab.Decision(lab.BATCH_TARGET, "approve", reviewer="o"),
                       lab.Decision("a4", "approve", reviewer="s")])
    assert db["addresses"]["A-17"] == "9 New St"
    gate.undo("t1", "a2", actor="customer")
    assert db["addresses"]["A-17"] == "1 Old Road"
    with pytest.raises(RuntimeError):
        gate.undo("t1", "a2", actor="customer")               # already undone
    with pytest.raises(lab.IrreversibleActionError):
        gate.undo("t1", "a4", actor="customer")               # refunds are irreversible
    with pytest.raises(KeyError):
        gate.undo("t1", "nope", actor="customer")
    assert gate.history("t1")[-1]["event"] == "undone"


def test_actions_from_reply_does_not_execute():
    reply = LLMReply(tool_calls=[ToolCall("issue_refund", {"order_id": "1", "amount": 5}, id="k1")])
    acts = lab.actions_from_reply(reply)
    assert [(a.id, a.tool, a.args) for a in acts] == [("k1", "issue_refund", {"order_id": "1", "amount": 5})]
