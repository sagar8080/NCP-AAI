---
id: D10-L02
title: "Handoffs, Clarifying Questions, Override and Feedback Loops"
subtopics: [D10.3, D10.6, D10.7, D10.8]
minutes: 40
---
# Handoffs, Clarifying Questions, Override and Feedback Loops

> After this lesson you will be able to decide when an agent should hand off to a person and what it must pass along, when it should ask versus assume, how users stop, undo or override it mid-run, and how to turn their reactions into eval cases rather than a dashboard nobody reads.

## Scope and prerequisites

**Prerequisites:** Approval state, cancellation and confirmed outcomes. Preparatory readings: [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](01-risk-tiered-oversight-and-approval-gates.md); [D02-L03 · Resilient Tool Execution and Loop Guards](../../D02-agent-development/lessons/03-resilient-execution-and-loop-guards.md).

**Official study-guide objective references:** 2.5, 3.3, 9.4, 10.2, 10.4. **Local course tags:** D10.3, D10.6, D10.7, D10.8. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Escalation and handoff (D10.3)
2. Clarifying questions vs. assumptions (D10.7)
3. Interruptibility, undo and override (D10.8)
4. Feedback capture and use (D10.6)

## Problem and design context

Lesson 1 covered the moment *before* a risky action. This lesson covers the rest of the conversation: the points where the agent should give way to a human, the questions it should or should not ask, the ability of a user to take control back, and the signals users leave that tell you where the agent is failing. All four are cheap to get right and expensive to get wrong:

* A handoff without context adds minutes per case, and customers have to repeat themselves, a common and well-documented frustration with bot-to-human transfers.
* Too many clarifying questions cause abandonment. Too few produce confidently wrong actions.
* An agent that cannot be stopped mid-plan turns a small mistake into a big one.
* Feedback that is not linked to a trace cannot be debugged, and feedback that never becomes an eval case never prevents a regression (D8.7, D3.6).

## Escalation and handoff (D10.3)

**When to escalate.** Encode the triggers in policy, not only in the prompt.

| Trigger | Signal | Notes |
|---|---|---|
| **User asks** | "agent", "human", "representative", repeated "zero" on IVR | Always honour it, regardless of how confident the model is. Making the path to a human hard is a trust and, in many sectors, a regulatory problem. |
| **Policy intent** | Legal threat, bereavement, fraud report, vulnerable customer, safety issue | Route by intent classifier or rule. No attempt at autonomous resolution. |
| **Repeated failure** | N consecutive tool errors, the same step retried, the loop budget hit (D2.10) | Distinguish *infra* failure (API 503) from *model* failure. Both escalate, and the packet should say which. |
| **Low confidence** | A calibrated score below a floor, or several consecutive turns below a softer threshold | Uses confidence as a *routing* signal (Lesson 3). One mediocre turn should not escalate. Sustained doubt should. |
| **Out of authority** | The action exceeds the agent's limits (refund > cap) | This overlaps with the approval gate. An approval asks a human to *decide*. A handoff asks a human to *take over*. |
| **Sentiment / loop** | Rising frustration, the user rephrasing the same request 3× | Implicit, and a strong predictor of abandonment. |

**What to pass.** The human should be able to act *without re-asking the customer*. That rules out two opposite distractors:

* **Only a reason code** (`REFUND_LIMIT`). The human has no context and re-interviews the customer.
* **The full raw transcript plus every tool log and chain of thought.** Everything is technically there, but the human must read it all to find the ask, and it may leak PII and internal reasoning into another system.

The right answer is a **structured handoff packet** with a link to the full record:

```text
ESCALATION CS-9001 · repeated_failure · 2 consecutive tool failures (warehouse API 503)
Goal:        Replace a blender that arrived cracked (order A-17)
Needs you:   Create the replacement manually or offer a refund
Agent recs:  Manual replacement (agent confidence 0.66)
Verified:    order_id=A-17 (tool), customer_tier=gold (CRM), identity=verified (OTP)
Steps:       lookup_order ok · create_replacement FAILED ×2
Last msg:    "Any luck?"
Transcript:  https://…/transcripts/tr-7f3a        (trace ID links to observability)
```

Design rules: **facts come from recorded state** (tool results, authentication status), and the LLM writes only the narrative (goal, the ask, recommendation), validated against a schema with a deterministic fallback. **Redact** PII before the summarizer sees the transcript and again in the packet. Carry the **trace ID**. Tell the user honestly what happens next ("A specialist will join. Current wait is about 4 minutes. You won't need to repeat anything"), and fall back to a callback when no human is available. Silently queuing the user is not acceptable.

