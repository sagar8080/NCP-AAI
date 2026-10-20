"""Lab D10-01 · Risk-tiered approval gate with durable interrupts, audit trail and undo.

The gate sits between an agent's *proposed* tool calls and their execution:

    LLM tool calls ──► classify() ──► AUTO ───────────────► execute + audit
                                 ├─► BATCH ─┐
                                 └─► INTERRUPT ┴─► checkpoint ─► (process may die) ─► resume(decisions)
                                                                  human approves / edits / rejects
                                                                  ─► verify payload hash ─► execute + audit

Concepts exercised (D10.1, D10.2, D10.8, D10.10, D10.11):
* risk tiers from reversibility x impact, argument-dependent escalation, fail-closed for unknown tools
* interrupt -> persist checkpoint -> resume from a *different* process/instance (durability)
* approve / edit / reject decisions with a named reviewer
* hash-chained, append-only audit log; the executor verifies the payload the approver saw
* undo via compensating actions, only for reversible actions

Offline demo:  python solution.py
Live demo:     NVIDIA_API_KEY=nvapi-... python solution.py   (a real model proposes the tool calls)
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, get_llm, live_mode


# --------------------------------------------------------------------------- policy model
class Impact(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Tier(str, Enum):
    AUTO = "auto"            # execute now, log, audit later (human-on-the-loop)
    BATCH = "batch"          # queue; one human decision can cover the whole batch
    INTERRUPT = "interrupt"  # pause; a human must decide on this specific action (human-in-the-loop)


BATCH_TARGET = "batch"  # Decision.target value that applies to every BATCH-tier item


Compensator = Callable[[dict[str, Any], Any], Any]   # (original_args, original_result) -> undo result


@dataclass(frozen=True)
class ToolSpec:
    """Side-effect classification for one tool (this is the D1.10 tool-schema work, reused for oversight)."""
    name: str
    reversible: bool
    impact: Impact
    compensator: Compensator | None = None                     # how to undo it (reversible tools only)
    escalate_if: Callable[[dict[str, Any]], bool] | None = None  # args that make this call HIGH impact


@dataclass
class ProposedAction:
    id: str
    tool: str
    args: dict[str, Any]


@dataclass
class Decision:
    """A human reviewer's decision on one pending action (or on the whole batch)."""
    target: str                       # action id, or BATCH_TARGET
    type: str                         # "approve" | "edit" | "reject"
    reviewer: str
    edited_args: dict[str, Any] | None = None
    reason: str = ""


@dataclass
class RunResult:
    status: str                                            # "completed" | "interrupted"
    executed: list[str] = field(default_factory=list)      # action ids executed during THIS call
    pending: list[dict[str, Any]] = field(default_factory=list)   # approval requests still open
    rejected: list[str] = field(default_factory=list)      # action ids rejected during THIS call


class TamperError(RuntimeError):
    """The payload about to run differs from the payload the approver was shown."""


class IrreversibleActionError(RuntimeError):
    """Undo was requested for an action that has no compensating action."""


def payload_hash(tool: str, args: dict[str, Any]) -> str:
    """Canonical SHA-256 of (tool, args): key order and whitespace do not change it."""
    blob = json.dumps({"tool": tool, "args": args}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def actions_from_reply(reply: LLMReply) -> list[ProposedAction]:
    """Turn the model's tool calls into proposals. Nothing executes here."""
    return [ProposedAction(id=tc.id, tool=tc.name, args=dict(tc.arguments)) for tc in reply.tool_calls]


# --------------------------------------------------------------------------- TODO 1
def classify(action: ProposedAction, specs: dict[str, ToolSpec]) -> Tier:
    """Map an action to an oversight tier.

    Rules (reversibility x impact):
      unknown tool                      -> INTERRUPT   (fail closed: never auto-run what you cannot classify)
      escalate_if(args) is True         -> treat impact as HIGH
      HIGH impact                       -> INTERRUPT
      irreversible + MEDIUM             -> INTERRUPT
      irreversible + LOW                -> BATCH
      reversible + MEDIUM               -> BATCH
      reversible + LOW                  -> AUTO
    """
    spec = specs.get(action.tool)
    if spec is None:
        return Tier.INTERRUPT
    impact = spec.impact
    if spec.escalate_if is not None and spec.escalate_if(action.args):
        impact = Impact.HIGH
    if impact is Impact.HIGH:
        return Tier.INTERRUPT
    if not spec.reversible:
        return Tier.INTERRUPT if impact is Impact.MEDIUM else Tier.BATCH
    return Tier.BATCH if impact is Impact.MEDIUM else Tier.AUTO


# --------------------------------------------------------------------------- checkpoints (given)
class CheckpointStore:
    """Durable per-thread state: one JSON file per thread_id, written atomically.

    Plays the role of a LangGraph checkpointer (SqliteSaver/PostgresSaver): the process holding
    the interrupt may die; any instance pointed at the same store can resume the thread.
    """

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, thread_id: str) -> Path:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in thread_id)
        return self.root / f"{safe}.json"

    def save(self, thread_id: str, state: dict[str, Any]) -> None:
        tmp = self.path(thread_id).with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, sort_keys=True))
        os.replace(tmp, self.path(thread_id))           # atomic on POSIX: no half-written checkpoints

    def load(self, thread_id: str) -> dict[str, Any] | None:
        p = self.path(thread_id)
        return json.loads(p.read_text()) if p.exists() else None


