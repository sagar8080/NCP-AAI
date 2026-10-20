---
id: D10-LAB02
title: "Escalation, clarify-vs-assume, structured handoff and feedback-to-eval"
subtopics: [D10.3, D10.5, D10.6, D10.7]
minutes: 55
live: optional
---
# Lab 2 · Escalation, clarify-vs-assume, structured handoff and feedback-to-eval

## Goal
Build the four pieces of "product plumbing" that decide how an agent works with people once the model has answered:

```text
turn ─► EscalationPolicy.check ──no──► decide_clarification ─► ask 1 question | proceed + disclose assumptions
              │ yes (user asks / policy intent / repeated failure / low confidence)
              ▼
        build_handoff ─► HandoffPacket (facts + steps from state, narrative from LLM, PII redacted)
                                  │
                           human agent resolves ─► trace ─► FeedbackStore
                                                             (thumbs, escalations, rephrases, undo)
                                                                   ▼
                                                           to_eval_cases ─► label ─► regression suite
```

## Exam mapping
* D10.3: what triggers a handoff, and what the human needs so they never have to re-ask the customer: a structured summary plus a link, rather than the raw transcript or just a reason code.
* D10.5: confidence thresholds used as *routing* signals, not as a number shown on the screen. Sustained low confidence and a single very low value are handled differently.
* D10.7: ask only when an ambiguity is high-impact, and state the assumptions you make for everything else.
* D10.6 (and D8.7): feedback is useful only when it is linked to a trace and turned into labeled eval cases. A thumbs-down tells you what was bad, not what the right answer is.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D10-human-ai-oversight/labs/lab02_handoff_and_feedback
```

## Steps
1. **TODO 1: `EscalationPolicy.check`.** Check the triggers in priority order: explicit request for a human (checked with the regex, so "my agent code" does not match) → must-escalate intent → trailing consecutive tool failures across turns (a success resets the count) → confidence below the floor, or a streak of low-confidence turns.
2. **TODO 2: `decide_clarification`.** A slot is resolved when its top candidate is at or above the threshold. An ambiguous *high-impact* slot becomes a question, ranked by `1 - p`, with at most `max_questions` and options listed. An ambiguous *low-impact* slot becomes a stated assumption (default, or else the top candidate).
3. **TODO 3: `build_handoff`.** Steps and verified facts come from recorded state. The summarizer only writes `customer_goal / needs_human / agent_recommendation`, validated with pydantic, with a deterministic fallback. Redact the transcript *before* it goes to the summarizer, and redact every free-text field in the packet. `transcript_ref` is a link.
4. **TODO 4: `FeedbackStore.record_explicit`.** Raise on an unknown trace, a rating other than ±1, or a reason code outside `REASON_CODES`. Redact the comment.
5. **TODO 5: `FeedbackStore.to_eval_cases`.** Negative signals are thumbs-down plus every implicit signal. Group them by normalized input, sum the signals, merge trace IDs and reasons, set `status="needs_label"`, and order the cases by total signals.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D10-human-ai-oversight/labs/lab02_handoff_and_feedback
python -m pytest D10-human-ai-oversight/labs/lab02_handoff_and_feedback
cd D10-human-ai-oversight/labs/lab02_handoff_and_feedback && PYTHONPATH=../../.. python solution.py
```

## Live mode
With `NVIDIA_API_KEY` set, a real model writes the narrative fields of the handoff. Things to observe:
* Models often add a `steps_taken` or "resolution" field, or state facts that never happened. The packet ignores anything outside `_Narrative`. This is why facts must come from state.
* Some models wrap JSON in prose or code fences, and the fallback kicks in. In production you would use guided JSON decoding (NIM `nvext.guided_json`, see D2.2) to make the output schema-valid.

**NVIDIA stack note.** NeMo Agent Toolkit's `develop`-branch docs describe a `/feedback` endpoint for workflows served with the FastAPI front end and Weave telemetry. It is not on the published 1.8 page, so check it against your version. It takes an `observability_trace_id` and a `reaction_type` (for example 👍/👎) and attaches the reaction to that trace. That is the same trace-linked idea you implement in `FeedbackStore`.

## Checkpoints
1. Why does an explicit "talk to a human" request beat a 0.99 confidence score?
2. Why does the packet carry a transcript *link* instead of the full transcript, and why not just a reason code?
3. You have 400 thumbs-down events on one input phrasing. Why is that one eval case, not 400, and why is it still `needs_label`?
4. Your `decide_clarification` asks about `account` but assumes `date range`. What must the UI do with `assumptions`?
5. Which implicit signals would you trust *less* as evidence of a bad answer, and why? (Hint: abandonment after a correct answer.)

## Stretch goals
* Calibrate `confidence_floor` from logged turns: choose the threshold that catches most eventual escalations at an acceptable handoff rate (a precision/recall curve over thresholds).
* Add warm-transfer SLA handling. If no human accepts within N minutes, tell the customer the real wait time and offer a callback.
* Export `to_eval_cases()` as JSONL in the format your D3 regression suite reads, and add a labeling step that fills in `expected_behavior`.