**Warm vs. cold transfer.** A warm transfer stays in the same channel, the human sees the packet, and the agent may stay on as a copilot that suggests replies. A cold transfer opens a new ticket or channel with the packet attached. Choose warm when resolution needs back-and-forth, and cold when the work is asynchronous (for example, a claims review).

## Clarifying questions vs. assumptions (D10.7)

Each open slot in a request (account, date range, currency, recipient) is either **resolved** (high confidence), **ambiguous with high impact** (a wrong guess changes the outcome materially or is costly to undo), or **ambiguous with low impact** (easy to see and correct).

```mermaid
flowchart TD
    S[Slot value uncertain?] -->|no, p ≥ threshold| R[Use it]
    S -->|yes| I{Wrong guess costly<br/>or irreversible?}
    I -->|yes| Q[Ask: one targeted question,<br/>offer the top candidates as options]
    I -->|no| A["Assume a sensible default<br/>and SHOW it: #quot;Showing last 30 days in USD - change#quot;"]
```

UX rules the exam rewards:

* **Ask only about ambiguities that change the answer.** Use visible, editable defaults for the rest. Five questions up front cause abandonment, and so does spreading the same five over five turns.
* **Ask one targeted question with options** ("Checking or savings?") instead of an open "Can you clarify?"
* **Make every assumption visible and correctable.** A silent assumption, when wrong, looks like a hallucination to the user.
* **Scale with stakes.** Before an irreversible action, confirm the *resolved* values too ("Transfer $500 from checking to J. Smith, account ending 4410?"). That confirmation is a read-back, not a clarification.
* **Use context before asking.** Look at conversation memory, the user's profile and the last session (D5.5), and don't ask for what you already know.

This is the UX side of D5.11 (planning under uncertainty: ask vs. act by confidence threshold). D5 decides *whether* the agent is uncertain. D10.7 decides *how* the question or assumption is presented.

## Interruptibility, undo and override (D10.8)

Users and operators need three controls:

1. **Stop / pause.** This is a prominent control that halts at the **next safe step boundary**, not in the middle of a command (a half-applied router config is worse than either state). The agent then shows what was applied and what is pending. With a checkpointer, "pause" is simply an interrupt that the user triggers, and "resume" continues from the saved state.
2. **Undo.** This applies to reversible actions only, through **compensating actions** (a saga: restore the old address, cancel the meeting, delete the note). Record the compensator at execution time, give it a limited window (for example, e-mail "undo send" delays delivery), and **say clearly when something cannot be undone**, before it runs. The Lesson 1 gate is the control for irreversible actions.
3. **Override / steer.** The user edits the plan, corrects a value, or rejects a step and supplies an alternative, and the agent re-plans from the corrected state. In LangGraph this is `graph.update_state(config, {...})` followed by resume, or time travel: re-running from an earlier checkpoint with modified state. An override is also a feedback signal (see below).

```text
plan:  [1 ✓ backup config] [2 ✓ drain traffic] [3 ▶ apply VRF change] [4 · verify] [5 · undrain]
                                                       ▲
                     STOP pressed ───────────────────── halts after step 3 completes (safe boundary)
UI shows: applied = 1,2,3 · pending = 4,5 · offered: "Roll back step 3" (compensator) | "Resume" | "Hand to engineer"
```

A kill switch (D8.4) is the operator's fleet-wide version of the same control.

## Feedback capture and use (D10.6)

**Explicit feedback** is cheap to collect badly and costly to collect well:

* Thumbs up/down **on the specific response**, with an optional one-tap **reason code** on thumbs-down (inaccurate, unhelpful, unsafe, wrong action, too slow) and optional free text. Five-question surveys get low response rates and bias toward extremes.
* On **voice**, where there is no screen: one optional keypad or spoken question at the end, with implicit signals doing most of the work.

**Implicit feedback** has more volume and is noisier:

* Escalation to a human, a rephrase of the same request, abandonment, **undo/override of an agent action**, edits to an agent's draft (the diff is strong training data), copying the answer (a positive signal), and a repeat contact within 24 h about the same issue.

**Make it usable:**

1. **Attach every signal to a trace ID** (and model/prompt/tool versions) so you can see *what the agent saw and did*. Feedback without that link is sentiment, not data.
2. **Triage and dedupe.** Many thumbs-down on the same intent or phrasing make one high-priority case, not hundreds of tickets.
3. **Label.** A thumbs-down says the answer was bad, not what a good answer is. A reviewer writes the expected behaviour, and only then does the case enter the regression suite (D3.6). Items that have not been labeled yet are *eval debt*.
4. **Close the loop.** Fix the prompt, tool or retrieval, re-run the suite, and ship behind a canary (D4.10). Aggregate thumbs-down rate by intent is a monitoring metric (D8.2). Do not optimise against it directly, because it rewards agreeable answers.
5. **Respect privacy.** Redact comments, keep feedback within the same retention policy as traces (D8.5), and make training use of feedback explicit in the terms.