# --------------------------------------------------------------------------- TODO 2
class AuditLog:
    """Append-only, hash-chained log of every policy and human decision.

    Each entry carries prev_hash and its own hash over (all fields except hash), so editing or
    deleting any historic entry breaks verify(). Optionally mirrored to a JSONL file.
    """

    GENESIS = "0" * 64

    def __init__(self, path: str | Path | None = None, clock: Callable[[], float] = time.time):
        self.path = Path(path) if path else None
        self.clock = clock
        self.entries: list[dict[str, Any]] = []
        if self.path and self.path.exists():
            self.entries = [json.loads(line) for line in self.path.read_text().splitlines() if line.strip()]

    @staticmethod
    def _digest(entry: dict[str, Any]) -> str:
        body = {k: v for k, v in entry.items() if k != "hash"}
        return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def append(self, *, thread_id: str, event: str, actor: str, action_id: str | None = None,
               tool: str | None = None, args_hash: str | None = None,
               detail: dict[str, Any] | None = None) -> dict[str, Any]:
        """Append one entry with keys seq, ts, thread_id, event, actor, action_id, tool, args_hash,
        detail, prev_hash (GENESIS for the first entry) and hash = _digest(entry). Return it."""
        entry: dict[str, Any] = {
            "seq": len(self.entries),
            "ts": self.clock(),
            "thread_id": thread_id,
            "event": event,
            "actor": actor,                      # "policy:auto" or a named human - never anonymous
            "action_id": action_id,
            "tool": tool,
            "args_hash": args_hash,
            "detail": detail or {},
            "prev_hash": self.entries[-1]["hash"] if self.entries else self.GENESIS,
        }
        entry["hash"] = self._digest(entry)
        self.entries.append(entry)
        if self.path:
            with self.path.open("a") as f:
                f.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def verify(self) -> bool:
        """True iff seq is 0..n-1, each prev_hash links to the previous hash, and each hash recomputes."""
        prev = self.GENESIS
        for i, e in enumerate(self.entries):
            if e.get("seq") != i or e.get("prev_hash") != prev or e.get("hash") != self._digest(e):
                return False
            prev = e["hash"]
        return True

    def for_thread(self, thread_id: str) -> list[dict[str, Any]]:
        return [e for e in self.entries if e["thread_id"] == thread_id]


