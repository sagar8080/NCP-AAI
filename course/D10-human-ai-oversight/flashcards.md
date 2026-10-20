---
id: cards-D10
domain: D10
title: "D10 Flashcards"
---

### C1
- subtopic: D10.1
- tags: concept

**Q:** In LangGraph, what three things are needed for an approval gate that can wait hours and resume on a different worker?

**A:** A call to `interrupt()` (or a static breakpoint) where approval is needed, a persistent checkpointer that saves the graph state, and the same `thread_id` in the config when resuming with `Command(resume=...)`. The resume value becomes the return value of `interrupt()`.

### C2
- subtopic: D10.1
- tags: trap

**Q:** A LangGraph node sends a notification, then calls `interrupt()`. Why does the notification go out twice?

**A:** On resume, the node restarts from its beginning, so code before `interrupt()` runs again. Keep side effects before an interrupt idempotent, or move them to an earlier node that completes and is checkpointed first.

### C3
- subtopic: D10.1
- tags: nvidia

**Q:** How does a NeMo Agent Toolkit tool pause and ask a human for approval mid-workflow?

**A:** Get the user interaction manager from `Context.get().user_interaction_manager` and `await prompt_user_input(...)` with a prompt model such as `HumanPromptText`. The workflow waits for the response. The toolkit's HITL examples wrap this in a reusable approval function that returns a boolean the tool checks before acting.

### C4
- subtopic: D10.1
- tags: nvidia

**Q:** Which NeMo Agent Toolkit command supports all interactive prompt types, and which supports only text prompts?

**A:** `nat serve` supports all human-in-the-loop prompt models (text, binary, radio, checkbox, dropdown, notification). `nat run` supports only `HumanPromptText`. When using the UI, WebSocket mode must be enabled for interaction.

### C5
- subtopic: D10.2
- tags: definition

**Q:** Define human-in-the-loop, human-on-the-loop and human-out-of-the-loop.

**A:** In-the-loop: a human approves or completes each decision before it takes effect. On-the-loop: the agent acts, and a human supervises in real time and can intervene or stop it. Out-of-the-loop: the agent acts autonomously with no real-time intervention, only after-the-fact review.

### C6
- subtopic: D10.2
- tags: concept

**Q:** Which factors should decide the oversight level for an action type?

**A:** Reversibility, impact and blast radius, how quickly harm can occur compared with how quickly a human can react, the agent's measured error rate on that action, and legal or policy mandates. The agent's internal architecture (ReAct versus plan-and-execute) is not a deciding factor.

### C7
- subtopic: D10.2
- tags: trade-off

**Q:** When is human-in-the-loop the WRONG choice even for a consequential action?

**A:** When the action must happen faster than a human can reliably approve (for example, seconds-level control loops). Use human-on-the-loop instead: hard safety envelopes, live monitoring, override and escalation when an action would go outside the envelope.

### C8
- subtopic: D10.3
- tags: concept

**Q:** What belongs in a handoff from an agent to a human agent?

**A:** A structured summary: customer and case IDs, the user's goal, steps already taken and their results, what is needed from the human, the agent's recommendation, and a link to the full transcript. Also transfer ownership, so the bot stops replying, and tell the user a person is joining.

### C9
- subtopic: D10.3
- tags: trap

**Q:** Why should an LLM not generate a handoff field like "identity verified: yes"?

**A:** Generated text can hallucinate, and humans act on these fields (for example, a SIM swap). Fields that gate actions should come from system-of-record state. The LLM can write the narrative, clearly labeled as a summary.

### C10
- subtopic: D10.3
- tags: nvidia

**Q:** How can NeMo Guardrails help implement escalation to a human?

**A:** Dialog rails written as Colang flows can detect intents such as "ask for a human" or crisis topics and steer the conversation to a fixed handoff response or action, instead of leaving escalation to the LLM's discretion. This gives deterministic triggers for policy-mandated escalations.

### C11
- subtopic: D10.4
- tags: trap

**Q:** Why is a rationale that the model writes after deciding a weak explanation for auditors?

**A:** It is generated separately and may not reflect the process that produced the decision (it is not faithful). Faithful explanations come from records: the executed tool calls with arguments and results, and the exact evidence passed to the decision step.

### C12
- subtopic: D10.4
- tags: concept

**Q:** A user approves a plan that says "remove duplicate rows" and loses needed data. What explanation pattern prevents this?

**A:** A dry-run preview (diff) of concrete effects: exactly which cells, rows or records will change. Plan text shows intent; a diff shows consequences, which is what the approver needs to judge.

### C13
- subtopic: D10.4
- tags: nvidia

**Q:** What does NeMo Agent Toolkit provide that supports showing users and reviewers which steps and tool calls an agent took?

**A:** A plugin-based observability system: workflow events (intermediate steps such as LLM and tool calls) are published to a stream and sent to telemetry exporters, including OpenTelemetry, Phoenix, Langfuse, LangSmith and Weave. These traces can feed progress views, explanation panels and audit links.