Preference data from feedback (chosen vs. rejected responses, edited drafts) can feed preference tuning later (D3.10). Collect it cleanly from day one.

## Implementation walkthrough

**Escalation policy.** Triggers are ordered, and the first match wins (Lab 2).

```python
def check(self, conv):
    last = conv.turns[-1]
    if HUMAN_REQUEST.search(last.user):          return esc("user_request")
    if last.intent in self.must_escalate:        return esc("policy")
    if trailing_failures(conv) >= self.max_fail: return esc("repeated_failure")
    if last.confidence < self.floor or all(t.confidence < self.soft for t in conv.turns[-self.streak:]):
        return esc("low_confidence")
    return no_escalation
```

**User override in LangGraph.** Edit the state at a pause, then continue.

```python
cfg = {"configurable": {"thread_id": "change-981"}}
snapshot = graph.get_state(cfg)                        # what is applied / pending
graph.update_state(cfg, {"target_vrf": "CUST-B"})      # user corrects a value
graph.invoke(None, cfg)                                # resume from the edited checkpoint
for s in graph.get_state_history(cfg): ...             # time travel: pick an earlier checkpoint to fork from
```

**Feedback endpoint.** Record the trace ID with every reaction. The example below is the request shape from NeMo Agent Toolkit's `develop`-branch API docs.

```bash
curl -X POST http://localhost:8000/feedback -H 'Content-Type: application/json' \
  -d '{"observability_trace_id": "01933b2e-1234-5678-9abc-def012345678", "reaction_type": "👎"}'
```

## NVIDIA implementation

* **NeMo Agent Toolkit feedback.** The toolkit's source documentation on its `develop` branch describes a `/feedback` endpoint for the FastAPI front end with Weave telemetry, registered by the `WeaveFastAPIPluginWorker` runner class. The endpoint is not on the published 1.8 Weave page, so check it against the version you run. It takes `observability_trace_id` and `reaction_type` and attaches the reaction to that trace in Weave. User attribution uses `trace_user_name`/`trace_user_email`/`trace_user_id` context metadata. This is trace-linked feedback built into the toolkit.
* **NeMo Agent Toolkit interactive prompts** (Lesson 1) cover clarifying questions as well as approvals. Use `HumanPromptRadio`/`HumanPromptDropdown` to offer candidate values ("Checking or savings?") and `HumanPromptText` for open answers. A `timeout` makes the question fail gracefully.
* **From feedback to evaluation.** Labeled cases become datasets for `nat eval` (D3.7). Preference pairs from edits and thumbs can feed NeMo Customizer's preference tuning (DPO) path (D3.10). Keep this as a pipeline, not a direct "thumbs-down → train" loop.
* **Traces.** The toolkit exports OpenTelemetry-compatible traces (D8.1). Carry the same trace ID in handoff packets and feedback records.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Structured handoff packet + transcript link | Default for any human takeover | — | One summarizer call (or a deterministic template) |
| Full transcript dump | A compliance archive that no one reads live | A live human needs to act fast | Human reading time, and PII spread |
| Reason code only | Machine routing to the right queue | It is the *only* thing the human gets | Cheapest, but the human re-asks |
| Ask a clarifying question | High-impact ambiguity, or irreversible next step | Low-impact choices with a sensible default | +1 turn, some abandonment risk |
| Assume + disclose | Low-impact, easily corrected choices | Money, recipients, deletions | Zero turns. Wrong guesses are visible and cheap |
| Stop at the next safe boundary | Multi-step plans with side effects | — | Seconds of extra execution |
| Hard kill mid-step | Runaway cost or safety emergency (D8.9) | Normal user stops, since it leaves partial state | Instant, but needs reconciliation afterwards |
| Explicit thumbs + reason codes | Screen-based UI, per-response evaluation | Voice-only, or when you expect <1% response | Low, but sparse and biased toward extremes |
| Implicit signals | Always, as volume | Treated as ground truth without review | Free, noisy |

## Exam distinctions