# --------------------------------------------------------------------------- the gate
class ApprovalGate:
    def __init__(self, specs: dict[str, ToolSpec], tools: dict[str, Callable[..., Any]],
                 store: CheckpointStore, audit: AuditLog):
        self.specs = specs
        self.tools = tools
        self.store = store
        self.audit = audit

    # ---------------------------------------------------------------- helpers (given)
    def _execute(self, thread_id: str, action_id: str, tool: str, args: dict[str, Any],
                 state: dict[str, Any], actor: str) -> None:
        if tool not in self.tools:
            raise KeyError(f"no implementation registered for tool {tool!r}")
        result = self.tools[tool](**args)
        spec = self.specs.get(tool)
        state["executed"].append({
            "action_id": action_id, "tool": tool, "args": args, "result": result,
            "reversible": bool(spec and spec.reversible and spec.compensator), "undone": False,
        })
        self.audit.append(thread_id=thread_id, event="executed", actor=actor, action_id=action_id,
                          tool=tool, args_hash=payload_hash(tool, args))

    def _approved_hash(self, thread_id: str, action_id: str) -> str | None:
        """The hash recorded in the append-only log when approval was requested (what the human saw)."""
        for e in self.audit.for_thread(thread_id):
            if e["event"] == "approval_requested" and e["action_id"] == action_id:
                return e["args_hash"]
        return None

    # ---------------------------------------------------------------- TODO 3
    def submit(self, thread_id: str, actions: list[ProposedAction]) -> RunResult:
        """Classify every proposed action. AUTO ones run now; the rest become approval requests.

        If anything needs a human, persist a checkpoint with status 'awaiting_approval' and return
        status 'interrupted'. A thread may have only one outstanding interrupt.
        """
        state = self.store.load(thread_id)
        if state and state["status"] == "awaiting_approval":
            raise RuntimeError(f"thread {thread_id} already has an outstanding approval request")
        if state is None:
            state = {"thread_id": thread_id, "status": "running", "pending": [], "executed": [], "rejected": []}

        result = RunResult(status="completed")
        for a in actions:
            tier = classify(a, self.specs)
            h = payload_hash(a.tool, a.args)
            self.audit.append(thread_id=thread_id, event="classified", actor="policy", action_id=a.id,
                              tool=a.tool, args_hash=h, detail={"tier": tier.value})
            if tier is Tier.AUTO:
                self._execute(thread_id, a.id, a.tool, a.args, state, actor="policy:auto")
                result.executed.append(a.id)
            else:
                req = {"action": {"id": a.id, "tool": a.tool, "args": a.args},
                       "tier": tier.value, "payload_hash": h}
                state["pending"].append(req)
                self.audit.append(thread_id=thread_id, event="approval_requested", actor="policy",
                                  action_id=a.id, tool=a.tool, args_hash=h, detail={"tier": tier.value})

        state["status"] = "awaiting_approval" if state["pending"] else "completed"
        self.store.save(thread_id, state)
        if state["pending"]:
            result.status = "interrupted"
            result.pending = [self._request_view(p) for p in state["pending"]]
        return result

    @staticmethod
    def _request_view(p: dict[str, Any]) -> dict[str, Any]:
        a = p["action"]
        return {"action_id": a["id"], "tool": a["tool"], "args": a["args"],
                "tier": p["tier"], "payload_hash": p["payload_hash"]}

    # ---------------------------------------------------------------- TODO 4
    def resume(self, thread_id: str, decisions: list[Decision]) -> RunResult:
        """Apply human decisions to a checkpointed thread. Works from a fresh gate instance.

        * unknown thread -> KeyError; thread not awaiting approval -> RuntimeError (no double execution)
        * every decision needs a non-empty reviewer (ValueError); unknown targets -> KeyError
        * a BATCH_TARGET decision covers all BATCH-tier items that have no individual decision;
          it cannot be an 'edit' (ValueError)
        * before running an approved/edited action, verify the checkpointed payload still hashes to
          the value logged at approval_requested time -> TamperError otherwise
        * pending items without a decision stay pending (status remains 'interrupted')
        """
        state = self.store.load(thread_id)
        if state is None:
            raise KeyError(f"unknown thread {thread_id}")
        if state["status"] != "awaiting_approval":
            raise RuntimeError(f"thread {thread_id} is {state['status']}; nothing to resume")

        pending_ids = {p["action"]["id"] for p in state["pending"]}
        by_target: dict[str, Decision] = {}
        for d in decisions:
            if not d.reviewer or not d.reviewer.strip():
                raise ValueError("every decision must name the human reviewer (accountability)")
            if d.type not in {"approve", "edit", "reject"}:
                raise ValueError(f"unknown decision type {d.type!r}")
            if d.target == BATCH_TARGET:
                if d.type == "edit":
                    raise ValueError("a batch decision cannot edit arguments; edit items individually")
            elif d.target not in pending_ids:
                raise KeyError(f"decision targets unknown action {d.target!r}")
            if d.type == "edit" and not d.edited_args:
                raise ValueError("an edit decision must carry edited_args")
            by_target[d.target] = d

        result = RunResult(status="completed")
        still_pending: list[dict[str, Any]] = []
        for p in state["pending"]:
            a = p["action"]
            d = by_target.get(a["id"])
            if d is None and p["tier"] == Tier.BATCH.value:
                d = by_target.get(BATCH_TARGET)
            if d is None:
                still_pending.append(p)
                continue

            current = payload_hash(a["tool"], a["args"])
            expected = self._approved_hash(thread_id, a["id"])
            if expected is None or current != expected:
                self.audit.append(thread_id=thread_id, event="tamper_detected", actor=d.reviewer,
                                  action_id=a["id"], tool=a["tool"], args_hash=current,
                                  detail={"expected": expected})
                raise TamperError(f"payload of {a['id']} changed after approval was requested")

            if d.type == "reject":
                self.audit.append(thread_id=thread_id, event="rejected", actor=d.reviewer, action_id=a["id"],
                                  tool=a["tool"], args_hash=current, detail={"reason": d.reason})
                state["rejected"].append(a["id"])
                result.rejected.append(a["id"])
                continue

            args = a["args"]
            detail: dict[str, Any] = {"reason": d.reason, "scope": "batch" if d.target == BATCH_TARGET else "item"}
            if d.type == "edit":
                args = dict(d.edited_args or {})
                detail["edited_args_hash"] = payload_hash(a["tool"], args)
            self.audit.append(thread_id=thread_id, event="approved" if d.type == "approve" else "edited",
                              actor=d.reviewer, action_id=a["id"], tool=a["tool"], args_hash=current,
                              detail=detail)
            self._execute(thread_id, a["id"], a["tool"], args, state, actor=d.reviewer)
            result.executed.append(a["id"])

        state["pending"] = still_pending
        state["status"] = "awaiting_approval" if still_pending else "completed"
        self.store.save(thread_id, state)
        if still_pending:
            result.status = "interrupted"
            result.pending = [self._request_view(p) for p in still_pending]
        return result

    # ---------------------------------------------------------------- TODO 5
    def undo(self, thread_id: str, action_id: str, actor: str) -> Any:
        """Run the compensating action for an executed, reversible action and audit it.

        KeyError if the action was never executed in this thread; RuntimeError if already undone;
        IrreversibleActionError if the tool is irreversible or has no compensator.
        """
        state = self.store.load(thread_id)
        if state is None:
            raise KeyError(f"unknown thread {thread_id}")
        rec = next((r for r in state["executed"] if r["action_id"] == action_id), None)
        if rec is None:
            raise KeyError(f"action {action_id} was not executed in thread {thread_id}")
        if rec["undone"]:
            raise RuntimeError(f"action {action_id} was already undone")
        spec = self.specs.get(rec["tool"])
        if spec is None or not spec.reversible or spec.compensator is None:
            raise IrreversibleActionError(f"{rec['tool']} cannot be undone; use a manual remediation process")
        out = spec.compensator(rec["args"], rec["result"])
        rec["undone"] = True
        self.audit.append(thread_id=thread_id, event="undone", actor=actor, action_id=action_id,
                          tool=rec["tool"], args_hash=payload_hash(rec["tool"], rec["args"]))
        self.store.save(thread_id, state)
        return out

    def history(self, thread_id: str) -> list[dict[str, Any]]:
        return self.audit.for_thread(thread_id)


