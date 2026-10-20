"""Lab D10-02 · Escalation, clarify-vs-assume, structured human handoff, and feedback -> eval cases.

Four small pieces an agent product needs around the model (D10.3, D10.5, D10.6, D10.7):

1. EscalationPolicy.check      when to hand off: user asks, policy intent, repeated failure, low confidence
2. decide_clarification        ask only about ambiguous, high-impact slots; assume + disclose the rest
3. build_handoff               a structured, PII-redacted packet so the human never re-asks the customer
4. FeedbackStore               thumbs / implicit signals tied to trace IDs -> deduped eval cases to label

Offline demo:  python solution.py
Live demo:     NVIDIA_API_KEY=nvapi-... python solution.py   (a real model writes the narrative fields)
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from labs_common.llm import LLM, ScriptedLLM, get_llm, live_mode


# --------------------------------------------------------------------------- conversation model
@dataclass
class ToolOutcome:
    tool: str
    ok: bool
    summary: str


@dataclass
class Turn:
    user: str
    agent: str
    confidence: float                         # calibrated confidence of the agent's answer for this turn
    intent: str = ""
    tools: list[ToolOutcome] = field(default_factory=list)


@dataclass
class Conversation:
    case_id: str
    trace_id: str
    turns: list[Turn] = field(default_factory=list)
    verified_facts: dict[str, str] = field(default_factory=dict)   # set by tools/auth, not by the LLM


# --------------------------------------------------------------------------- PII redaction (given)
_CARD = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")


def redact(text: str) -> str:
    """Mask card-like numbers (keep last 4) and e-mail addresses."""
    def _card(m: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        return f"[CARD ****{digits[-4:]}]"
    return _EMAIL.sub("[EMAIL]", _CARD.sub(_card, text))


# --------------------------------------------------------------------------- 1. escalation
class EscalationReason(str, Enum):
    USER_REQUEST = "user_request"
    POLICY = "policy"
    REPEATED_FAILURE = "repeated_failure"
    LOW_CONFIDENCE = "low_confidence"


@dataclass
class EscalationDecision:
    escalate: bool
    reason: EscalationReason | None = None
    detail: str = ""


_HUMAN_REQUEST = re.compile(
    r"\b(human|real person|representative|live agent|operator|"
    r"(speak|talk) (to|with) (someone|somebody|a person|a manager))\b", re.I)


@dataclass
class EscalationPolicy:
    confidence_floor: float = 0.35            # any single turn below this -> escalate now
    low_confidence: float = 0.6               # ... or this many consecutive turns below this
    low_conf_streak: int = 2
    max_consecutive_failures: int = 2         # trailing failed tool calls, across turns
    must_escalate_intents: frozenset[str] = frozenset({"legal_threat", "bereavement", "fraud_report"})

    # ------------------------------------------------------------------ TODO 1
    def check(self, conv: Conversation) -> EscalationDecision:
        """Decide whether to hand off after the latest turn. Priority order (first match wins):

        1. USER_REQUEST      latest user message asks for a human (_HUMAN_REQUEST) - always honoured
        2. POLICY            latest turn's intent is in must_escalate_intents
        3. REPEATED_FAILURE  >= max_consecutive_failures trailing failed tool calls (scan backwards
                             over all tool outcomes; a success resets the count)
        4. LOW_CONFIDENCE    latest confidence < confidence_floor, or the last low_conf_streak turns
                             are all < low_confidence
        """
        if not conv.turns:
            return EscalationDecision(False)
        last = conv.turns[-1]
        if _HUMAN_REQUEST.search(last.user):
            return EscalationDecision(True, EscalationReason.USER_REQUEST, "customer asked for a human")
        if last.intent in self.must_escalate_intents:
            return EscalationDecision(True, EscalationReason.POLICY, f"intent '{last.intent}' requires a human")

        failures = 0
        for outcome in reversed([o for t in conv.turns for o in t.tools]):
            if outcome.ok:
                break
            failures += 1
        if failures >= self.max_consecutive_failures:
            return EscalationDecision(True, EscalationReason.REPEATED_FAILURE,
                                      f"{failures} consecutive tool failures")

        if last.confidence < self.confidence_floor:
            return EscalationDecision(True, EscalationReason.LOW_CONFIDENCE,
                                      f"confidence {last.confidence:.2f} below floor {self.confidence_floor}")
        recent = conv.turns[-self.low_conf_streak:]
        if len(recent) == self.low_conf_streak and all(t.confidence < self.low_confidence for t in recent):
            return EscalationDecision(True, EscalationReason.LOW_CONFIDENCE,
                                      f"{self.low_conf_streak} consecutive turns below {self.low_confidence}")
        return EscalationDecision(False)


# --------------------------------------------------------------------------- 2. clarify vs assume
@dataclass
class Slot:
    name: str
    candidates: dict[str, float]              # value -> probability (from the model / retrieval)
    impact: str = "low"                       # "high" if a wrong value changes the outcome materially
    default: str | None = None                # safe default for low-impact slots


@dataclass
class ClarifyDecision:
    action: str                               # "ask" | "proceed"
    questions: list[str] = field(default_factory=list)
    values: dict[str, str] = field(default_factory=dict)        # confidently resolved
    assumptions: dict[str, str] = field(default_factory=dict)   # guessed/defaulted: MUST be shown to the user


# ------------------------------------------------------------------ TODO 2
def decide_clarification(slots: list[Slot], *, threshold: float = 0.8, max_questions: int = 1) -> ClarifyDecision:
    """Ask vs assume.

    * top candidate p >= threshold                 -> values[name] = top
    * ambiguous (p < threshold) and impact 'high'  -> candidate question
    * ambiguous and impact 'low'                   -> assumptions[name] = default or top candidate
    * ask at most max_questions, highest expected cost (1 - p) first; question text lists up to 3
      candidates as options ("Which account did you mean: checking or savings?") or, when there are
      no candidates, is open ("What account should I use?")
    * action = "ask" if any question, else "proceed"
    """
    decision = ClarifyDecision(action="proceed")
    to_ask: list[tuple[float, str]] = []
    for s in slots:
        ranked = sorted(s.candidates.items(), key=lambda kv: -kv[1])
        top, p = ranked[0] if ranked else (None, 0.0)
        if top is not None and p >= threshold:
            decision.values[s.name] = top
        elif s.impact == "high":
            opts = [v for v, _ in ranked[:3]]
            q = (f"Which {s.name} did you mean: {' or '.join(opts)}?" if len(opts) > 1
                 else f"What {s.name} should I use?" if not opts
                 else f"Should I use {opts[0]} for {s.name}?")
            to_ask.append((1.0 - p, q))
        else:
            guess = s.default if s.default is not None else top
            if guess is not None:
                decision.assumptions[s.name] = guess
    to_ask.sort(key=lambda x: -x[0])
    decision.questions = [q for _, q in to_ask[:max_questions]]
    if decision.questions:
        decision.action = "ask"
    return decision


# --------------------------------------------------------------------------- 3. handoff packet
class HandoffPacket(BaseModel):
    case_id: str
    trace_id: str
    reason: EscalationReason
    reason_detail: str
    customer_goal: str
    needs_human: str = Field(description="the decision or action the human must take")
    agent_recommendation: str | None = None
    verified_facts: dict[str, str]
    steps_taken: list[str]
    last_customer_message: str
    agent_confidence: float
    transcript_ref: str                        # a link, not the whole transcript


class _Narrative(BaseModel):
    customer_goal: str
    needs_human: str
    agent_recommendation: str | None = None


SUMMARY_PROMPT = (
    "Summarize this support conversation for a human agent taking over. Return ONLY JSON with keys "
    "customer_goal (one sentence), needs_human (the decision the human must make), "
    "agent_recommendation (one sentence or null). Do not invent facts."
)


# ------------------------------------------------------------------ TODO 3
def build_handoff(conv: Conversation, decision: EscalationDecision, summarizer: LLM | None = None,
                  transcript_base_url: str = "https://support.example.internal/transcripts/") -> HandoffPacket:
    """Build the packet a human agent sees.

    * facts and steps come from recorded state (verified_facts, tool outcomes) - never from the LLM
    * only the narrative fields (goal, needs_human, recommendation) may come from the summarizer; parse
      its JSON with _Narrative and fall back to deterministic text if it is missing or invalid:
      goal = first user message, needs_human = decision.detail, recommendation = None
    * every free-text field is passed through redact()
    * transcript_ref = transcript_base_url + trace_id
    """
    if not decision.escalate or decision.reason is None:
        raise ValueError("build_handoff called without an escalation decision")
    steps = [f"{o.tool}: {'ok' if o.ok else 'FAILED'} - {o.summary}" for t in conv.turns for o in t.tools]
    narrative = _Narrative(customer_goal=conv.turns[0].user if conv.turns else "",
                           needs_human=decision.detail, agent_recommendation=None)
    if summarizer is not None:
        transcript = "\n".join(f"USER: {t.user}\nAGENT: {t.agent}" for t in conv.turns)
        reply = summarizer.chat([{"role": "system", "content": SUMMARY_PROMPT},
                                 {"role": "user", "content": f"Escalation reason: {decision.detail}\n"
                                                             f"Steps: {steps}\n\n{redact(transcript)}"}])
        try:
            narrative = _Narrative.model_validate(json.loads(reply.content or ""))
        except (json.JSONDecodeError, ValidationError):
            pass  # keep the deterministic fallback: a broken summary must not block the handoff
    last = conv.turns[-1] if conv.turns else Turn("", "", 0.0)
    return HandoffPacket(
        case_id=conv.case_id,
        trace_id=conv.trace_id,
        reason=decision.reason,
        reason_detail=decision.detail,
        customer_goal=redact(narrative.customer_goal),
        needs_human=redact(narrative.needs_human),
        agent_recommendation=redact(narrative.agent_recommendation) if narrative.agent_recommendation else None,
        verified_facts={k: redact(v) for k, v in conv.verified_facts.items()},
        steps_taken=[redact(s) for s in steps],
        last_customer_message=redact(last.user),
        agent_confidence=last.confidence,
        transcript_ref=transcript_base_url + conv.trace_id,
    )


def render_handoff(p: HandoffPacket) -> str:
    """What the human agent's console shows first (given)."""
    lines = [f"ESCALATION {p.case_id} · {p.reason.value} · {p.reason_detail}",
             f"Goal:        {p.customer_goal}",
             f"Needs you:   {p.needs_human}",
             f"Agent recs:  {p.agent_recommendation or '-'} (agent confidence {p.agent_confidence:.2f})",
             "Verified:    " + ", ".join(f"{k}={v}" for k, v in p.verified_facts.items()),
             "Steps:"] + [f"  - {s}" for s in p.steps_taken] + [
             f"Last msg:    {p.last_customer_message}",
             f"Transcript:  {p.transcript_ref}"]
    return "\n".join(lines)


