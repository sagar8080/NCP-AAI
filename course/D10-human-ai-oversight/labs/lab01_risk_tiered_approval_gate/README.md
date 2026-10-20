---
id: D10-LAB01
title: "Risk-tiered approval gate with durable interrupts, audit trail and undo"
subtopics: [D10.1, D10.2, D10.8, D10.10, D10.11]
minutes: 60
live: optional
---
# Lab 1 · Risk-tiered approval gate with durable interrupts, audit trail and undo

## Goal
Build the component that sits between an agent's **proposed** tool calls and their **execution**:

```text
LLM tool calls ─► classify ─► AUTO ────────────────────────────► execute ─► audit
                          ├─► BATCH ─────┐
                          └─► INTERRUPT ─┴─► checkpoint (status=awaiting_approval)
                                               │   process may crash / scale to zero here
                                               ▼
                   new instance ─► resume(decisions) ─► verify payload hash ─► approve | edit | reject
                                                                               ─► execute ─► audit
                                            undo(action) ─► compensator (reversible only) ─► audit
```

By the end you will have:

* a tiering policy based on **reversibility × impact**, with argument-dependent escalation (a $20 refund and a $2,000 refund are not the same action) that **fails closed** for unknown tools;
* one outstanding interrupt per thread, persisted in a durable **checkpoint store**, and resumable from a **fresh process**;
* **approve / edit / reject** decisions, with a batch decision covering all medium-risk items (to limit approval fatigue);
* a **hash-chained, append-only audit log**, and an executor that refuses to run a payload that differs from what the approver saw;
* **undo** through compensating actions, refused for irreversible tools.

## Exam mapping
* D10.1: why an approval gate must *interrupt and checkpoint* instead of blocking a thread, and why a resumed run must not replay side effects.
* D10.2 / D10.10: choosing in-the-loop, batched or on-the-loop oversight per action, based on reversibility and impact. Approving everything leads to rubber-stamping.
* D10.8: undo and override exist only for reversible actions. Irreversible ones need a gate *before* they run.
* D10.11: a real audit trail names a person, stores the hash of the exact payload shown, and is tamper-evident.
* D1.10 (cross-domain): side-effect classification of tools is what makes tiering possible.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D10-human-ai-oversight/labs/lab01_risk_tiered_approval_gate
```

## Steps
1. **TODO 1: `classify`.** Unknown tool → `INTERRUPT`. Apply `escalate_if(args)` → HIGH. HIGH → `INTERRUPT`. Irreversible+MEDIUM → `INTERRUPT`. Irreversible+LOW → `BATCH`. Reversible+MEDIUM → `BATCH`. Reversible+LOW → `AUTO`.
2. **TODO 2a/2b: `AuditLog.append` / `verify`.** Each entry has `seq, ts, thread_id, event, actor, action_id, tool, args_hash, detail, prev_hash`, plus `hash = _digest(entry)`. The first `prev_hash` is `GENESIS`. Mirror each entry to JSONL when a path is given. `verify()` recomputes every hash and link.
3. **TODO 3: `ApprovalGate.submit`.** Refuse the call if the thread is already awaiting approval. Audit `classified` for every action. Execute `AUTO` actions now (actor `policy:auto`). For all others, append a pending request that holds the `payload_hash`, and audit `approval_requested` (this entry records what the human will see). Save the checkpoint, and return `interrupted` with the pending requests.
4. **TODO 4: `ApprovalGate.resume`.** Load the checkpoint. Raise `KeyError` if the thread is unknown, and `RuntimeError` if it is not awaiting approval (this stops double execution). Validate the decisions: every one needs a named reviewer, targets must be known, and a batch decision cannot be an `edit`. For each pending item, find its decision (an individual decision beats the batch one). Recompute the payload hash and compare it with the one in the `approval_requested` audit entry, raising `TamperError` on a mismatch. Then apply the decision: approve, edit (execute the edited args and log both hashes) or reject. Items without a decision stay pending.
5. **TODO 5: `ApprovalGate.undo`.** Look up the executed record. Raise `RuntimeError` if it was already undone, and `IrreversibleActionError` if the tool has no compensator. Otherwise run the compensator with `(args, result)`, mark the record undone, audit `undone` and save.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D10-human-ai-oversight/labs/lab01_risk_tiered_approval_gate   # your work
python -m pytest D10-human-ai-oversight/labs/lab01_risk_tiered_approval_gate                      # reference
cd D10-human-ai-oversight/labs/lab01_risk_tiered_approval_gate && PYTHONPATH=../../.. python solution.py
```
The demo shows two reads/notes auto-executed, a batch of medium-risk items, and a $480 refund interrupted and edited down to $200 by a supervisor. The resume runs from a *new* gate instance. After that, the demo undoes the note, refuses to undo the e-mail, and prints the audit trail and its integrity check.

## Live mode
With `NVIDIA_API_KEY` set (or `NIM_BASE_URL=http://localhost:8000/v1`), a real model proposes the tool calls, and you act as the reviewer at an `input()` prompt. Things to observe:
* The model does **not** decide the tier. Even if it calls `issue_refund` with a huge amount "because the customer is upset", the policy interrupts it.
* Models often propose *more* actions than needed, such as an extra e-mail. Batching keeps that from turning into five separate prompts.

**LangGraph equivalent.** In production you would probably build this on LangGraph. Put `interrupt({...payload...})` inside the tool node, compile the graph with a durable checkpointer (for example `PostgresSaver`), call it with `{"configurable": {"thread_id": ...}}`, and resume with `graph.invoke(Command(resume=decision), config)`. Remember that the node **re-runs from its start** on resume, so any side effect placed before `interrupt()` runs twice. **NeMo Agent Toolkit equivalent:** a function calls `Context.get().user_interaction_manager.prompt_user_input(HumanPromptBinary(...)/HumanPromptText(...))`, as the `hitl_approval_tool` in the toolkit's `examples/HITL/por_to_jiratickets` does.

## Checkpoints
1. Why does `classify` return `INTERRUPT` for a tool that is not in `specs`, instead of `AUTO`?
2. The approver saw `amount=480`, and someone edited the checkpoint to `48000` *and* updated the checkpoint's own hash. Why does the gate still catch it?
3. What would go wrong if `resume` executed the approved actions but crashed before saving the checkpoint? How do idempotency keys on the downstream API (D2.4) close that gap?
4. Why can't a batch decision be an `edit`?
5. A reviewer approves 300 batch items in 40 seconds. Which metric from the audit log shows this, and what would you change?

## Stretch goals
* Add an approval **expiry**. A request older than N minutes fails closed (auto-reject and notify), and the expiry is audited.
* Add **two-person approval** for payments above a threshold: two distinct reviewers are required.
* Record per-reviewer decision latency and approval rate from the audit log to detect rubber-stamping.
* Port the gate to LangGraph with `interrupt()` + `SqliteSaver`, and confirm that resume survives a process restart.