* **"Give the human everything."** The raw transcript plus all logs is not the best handoff. A structured summary with a link is.
* **"Escalate only when confidence is low."** An explicit request for a human overrides confidence. Policy intents escalate even at high confidence.
* **"Ask every question up front to be safe"**, or its twin, "never ask, always assume." The correct answer asks only about material ambiguity and shows assumptions.
* **Stop = kill the process immediately.** A stop should halt at a safe boundary, show state, and offer compensation. A mid-command kill leaves partial state.
* **"Undo" for irreversible actions.** Undo exists only where a compensator exists. For irreversible actions the control is a *pre-execution* gate and a clear warning.
* **Feedback as a satisfaction metric only.** Without trace linkage, dedupe and labeling it does not improve the agent.
* **Training directly on thumbs-down.** A negative label has no target. It needs human labeling, or pairing with a preferred response, first.
* **Emailing a long survey days later** and matching it to calls by phone number and date. Linkage is weak and responses are rare. Prefer an in-session, trace-linked signal.

## Technical self-assessment

1. A travel agent bot asks, "Which dates, which airport, what cabin class, how many bags, and seat preference?" before searching, and 30% of users drop off. Most users fly economy with one bag. What do you change?
   <details><summary>Answer</summary>Ask only the high-impact ambiguities (dates, and the departure airport if it can't be inferred from profile or location). Default cabin class to economy and bags to one, and show them as editable chips on the results ("Economy · 1 bag · change"). Before booking, which is irreversible or costly, read back all resolved values for confirmation.</details>
2. A human agent receives a handoff that says only "ESCALATION: TOOL_FAILURE". What should the packet contain, and where should each field come from?
   <details><summary>Answer</summary>The case and trace IDs, the escalation reason with detail, the customer's goal, what the human needs to decide or do, the agent's recommendation, verified facts and steps taken (from tool results and auth state, not generated by the LLM), the last customer message and a transcript link. The LLM may draft only the narrative fields, schema-validated. PII is redacted.</details>
3. Your team plans to add every thumbs-down response directly to the fine-tuning set as a negative example. What is wrong, and what is the better pipeline?
   <details><summary>Answer</summary>A thumbs-down gives no correct target, and it may be caused by latency, tone or a correct-but-unwelcome answer. Link it to the trace, dedupe and prioritise by intent, have a reviewer label the expected behaviour, add the case to the regression suite, and fix the prompt, tool or retrieval first. Only then, if needed, build preference pairs (chosen vs. rejected) for DPO.</details>

## Applied exam analysis

**Existing course bank Q27 · D10.3.** A mobile carrier's support agent generates an LLM-written handoff summary for human agents. In a quality review, 3% of summaries stated "identity verified" when verification had actually failed, and a human agent then changed a SIM on an unverified account. What is the BEST redesign of the handoff?

- **A.** Fill safety-relevant fields such as verification status from system-of-record state; use the LLM only for the labeled narrative
- **B.** Add an instruction to the summarization prompt telling the model never to claim verification unless the transcript clearly shows it
- **C.** Remove summaries and send only the raw transcript, so that human agents read exactly what happened in the conversation themselves
- **D.** Use a larger model for summarization, since hallucination rates generally drop as model size increases on summarization tasks

**Answer: A.** Facts that gate human actions (identity verification, amounts, account IDs) must come from authoritative structured state, not from generated text. The LLM can still write the helpful narrative, but the fields that drive decisions are deterministic and cannot be hallucinated.

- **B:** A prompt instruction lowers but does not eliminate hallucination; a safety-critical field still depends on generated text.
- **C:** Raw transcripts slow handoffs and humans can still misread them; the problem is the trustworthiness of specific fields.
- **D:** A bigger model does not guarantee zero hallucinations on a field that gates a risky action.

## References

* LangGraph: Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts
* LangGraph: Persistence (checkpoints, `get_state`, `update_state`, time travel): https://docs.langchain.com/oss/python/langgraph/persistence
* NeMo Agent Toolkit: Interactive Workflows Guide: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/interactive-workflows.html
* NeMo Agent Toolkit: Observe a workflow with Weave: https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe-workflow-with-weave.html
* NeMo Agent Toolkit API server endpoints, `develop` branch source (feedback endpoint): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/reference/rest-api/api-server-endpoints.md
* Amershi et al. (2019), "Guidelines for Human-AI Interaction" (CHI): https://www.microsoft.com/en-us/research/publication/guidelines-for-human-ai-interaction/
* Google PAIR, People + AI Guidebook (feedback & control, errors & graceful failure): https://pair.withgoogle.com/guidebook/
* Saga pattern (compensating transactions): https://microservices.io/patterns/data/saga.html
* Anthropic, "Building effective agents" (human checkpoints, stopping conditions): https://www.anthropic.com/research/building-effective-agents