# --------------------------------------------------------------------------- 4. feedback -> eval cases
REASON_CODES = frozenset({"inaccurate", "unhelpful", "unsafe", "wrong_action", "too_slow", "other"})
IMPLICIT_SIGNALS = frozenset({"escalated", "rephrased", "abandoned", "undo"})


def normalize(text: str) -> str:
    """Dedupe key for inputs (given): lowercase, strip punctuation, collapse whitespace."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


class EvalCase(BaseModel):
    case_id: str
    input: str
    observed_output: str
    intent: str
    trace_ids: list[str]
    signals: dict[str, int]                   # e.g. {"thumbs_down": 2, "escalated": 1}
    reason_codes: list[str]
    comments: list[str]
    expected_behavior: str | None = None      # filled by a human labeller
    status: str = "needs_label"               # a thumbs-down says what was bad, not what is right


class FeedbackStore:
    def __init__(self) -> None:
        self.traces: dict[str, dict[str, str]] = {}
        self.explicit: list[dict[str, Any]] = []
        self.implicit: list[dict[str, str]] = []

    def log_trace(self, trace_id: str, user_input: str, agent_output: str, intent: str = "") -> None:
        self.traces[trace_id] = {"input": user_input, "output": agent_output, "intent": intent}

    # ------------------------------------------------------------------ TODO 4
    def record_explicit(self, trace_id: str, rating: int, reason: str | None = None, comment: str = "") -> None:
        """Store a thumbs up (+1) / down (-1) tied to a known trace.

        KeyError for an unknown trace (feedback you cannot link to a run is not actionable);
        ValueError if rating not in {+1, -1} or reason not in REASON_CODES. Redact the comment.
        """
        if trace_id not in self.traces:
            raise KeyError(f"unknown trace {trace_id}: feedback must reference a logged run")
        if rating not in (1, -1):
            raise ValueError("rating must be +1 or -1")
        if reason is not None and reason not in REASON_CODES:
            raise ValueError(f"reason must be one of {sorted(REASON_CODES)}")
        self.explicit.append({"trace_id": trace_id, "rating": rating, "reason": reason, "comment": redact(comment)})

    def record_implicit(self, trace_id: str, signal: str) -> None:
        """Implicit negative signal (escalated / rephrased / abandoned / undo) tied to a trace (given)."""
        if trace_id not in self.traces:
            raise KeyError(f"unknown trace {trace_id}")
        if signal not in IMPLICIT_SIGNALS:
            raise ValueError(f"signal must be one of {sorted(IMPLICIT_SIGNALS)}")
        self.implicit.append({"trace_id": trace_id, "signal": signal})

    # ------------------------------------------------------------------ TODO 5
    def to_eval_cases(self) -> list[EvalCase]:
        """Turn negative feedback into deduplicated eval cases awaiting a human label.

        * negative signals = explicit rating -1 ("thumbs_down") + every implicit signal
        * thumbs-up never creates a case
        * group by normalize(trace input); one EvalCase per group with all trace_ids (sorted), summed
          signal counts, sorted unique reason codes, non-empty comments, observed_output/intent from
          the most recent negative trace in the group
        * case_id = "ev-" + first 10 hex chars of sha256(normalized input)
        * order: total signal count descending, then input ascending (label the biggest problems first)
        """
        events: list[tuple[str, str, str | None, str]] = []   # (trace_id, signal, reason, comment)
        for e in self.explicit:
            if e["rating"] == -1:
                events.append((e["trace_id"], "thumbs_down", e["reason"], e["comment"]))
        for e in self.implicit:
            events.append((e["trace_id"], e["signal"], None, ""))

        groups: dict[str, dict[str, Any]] = {}
        for trace_id, signal, reason, comment in events:
            tr = self.traces[trace_id]
            key = normalize(tr["input"])
            g = groups.setdefault(key, {"input": tr["input"], "traces": [], "signals": Counter(),
                                        "reasons": set(), "comments": [], "last": trace_id})
            if trace_id not in g["traces"]:
                g["traces"].append(trace_id)
            g["signals"][signal] += 1
            if reason:
                g["reasons"].add(reason)
            if comment:
                g["comments"].append(comment)
            g["last"] = trace_id

        cases = [EvalCase(
            case_id="ev-" + hashlib.sha256(key.encode()).hexdigest()[:10],
            input=g["input"],
            observed_output=self.traces[g["last"]]["output"],
            intent=self.traces[g["last"]]["intent"],
            trace_ids=sorted(g["traces"]),
            signals=dict(g["signals"]),
            reason_codes=sorted(g["reasons"]),
            comments=g["comments"],
        ) for key, g in groups.items()]
        cases.sort(key=lambda c: (-sum(c.signals.values()), c.input))
        return cases

    def negative_rate_by_intent(self) -> dict[str, float]:
        """Share of explicit ratings that are thumbs-down, per intent (given)."""
        tot: Counter[str] = Counter()
        neg: Counter[str] = Counter()
        for e in self.explicit:
            intent = self.traces[e["trace_id"]]["intent"]
            tot[intent] += 1
            neg[intent] += e["rating"] == -1
        return {i: neg[i] / tot[i] for i in sorted(tot)}


# --------------------------------------------------------------------------- demo
def main() -> None:
    policy = EscalationPolicy()
    conv = Conversation(case_id="CS-9001", trace_id="tr-7f3a", verified_facts={"order_id": "A-17", "customer_tier": "gold"})
    conv.turns.append(Turn("My blender (order A-17) arrived cracked, I want a replacement.",
                           "Sorry about that - let me check the order.", 0.82, "damaged_item",
                           [ToolOutcome("lookup_order", True, "delivered 2 Sep, $129")]))
    print("after turn 1:", policy.check(conv))
    conv.turns.append(Turn("Card on file is 4111 1111 1111 1111 if you need it.",
                           "Trying to create a replacement order.", 0.7, "damaged_item",
                           [ToolOutcome("create_replacement", False, "warehouse API 503")]))
    conv.turns.append(Turn("Any luck?", "Still trying.", 0.66, "damaged_item",
                           [ToolOutcome("create_replacement", False, "warehouse API 503")]))
    decision = policy.check(conv)
    print("after turn 3:", decision)

    scripted = ScriptedLLM([json.dumps({
        "customer_goal": "Replace a blender that arrived cracked (order A-17).",
        "needs_human": "Create the replacement manually (warehouse API down) or offer a refund.",
        "agent_recommendation": "Issue a manual replacement; gold-tier customer and the damage was reported on first contact.",
    })])
    packet = build_handoff(conv, decision, summarizer=get_llm() if live_mode() else scripted)
    print("\n" + render_handoff(packet) + "\n")

    print("clarify:", decide_clarification([
        Slot("account", {"checking": 0.55, "savings": 0.45}, impact="high"),
        Slot("date range", {"last 30 days": 0.6}, impact="low", default="last 30 days"),
        Slot("currency", {"USD": 0.97}),
    ]))

    fb = FeedbackStore()
    fb.log_trace("t1", "How do I return an item?", "Returns are not possible.", "returns")
    fb.log_trace("t2", "how do I return an item", "Returns are not possible.", "returns")
    fb.log_trace("t3", "Where is my order?", "It ships tomorrow.", "tracking")
    fb.log_trace("t4", "Cancel my subscription", "Done - cancelled.", "billing")
    fb.record_explicit("t1", -1, "inaccurate", "30-day returns exist! mail me at a@b.com")
    fb.record_implicit("t2", "rephrased")
    fb.record_implicit("t2", "escalated")
    fb.record_explicit("t3", +1)
    fb.record_implicit("t4", "undo")
    for c in fb.to_eval_cases():
        print(f"eval case {c.case_id}: {c.input!r} signals={c.signals} reasons={c.reason_codes} -> {c.status}")
    print("thumbs-down rate by intent:", fb.negative_rate_by_intent())


if __name__ == "__main__":
    main()