# --------------------------------------------------------------------------- demo world
def build_demo_world() -> tuple[dict[str, ToolSpec], dict[str, Callable[..., Any]], dict[str, Any]]:
    """A tiny order-support backend. Returns (specs, tools, db)."""
    db: dict[str, Any] = {"notes": {}, "addresses": {"A-17": "1 Old Road"}, "refunds": [], "emails": []}

    def lookup_order(order_id: str) -> dict[str, Any]:
        return {"order_id": order_id, "total": 480.0, "status": "delivered"}

    def add_note(order_id: str, text: str) -> str:
        note_id = f"N{len(db['notes']) + 1}"
        db["notes"][note_id] = (order_id, text)
        return note_id

    def update_address(order_id: str, address: str) -> str:
        old = db["addresses"].get(order_id)
        db["addresses"][order_id] = address
        return old or ""

    def issue_refund(order_id: str, amount: float) -> str:
        db["refunds"].append((order_id, amount))
        return f"R{len(db['refunds'])}"

    def send_email(to: str, template: str) -> str:
        db["emails"].append((to, template))
        return "queued"

    specs = {
        "lookup_order": ToolSpec("lookup_order", reversible=True, impact=Impact.LOW),  # read-only
        "add_note": ToolSpec("add_note", reversible=True, impact=Impact.LOW,
                             compensator=lambda args, note_id: db["notes"].pop(note_id, None)),
        "update_address": ToolSpec("update_address", reversible=True, impact=Impact.MEDIUM,
                                   compensator=lambda args, old: update_address(args["order_id"], old)),
        "issue_refund": ToolSpec("issue_refund", reversible=False, impact=Impact.MEDIUM,
                                 escalate_if=lambda a: float(a.get("amount", 0)) > 200),
        "send_email": ToolSpec("send_email", reversible=False, impact=Impact.LOW),
    }
    tools = {"lookup_order": lookup_order, "add_note": add_note, "update_address": update_address,
             "issue_refund": issue_refund, "send_email": send_email}
    return specs, tools, db