### C14
- subtopic: D10.5
- tags: definition

**Q:** What is automation bias, and which regulation names it explicitly?

**A:** The tendency to over-rely on automated output, accepting it without enough scrutiny or missing errors it did not flag. Article 14 of the EU AI Act (human oversight) requires that overseers of high-risk systems stay aware of this tendency and be able to override or stop the system.

### C15
- subtopic: D10.5
- tags: concept

**Q:** How do you check whether an agent's confidence labels deserve to be shown to users?

**A:** Compare labels with outcomes on held-out labeled data: accuracy per confidence bin (a reliability diagram, or expected calibration error). If "high" and "medium" have similar accuracy, the labels mislead. Calibrate, or show only levels that actually separate.

### C16
- subtopic: D10.5
- tags: nvidia

**Q:** How can a voice agent use Riva ASR output to decide when to confirm what it heard?

**A:** Riva ASR can return word-level confidences. Low confidence on a critical entity (amount, account, product code) can trigger a read-back confirmation, while high-confidence, low-impact inputs proceed. This focuses confirmations where recognition errors would matter.

### C17
- subtopic: D10.5
- tags: trap

**Q:** Does adding "AI can make mistakes; always verify" to every output reduce automation bias?

**A:** Very little. Static disclaimers are quickly ignored. Effective measures: show checkable evidence, calibrated uncertainty, independent human judgments on a sample, seeded known-error cases, and monitoring of agreement rates and review time.

### C18
- subtopic: D10.6
- tags: definition

**Q:** Explicit versus implicit feedback: give two examples of each for an agent.

**A:** Explicit: thumbs up/down with reason chips, and corrections the user types. Implicit: accept-then-rewrite or undo, retries or rephrasing, escalation to a human, abandonment. Implicit signals are high-volume but ambiguous (dwell time is especially ambiguous); both should link to the trace ID.

### C19
- subtopic: D10.6
- tags: trap

**Q:** Why is fine-tuning directly on thumbs-up responses risky?

**A:** Thumbs-up is a biased proxy. It rewards tone, length and agreeableness, and comes from self-selected users. Training on it can make answers more verbose or sycophantic while outcomes such as resolution drop. Triage feedback, check it against outcome metrics, and use it in evals before training.

### C20
- subtopic: D10.6
- tags: nvidia

**Q:** How does user feedback become a regression test in a NeMo Agent Toolkit project?

**A:** Link feedback to the run's trace, triage failures by type, and add confirmed cases (input plus expected behavior) to the evaluation dataset that `nat eval` runs. Every fix is then tested against the real failures that users reported.

### C21
- subtopic: D10.7
- tags: trade-off

**Q:** When should an agent ask a clarifying question, and when should it proceed on an assumption?

**A:** Ask when the interpretations lead to materially different results or when the action is irreversible or visible to others. Proceed with visible, easily changed defaults when the choice is low-impact. When asking, ask one targeted question with concrete options.

### C22
- subtopic: D10.7
- tags: nvidia

**Q:** Which NeMo Agent Toolkit prompt models let a tool offer the user concrete choices instead of an open question?

**A:** `HumanPromptBinary` (two options, such as yes or no), `HumanPromptRadio` (one of several), `HumanPromptCheckbox` (several of several) and `HumanPromptDropdown`. Prompts also carry an optional `timeout` in seconds and an `error` message shown if it expires. These need `nat serve`; `nat run` supports only text prompts.

### C23
- subtopic: D10.7
- tags: concept

**Q:** How should clarification work for a long, unattended job (such as an overnight migration)?

**A:** Front-load it: run a pre-flight analysis at submission, while the user is present, to surface ambiguities. Anything that still comes up later should block only the affected part (park it) while the rest proceeds, rather than pausing the whole job or guessing silently.

### C24
- subtopic: D10.8
- tags: concept

**Q:** How do you correct an agent's decision at step 3 of a finished LangGraph run without redoing steps 1–2 or losing history?

**A:** Use time travel: `get_state_history` to find the checkpoint, `update_state` on it with the corrected value, then resume. `update_state` creates a new checkpoint branching from that point; the original history remains intact.

### C25
- subtopic: D10.8
- tags: trade-off

**Q:** How should Undo work when some agent actions are reversible and some are not?

**A:** Reversible actions: record each with a defined compensating action so Undo actually reverses it. Irreversible actions (payments, sent messages): be honest that there is no undo and gate them with confirmation, or delay the commit (a send-delay window) so there is a cancel period.

### C26
- subtopic: D10.8
- tags: concept

**Q:** A dispatcher's manual change is overwritten by the agent's next re-optimization. What is the design principle?

**A:** Human overrides must persist and take precedence: store them as pinned constraints in the agent's state (visible, releasable only by a human). The same applies to user corrections in long-term memory: they should supersede the stale fact, not compete with it in ranking.