def _tool_schemas(specs: dict[str, ToolSpec]) -> list[dict[str, Any]]:
    props = {"lookup_order": {"order_id": "string"}, "add_note": {"order_id": "string", "text": "string"},
             "update_address": {"order_id": "string", "address": "string"},
             "issue_refund": {"order_id": "string", "amount": "number"},
             "send_email": {"to": "string", "template": "string"}}
    return [{"type": "function", "function": {
        "name": n, "description": f"{n} ({'reversible' if s.reversible else 'IRREVERSIBLE'}, {s.impact.value} impact)",
        "parameters": {"type": "object", "properties": {k: {"type": t} for k, t in props[n].items()},
                       "required": list(props[n])}}} for n, s in specs.items()]


def main() -> None:
    specs, tools, db = build_demo_world()
    scripted = ScriptedLLM([LLMReply(tool_calls=[
        ToolCall("lookup_order", {"order_id": "A-17"}, id="c1"),
        ToolCall("add_note", {"order_id": "A-17", "text": "Customer reports damaged item"}, id="c2"),
        ToolCall("update_address", {"order_id": "A-17", "address": "9 New Street"}, id="c3"),
        ToolCall("send_email", {"to": "cust@example.com", "template": "refund_started"}, id="c4"),
        ToolCall("issue_refund", {"order_id": "A-17", "amount": 480.0}, id="c5"),
    ])])
    llm = get_llm() if live_mode() else scripted
    messages = [{"role": "system", "content": "You are an order-support agent. Propose ALL tool calls needed."},
                {"role": "user", "content": "Order A-17 arrived damaged. Note it, move my address to 9 New Street, "
                                            "email me at cust@example.com and refund the full $480."}]
    reply = llm.chat(messages, tools=_tool_schemas(specs))
    actions = actions_from_reply(reply)

    with tempfile.TemporaryDirectory() as tmp:
        store, audit = CheckpointStore(Path(tmp) / "ckpt"), AuditLog(Path(tmp) / "audit.jsonl")
        gate = ApprovalGate(specs, tools, store, audit)
        r1 = gate.submit("case-42", actions)
        print(f"submit -> {r1.status}; auto-executed: {r1.executed}")
        for p in r1.pending:
            print(f"  NEEDS HUMAN [{p['tier']:9}] {p['action_id']} {p['tool']}({p['args']})  hash={p['payload_hash'][:10]}")

        # --- the process can die here; a new instance resumes from the durable checkpoint ---
        gate2 = ApprovalGate(specs, tools, CheckpointStore(Path(tmp) / "ckpt"), AuditLog(Path(tmp) / "audit.jsonl"))
        interrupt_ids = [p["action_id"] for p in r1.pending if p["tier"] == "interrupt"]
        decisions = [Decision(BATCH_TARGET, "approve", reviewer="sam.ops", reason="routine batch")]
        for aid in interrupt_ids:
            if live_mode():
                ans = input(f"Approve {aid}? [y = approve / e = edit amount to 200 / n = reject] ").strip().lower()
            else:
                ans = "e"   # scripted reviewer: partial refund instead of full
            if ans == "y":
                decisions.append(Decision(aid, "approve", reviewer="lee.supervisor"))
            elif ans == "e":
                a = next(p for p in r1.pending if p["action_id"] == aid)
                decisions.append(Decision(aid, "edit", reviewer="lee.supervisor",
                                          edited_args={**a["args"], "amount": 200.0}, reason="policy cap"))
            else:
                decisions.append(Decision(aid, "reject", reviewer="lee.supervisor", reason="needs photo evidence"))
        r2 = gate2.resume("case-42", decisions)
        print(f"resume -> {r2.status}; executed: {r2.executed}; rejected: {r2.rejected}")
        print(f"refunds in backend: {db['refunds']}")

        note_exec = next((e for e in gate2.history("case-42") if e["tool"] == "add_note" and e["event"] == "executed"), None)
        if note_exec:
            gate2.undo("case-42", note_exec["action_id"], actor="cust.request")
            print(f"undid {note_exec['action_id']} (add_note); notes now: {db['notes']}")
        try:
            gate2.undo("case-42", "c4", actor="cust.request")
        except (IrreversibleActionError, KeyError) as e:
            print(f"undo send_email refused: {type(e).__name__}")

        print("\naudit trail:")
        for e in gate2.history("case-42"):
            print(f"  #{e['seq']:02} {e['event']:18} {str(e['action_id']):4} {str(e['tool']):15} by {e['actor']}")
        print(f"audit chain intact: {gate2.audit.verify()}")


if __name__ == "__main__":
    main()