### C27
- subtopic: D10.9
- tags: nvidia

**Q:** Why use Riva ASR in streaming mode for a conversational voice agent?

**A:** Streaming returns intermediate transcripts as audio segments are processed, so the agent can react quickly, detect end of speech and support barge-in. Offline mode returns only after the full audio is processed, which adds latency to every turn.

### C28
- subtopic: D10.9
- tags: nvidia

**Q:** Riva ASR mishears product names. What is the fastest fix that needs no retraining?

**A:** Word boosting: pass a list of domain words, with weights, at request time to bias decoding toward them. Fine-tuning the acoustic or language model is heavier and needs data. Still confirm critical entities back to the user.

### C29
- subtopic: D10.9
- tags: nvidia

**Q:** Which SSML tags does Riva TTS support, and why do they matter for accessibility?

**A:** `prosody` (pitch, rate, volume), `phoneme` and `sub`, in streaming and offline modes (support varies by model). Slowing the rate for account numbers, correcting pronunciation with `phoneme`, and expanding abbreviations with `sub` make spoken output easier to understand.

### C30
- subtopic: D10.9
- tags: nvidia

**Q:** A voice agent is silent for about 5 seconds during tool calls, and users repeat themselves. What fixes it?

**A:** Give an immediate short spoken acknowledgment ("Checking that now…"), use Riva's streaming TTS so audio chunks play as they are generated instead of after full synthesis, and de-duplicate repeated requests while a lookup is running.

### C31
- subtopic: D10.10
- tags: definition

**Q:** What is approval fatigue, and what are its tell-tale metrics?

**A:** Reviewers facing many low-value approval prompts start approving without real review. Signs: approval rates near 100%, very short median decision times, and approved errors on the rare high-impact items (or missed seeded test cases).

### C32
- subtopic: D10.10
- tags: trade-off

**Q:** When does batching approvals help, and when does it hurt?

**A:** It helps for homogeneous, low-risk items reviewed as a group with outliers highlighted and per-item reject. It hurts when high-impact items are mixed into an "approve all" list, because they get approved in bulk without real review. Route high-impact items to individual review.

### C33
- subtopic: D10.10
- tags: concept

**Q:** What is a standing (delegated) approval?

**A:** A human approves a policy once instead of each instance: explicit limits (per action, per day), scope and an expiry. The agent acts within it and logs each action; anything outside the limits escalates. It suits repetitive, bounded decisions.

### C34
- subtopic: D10.10
- tags: trap

**Q:** An agent issues fourteen $9,800 orders against a $10,000 approval threshold. What control was missing?

**A:** Aggregate (cumulative) limits. Per-action thresholds can be bypassed by splitting, even without intent. Evaluate risk tiers on cumulative exposure per counterparty or task within a time window, not only per action. A prompt instruction not to split is not a control.

### C35
- subtopic: D10.11
- tags: concept

**Q:** What must an audit record of a human approval contain?

**A:** An authenticated approver identity (not free text), the decision (approve, edit, reject, timeout), a timestamp, the exact proposal and evidence shown, any edits, a reason, and a link to the agent run's trace ID. Store it append-only or tamper-evident, and bind the approval to the executed payload.

### C36
- subtopic: D10.11
- tags: trap

**Q:** A log contains only approved actions. Why can't it prove that oversight was effective?

**A:** Effective oversight shows up in rejections, edits and engagement. Without logged rejections and edits (with reasons), what reviewers were shown, and time spent or evidence opened, the log only shows that approvals happened, which could be rubber-stamping.

### C37
- subtopic: D10.11
- tags: trade-off

**Q:** How do you keep a tamper-evident audit log while honoring GDPR erasure?

**A:** Put pseudonymous subject IDs in the log, and keep personal data in a separate store encrypted with per-subject keys. On erasure, destroy the key (crypto-shredding). The log's integrity survives. Deleting entries or rewriting the hash chain defeats tamper evidence. Legal decides which retention exceptions apply.

### C38
- subtopic: D10.12
- tags: concept

**Q:** Where and how should an agent set expectations about its capabilities?

**A:** At session start, with a short, concrete statement of what it can and cannot do, and again at the point of need, when a request exceeds a limit: explain the limit, confirm that nothing was done, and offer the correct alternative path. Generic disclaimers and terms-of-service text do not work.

### C39
- subtopic: D10.12
- tags: concept

**Q:** Under the EU AI Act's transparency obligations, what must users of a conversational agent be told?

**A:** That they are interacting with an AI system, unless it is obvious from context (Article 50). This is the minimum; good design also discloses relevant limits such as data freshness ("information as of…") and what the agent cannot do.

### C40
- subtopic: D10.12
- tags: trap

**Q:** An agent processes 50 of 120 items because of a limit and replies "Done." What is the principle it violated?

**A:** Honest completion reporting: state known limits up front, and report partial results with counts done and remaining, the reason, and next steps. A false "complete" leads users to act on work that was never done.
