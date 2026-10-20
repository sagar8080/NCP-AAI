---
id: bank-D10
title: "D10 Question Bank"
theme: "Human-AI Interaction and Oversight — intermediate to hard"
---

### Q1
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A LangGraph node posts a "please review this contract amendment" message to a Slack channel and then calls `interrupt()` so a lawyer can approve. The graph uses a persistent checkpointer. Reviewers report that the Slack message appears twice for every amendment: once when the run pauses and again right after they approve. After that second message, the run continues on the same thread and applies the approved amendment correctly. What is the MOST likely cause and fix?

A. The checkpointer is writing two checkpoints per step. Switch to an in-memory checkpointer so only one state snapshot is kept per thread and the message is sent once.
B. The resume call is using a new `thread_id`, which starts the graph from the beginning. Reuse the original `thread_id` when resuming.
C. On resume the node re-executes from its start, so code before `interrupt()` runs again. Move the notification into its own earlier node or make it idempotent.
D. `interrupt()` cannot be used inside a node that has side effects. Replace it with `interrupt_after` on the node so the pause happens once the message has been sent.

#### Explanation
In LangGraph, resuming with `Command(resume=...)` restarts the node that called `interrupt()` from the beginning; the value passed to resume becomes the return value of `interrupt()`. Any side effect placed before the interrupt therefore runs again. The documented guidance is to keep pre-interrupt side effects idempotent or to move them into a separate node that completes (and is checkpointed) before the approval node.

- **A:** The number of checkpoints does not cause a repeated side effect, and an in-memory checkpointer loses the paused state if the process restarts.
- **B:** A new `thread_id` would start a fresh run with no pending approval; the symptom here is a duplicate message within the same resumed run.
- **D:** `interrupt()` works in any node; the problem is only where the side effect sits relative to it. `interrupt_after` is a static breakpoint and does not fix the duplicated call.

### Q2
- domain: D10
- subtopic: D10.2
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A telecom operator's agent automatically categorizes and routes incoming support tickets. No one approves individual routings, but a team lead watches a live dashboard of routing volumes and misroute rates and can pause the agent or reassign tickets at any time. Which oversight model does this describe?

A. Human-on-the-loop
B. Human-in-the-loop
C. Human-out-of-the-loop
D. Human-in-command with dual control

#### Explanation
The agent acts without per-action approval, while a human supervises in real time and keeps the ability to intervene (pause, reassign). That is the definition of human-on-the-loop.

- **B:** Human-in-the-loop means a human approves or completes each decision before it takes effect, which is not happening here.
- **C:** Out-of-the-loop means no real-time supervision or ability to intervene during operation; here a lead monitors live and can pause.
- **D:** Dual control (two people must both act) is a separate control pattern; nothing in the scenario requires two humans per action.

### Q3
- domain: D10
- subtopic: D10.3
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

An employee-benefits assistant currently hands off to an HR specialist only after the user types "human" three times. Surveys show frustration, and HR finds that some users with complex leave situations spent 20 minutes in loops before reaching a person. Which escalation policy is BEST?

A. Remove the handoff option entirely and improve the agent's answers for complex leave cases, since escalations are expensive and the loops show the agent needs more training data
B. Keep the three-request rule but add an apology message after each request so users feel heard while the agent keeps trying
C. Escalate after a fixed 20-minute session length, since long sessions are the main symptom in the complaints
D. Hand off on the first explicit request, and also escalate automatically on signals such as repeated failed attempts or policy-sensitive topics

#### Explanation
Good escalation honors an explicit request immediately and also detects when the agent is stuck (repeated failures, looping) or when the topic is one that policy reserves for humans (for example, complex leave). Users should not have to fight the agent to reach a person.

- **A:** Removing the path to a human leaves users stuck whenever the agent fails, which is exactly the problem reported.
- **B:** An apology does not reduce the barrier; users still have to ask three times.
- **C:** A time limit is a weak proxy: it escalates long but successful sessions and still makes stuck users wait 20 minutes.

### Q4
- domain: D10
- subtopic: D10.4
- objective: 10.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A market-research agent takes 15–25 minutes to produce a report, running dozens of searches and extractions. Today the UI shows only a spinner, and users often cancel and restart after about five minutes, thinking it is stuck. Which change BEST addresses this?

A. Run the agent in the background and email the report when it is done, removing the in-app view to avoid showing an unfinished state
B. Show live step progress (current step, steps done, sources found) with an estimate, and let users open partial findings
C. Replace the spinner with an animated progress bar that fills over a fixed 20 minutes regardless of actual progress
D. Reduce the number of searches so the report finishes within five minutes, accepting lower coverage in exchange for users waiting

#### Explanation
Progress transparency tells users what the agent is actually doing and that it is making headway, which prevents premature cancellation and builds calibrated trust. Partial findings also let users redirect early if the agent is off track.

- **A:** Background execution can be useful, but removing visibility means users cannot see or correct what the agent is doing.
- **C:** A fake progress bar is dishonest; it misleads users when a run is slow or truly stuck.
- **D:** Cutting work reduces quality to fix what is a communication problem.

### Q5
- domain: D10
- subtopic: D10.5
- objective: 10.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A travel-planning agent answers visa questions. Rules change often, and its retrieved sources are sometimes several months old. What is the BEST way for the agent to communicate uncertainty in its answers?

A. State the answer, name the source and its date, flag when the source may be outdated, and point to the official authority to confirm
B. Append the model's average token log-probability for the answer, converted to a percentage, so users see a precise numeric confidence
C. Avoid mentioning uncertainty, because hedged answers reduce user trust and make the agent look less capable than competing tools
D. Refuse to answer any visa question, since the agent cannot guarantee that its information is current

#### Explanation
Useful uncertainty communication is specific and actionable: it says why the answer might be wrong (the source date) and what the user can do about it (confirm with the authority). This supports appropriate reliance rather than blind trust or blanket distrust.

- **B:** Token log-probabilities are not calibrated estimates of factual correctness and are meaningless to most users.
- **C:** Hiding real uncertainty encourages over-trust, which is the harm to avoid.
- **D:** Blanket refusal throws away useful, mostly correct help; flagging the uncertainty is enough.

### Q6
- domain: D10
- subtopic: D10.6
- objective: 10.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

An insurance-quote agent has had thumbs-up/down buttons for six months. There are 40,000 votes in a database table, but nobody has used them and quality has not improved. Which change would MOST directly turn this feedback into improvements?

A. Replace thumbs with a five-star rating to capture finer-grained sentiment on each quote the agent produces
B. Show the running thumbs-up percentage on the public website to motivate the team and build customer confidence
C. Link each vote to its trace, triage thumbs-down by failure type on a regular cadence, and add confirmed failures to the regression eval set
D. Ask users to write a paragraph explaining every vote so that the feedback is richer

#### Explanation
Feedback only helps when it is traceable to the run that produced it and flows into a process: triage, root-cause, fix, and regression tests that stop the failure from coming back. This closes the loop between user signals and engineering work.

- **A:** A finer scale does not solve the real gap, which is that no one acts on the data.
- **B:** Publishing a score is not an improvement mechanism.
- **D:** Mandatory long-form feedback lowers response rates sharply and still leaves no process for using it.

### Q7
- domain: D10
- subtopic: D10.7
- objective: 10.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A scheduling agent receives "Set up 30 minutes with Priya next week." The company directory contains two people named Priya on teams the user works with. What should the agent do?

A. Pick the Priya the user emailed most recently, send the invite, and mention the choice in the confirmation afterward
B. Ask one short question listing both Priyas with their teams as choices, then proceed
C. Ask the user to restate the full request with the person's email, meeting length and preferred times
D. Invite both Priyas, since either one can decline if the invitation was not meant for them

#### Explanation
The ambiguity changes who receives a meeting invite, which is visible to others and awkward to undo. A single, targeted question that offers the concrete options resolves it with minimal effort for the user.

- **A:** Guessing and sending creates an externally visible mistake; telling the user afterward does not unsend the invite.
- **C:** Re-asking for everything wastes the information already given; only the person is ambiguous.
- **D:** Inviting both creates a mistake visible to a third party and pushes the cleanup onto others.

### Q8
- domain: D10
- subtopic: D10.8
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A sales-assistant agent drafts and sends follow-up emails to prospects on behalf of reps. Reps sometimes spot a mistake (wrong name, wrong price) a few seconds after the agent sends. Sent email cannot be recalled. Which design BEST gives reps a practical way to undo mistakes?

A. Have a second LLM proofread every email before sending, so that mistakes are caught automatically and no undo is needed at all
B. Show a "sent" toast and log the email, so that reps can send a correction manually if they notice a problem later on
C. Require the rep to approve every email in a modal dialog before it is sent, including routine meeting confirmations
D. Hold each outgoing email in a short send-delay window with a visible Undo button, and dispatch it only when the window ends

#### Explanation
An action that cannot be reversed once executed can be made undoable by delaying the commit: the email is queued, the user sees exactly what will go out, and Undo cancels it before dispatch. This keeps the agent fast while giving humans a real override window.

- **A:** Automated proofreading reduces some errors but does not give the rep any control, and it will still miss some mistakes.
- **B:** A correction email is damage control, not undo; the prospect still receives the wrong email.
- **C:** Approving every email adds friction to routine messages and leads to approval fatigue.

### Q9
- domain: D10
- subtopic: D10.9
- objective: 10.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

Screen-reader users of an internal support agent say the chat is unusable: while the answer streams, their screen reader announces every few tokens and interrupts itself. Which fix BEST addresses this while keeping streaming for sighted users?

A. Announce through a polite live region only at sentence or message boundaries, and let users choose to hear the answer once complete
B. Disable streaming for all users so that the complete answer appears at once, which removes the problem for screen-reader users as well
C. Add a tooltip explaining that screen readers may behave unexpectedly during streaming output
D. Use an assertive live region so that each new token is read immediately, keeping screen-reader users in sync with the stream

#### Explanation
Assistive technology needs content announced in meaningful units without constant interruption. A polite live region updated at sentence or message boundaries (or on completion, as a user preference) keeps screen-reader output usable while sighted users still get token streaming.

- **B:** Removing streaming for everyone hurts perceived latency for all users when the fix can be targeted.
- **C:** A tooltip documents the barrier instead of removing it.
- **D:** Assertive, per-token announcements are exactly what causes the constant interruptions.

### Q10
- domain: D10
- subtopic: D10.10
- objective: 10.4
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: B, E

An IT-operations agent asks an on-call engineer to approve about 150 actions per night, most of which are routine disk cleanups on non-production hosts. The team wants fewer interruptions while keeping human approval for risky changes. Which TWO changes BEST achieve this? (Choose two.)

A. Auto-approve any request that has not been answered within 10 minutes, so that the queue never builds up overnight
B. Group routine, same-type, low-risk actions into a single periodic digest that the engineer can approve or reject as a group, with per-item exceptions
C. Lower the risk threshold so that more actions require approval, because the engineer is already reviewing them anyway
D. Send all approvals to a shared channel so that whichever engineer is awake can click Approve first
E. Classify actions by risk and let low-risk, reversible actions on non-production hosts run without approval, with logging and sampled audits

#### Explanation
Approval fatigue is reduced by removing low-value prompts (risk tiering with logging and audits for low-risk reversible actions) and by batching homogeneous routine items. Both keep individual human review for risky changes.

- **A:** Timeout-to-approve turns silence into consent, removing oversight exactly when no one is paying attention.
- **C:** More prompts increase fatigue and rubber-stamping.
- **D:** A race to click Approve diffuses responsibility and does not reduce the volume.

### Q11
- domain: D10
- subtopic: D10.11
- objective: 10.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A payroll agent requires manager approval before changing an employee's salary. The approval service currently writes one row per approval: `request_id, approved=true`. An internal auditor says this record cannot support an investigation. Which record design BEST fixes the gap?

A. Add the approver's free-text comment to the row, so that the manager's reasoning is available whenever it is needed later
B. Also store the full LLM prompt and completion that produced the proposed change, so the model's reasoning can be reviewed
C. Record the authenticated approver, the decision, a timestamp, the exact proposed change shown, any edits, and a reason, all linked to the run's trace
D. Keep the current row but also write the same data to a second database for redundancy

#### Explanation
An audit record for a human decision must answer who decided (an authenticated identity), what exactly they saw and decided on (the specific proposal, including edits), when, why, and how it links to the agent run that produced the proposal. Without these, investigators cannot reconstruct accountability.

- **A:** A comment helps with "why" but still misses who (authenticated), what exactly was approved, and when.
- **B:** Model internals describe the agent, not the human decision; the approver identity and the approved content are still missing.
- **D:** Duplicating an incomplete record does not make it complete.

### Q12
- domain: D10
- subtopic: D10.12
- objective: 10.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A company rolls out a coding agent that can read the repository, run tests in a sandbox and open pull requests, but cannot merge, deploy or access production data. New users keep asking it to "deploy to staging" and get confused by failures. What is the BEST way to set expectations?

A. Add a long disclaimer in the agent's first message: "I am an AI and may make mistakes. Please verify everything I produce before using it."
B. Show a short capability card at session start (can and cannot do), and restate the relevant limit when a request exceeds it
C. Let the agent attempt deployment commands and return the raw permission errors, so that users learn the limits through experience
D. Publish a detailed capabilities page on the internal wiki and link to it from the team's onboarding checklist

#### Explanation
Expectations are best set concretely and at the point of need: a brief statement of capabilities and limits at the start, and a specific explanation (plus an alternative path) whenever a request exceeds them.

- **A:** Generic disclaimers do not tell users what the agent can or cannot do and are quickly ignored.
- **C:** Learning from raw errors is frustrating and wastes time; it also risks users thinking the agent is broken.
- **D:** Documentation away from the moment of use rarely changes behavior in the tool.

### Q13
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A developer adds an approval step to a NeMo Agent Toolkit tool. Inside the tool, they call `Context.get().user_interaction_manager.prompt_user_input(...)` with a `HumanPromptRadio` offering "Approve", "Edit" and "Reject". When they test with `nat run`, the prompt does not work as expected, although a plain-text prompt works fine. What is the MOST likely explanation?

A. `prompt_user_input` must be called from the workflow's top-level agent, not from inside a tool function, so the radio prompt is ignored when a tool calls it
B. Radio prompts require the tool to be registered as an MCP server before they can be rendered to the user
C. Interactive prompts are disabled unless the workflow is configured with a persistent checkpointer, and only text prompts bypass that requirement
D. `nat run` supports only the text prompt model; richer prompt types such as radio need a front end served with `nat serve`

#### Explanation
The NeMo Agent Toolkit documentation states that all human-in-the-loop interaction models are supported by `nat serve`, while `nat run` supports only `HumanPromptText`. Testing a radio-style approval therefore requires the served front end (for example, with WebSocket mode enabled in the UI), or falling back to a text prompt.

NVIDIA implementation reference: [Toolkit framework integration](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/existing-agents/index.html).

- **A:** The toolkit's own HITL examples call the user interaction manager from inside a tool or function; this is the intended pattern.
- **B:** MCP registration is unrelated to how interactive prompts are rendered.
- **C:** No checkpointer requirement governs these prompts; the difference is the front end, not persistence.

### Q14
- domain: D10
- subtopic: D10.2
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A platform team is deciding, per action type, whether its agents run with human-in-the-loop, human-on-the-loop or no real-time human oversight. Which factor is LEAST relevant to that choice?

A. Whether the action can be reversed, and how quickly, once it has been executed
B. How many people or systems a wrong action would affect before someone notices it
C. Whether the agent is implemented as a ReAct loop or as a plan-and-execute workflow
D. Whether a regulation or internal policy requires a named human to authorize this type of decision

#### Explanation
Oversight level should follow the risk of the action: reversibility, blast radius, and legal or policy requirements. The agent's internal reasoning pattern does not change the consequences of the action, so it is the least relevant factor.

- **A:** Reversibility is a primary driver: irreversible actions usually need pre-execution approval.
- **B:** Blast radius determines how much harm occurs before detection, which drives the need for approval or live supervision.
- **D:** A legal or policy mandate can require in-the-loop authorization regardless of measured risk.

### Q15
- domain: D10
- subtopic: D10.3
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

An e-commerce chat agent escalates to live agents. After a handoff, customers sometimes receive replies from both the bot and the human, which contradict each other. What is the BEST fix?

A. Make handoff an explicit ownership change: the bot stops replying once a human accepts the conversation, and tells the customer a person is joining
B. Let the bot keep answering while the human reads up, then have the human correct anything wrong after they take over
C. Have the bot's replies go to the human for approval after handoff, so the human can choose which ones reach the customer
D. Close the chat and ask the customer to start a new session with the human support team through a separate contact form

#### Explanation
A handoff must transfer control, not just information. The conversation needs a clear owner state so that only one party responds, and the customer should be told what is happening and roughly how long it will take.

- **B:** Parallel replies are the cause of the contradictions.
- **C:** This makes the human an approver of bot replies, adding work and delay without a clear owner.
- **D:** Restarting in another channel loses the context and makes the customer repeat themselves.

### Q16
- domain: D10
- subtopic: D10.5
- objective: 10.3
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: A, D

A bank's anti-money-laundering team uses an agent that flags transactions and drafts a suspicion narrative. Investigators confirm almost every flag. Management suspects automation bias but has no way to measure it. Which TWO practices would BEST measure or reduce over-reliance? (Choose two.)

A. Periodically insert known-outcome test cases into the review queue and track how often investigators catch the deliberately wrong ones
B. Display the agent's narrative in a larger, bold font so investigators notice it before they read the underlying transaction data
C. Increase the number of flags each investigator must clear per day, so that the agent's productivity gain is realized in full
D. Show the specific transactions and rules behind each flag, and highlight evidence that points against suspicion alongside evidence that supports it
E. Hide the agent's recommendation entirely and ask investigators to assess every transaction from scratch

#### Explanation
Seeded known-outcome cases measure whether reviewers are really checking, which turns a suspicion of automation bias into a metric. Presenting the underlying evidence, including disconfirming evidence, gives reviewers something to verify and counters the pull of the recommendation.

- **B:** Making the recommendation more prominent increases anchoring on it.
- **C:** Higher throughput pressure encourages rubber-stamping.
- **E:** Removing the recommendation discards the agent's value; the aim is appropriate reliance, not no reliance.

### Q17
- domain: D10
- subtopic: D10.6
- objective: 10.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A coding assistant suggests multi-line code completions in an IDE. The team wants implicit (behavioral) feedback to find weak suggestions. Which signal is LEAST reliable as an indicator of suggestion quality?

A. The suggestion is accepted and then mostly deleted or rewritten within a couple of minutes
B. The suggestion is accepted and the code then passes the project's existing tests on the next run
C. The suggestion is dismissed immediately while the developer keeps typing their own code
D. The number of seconds the suggestion stays visible on screen before any action is taken

#### Explanation
Dwell time is ambiguous: a long display can mean careful reading, distraction, or confusion. The other signals map directly to whether the suggestion was useful or not.

- **A:** Accept-then-rewrite is a strong negative signal that the suggestion was wrong or poor.
- **B:** Acceptance followed by passing tests is a reasonable positive signal of correctness.
- **C:** Immediate dismissal is a clear signal that the suggestion was not wanted.

### Q18
- domain: D10
- subtopic: D10.8
- objective: 10.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A logistics agent re-optimizes delivery routes every 15 minutes. A dispatcher manually moves a priority delivery to a specific driver, but on the next cycle the agent moves it back because its objective function prefers the original assignment. What is the BEST design fix?

A. Increase the re-optimization interval to 60 minutes so that manual changes last longer before being overwritten by the next cycle
B. Store the dispatcher's change as a visible pinned constraint that the optimizer must respect until a human releases it
C. Show the dispatcher a warning that manual changes may be overwritten, so they can re-apply the change after each cycle if needed
D. Retrain the optimizer's objective to prefer the dispatcher's historical choices, so that it agrees with manual changes in future

#### Explanation
A human override must actually take effect and persist. Treating it as a hard constraint in the agent's state (visible as pinned, releasable by a human) respects the decision without disabling the rest of the optimization.

- **A:** A longer interval only delays the overwrite and reduces responsiveness for everything else.
- **C:** Warning users that their overrides will be ignored does not make the override work.
- **D:** Learning from past overrides may help later, but it does not guarantee this override is respected now.

### Q19
- domain: D10
- subtopic: D10.9
- objective: 10.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A parts-ordering voice agent built on Riva ASR keeps mis-transcribing the company's product codes and brand names (for example, hearing "Zentrix" as "cent tricks"), so callers must repeat themselves. The team needs a fix it can ship this week without collecting training data. Which approach is BEST?

A. Fine-tune the acoustic model on several hundred hours of recorded customer calls before launch, then redeploy the updated model
B. Switch the agent to a text-only chat channel, since voice recognition cannot handle proper nouns
C. Pass the product vocabulary as boosted words at request time, and confirm recognized codes back to the caller before ordering
D. Ask callers to spell every product name letter by letter using the NATO phonetic alphabet

#### Explanation
Riva ASR supports word boosting: a list of words of interest, with weights, passed at request time to bias decoding toward them, with no retraining. Confirming critical entities back to the caller catches the remaining errors before an order is placed.

NVIDIA implementation reference: [Toolkit framework integration](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/existing-agents/index.html).

- **A:** Fine-tuning can help but requires data collection and training time the team does not have.
- **B:** Dropping voice removes the channel users need; domain vocabulary is a known, fixable issue.
- **D:** Forcing spelling for every name is tedious and hurts accessibility; it is a last-resort fallback, not a default.

### Q20
- domain: D10
- subtopic: D10.12
- objective: 10.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

An internal policy assistant answers from a document index that is rebuilt every Sunday. Employees ask about policies announced on Tuesday and receive confident answers based on the old versions. Which change BEST sets correct expectations?

A. Show an "information current as of" date with answers, and state that recently announced changes may not yet be included
B. Tell the model to answer policy questions more cautiously in general, using hedging phrases such as "it seems" or "possibly"
C. Rebuild the index every hour, and remove any reference to update timing from the user interface
D. Show a banner on the login page explaining how retrieval-augmented generation works and why models can hallucinate

#### Explanation
Users need to know the specific limit that affects them: how fresh the knowledge is. An "as of" date on answers, plus an explicit note that recent changes may be missing, lets them calibrate reliance and check the latest announcements.

- **B:** Generic hedging does not tell users what the limitation is, and it weakens trust in answers that are correct.
- **C:** More frequent updates reduce the gap but never remove it; hiding freshness still leaves users unable to judge.
- **D:** A general explanation of RAG does not tell users about this specific freshness limit.

### Q21
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit interactive workflow requests a radio-choice approval. It works through the served UI but not with nat run’s text interaction. Which integration assumption is wrong?

A. Radio choices require a larger NIM GPU profile
B. Use a client supporting the requested interactive prompt type
C. The model must be fine-tuned to enable CLI widgets
D. A reranker must order the radio options

#### Explanation
Toolkit interactive prompt types require a compatible client. Preserve the approval semantics and use an interface that can collect the required response.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/interactive-workflows.html).

- **A:** UI prompt support is unrelated to inference capacity.
- **C:** Frontend rendering is not learned model behavior.
- **D:** Ranking is unrelated to the unsupported interface type.

### Q22
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A treasury agent proposes foreign-exchange hedges. Proposals above a notional limit pause for a risk officer, whose review UI supports approve, reject, and edit (changing the amount or counterparty before execution). The pre-execution policy engine checks counterparty limits and sanctions lists when the agent creates a proposal. During testing, an officer edits a counterparty to one that is on an internal restricted list, and the trade executes. What is the BEST fix?

A. Remove the edit option so that officers can only approve or reject, and have the agent create a new proposal whenever changes are needed
B. Show the restricted list in the review UI so that officers can check it themselves before editing a counterparty
C. Require a second officer to approve any edited proposal, so that two people must agree before an edited trade executes
D. Run the edited arguments through the same policy checks as agent proposals before execution, and log the edit as part of the decision

#### Explanation
An edit by a human creates a new payload that has not been checked. Controls that apply to agent proposals must also apply to human-edited arguments at execution time, and the edit itself belongs in the audit record. This keeps the useful edit capability while closing the bypass.

- **A:** Removing edit makes the reviewer's job slower and pushes changes through another agent cycle; the real gap is missing validation at execution.
- **B:** Relying on the officer's manual check is exactly the weak control that failed.
- **C:** A second approver may also miss the restriction; automated policy checks are the reliable control for a known list.

### Q23
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A CRM data-maintenance agent has a single `tools` node that runs all tool calls: searches, record reads, and bulk deletes. Policy requires human approval only for deletes affecting more than 100 records. The team compiled the graph with `interrupt_before=["tools"]`, and reviewers now approve hundreds of harmless searches a day. What is the BEST way to meet the policy?

A. Call `interrupt()` dynamically inside the delete path only when the count exceeds 100, passing the record count and a sample
B. Keep the static breakpoint but auto-approve any interrupt that reviewers do not answer within five minutes during working hours
C. Change the breakpoint to `interrupt_after=["tools"]` so reviewers see results after execution and can report any bad deletes
D. Split every tool into its own node and add `interrupt_before` for each of them, so that reviewers can choose which nodes to skip

#### Explanation
Static breakpoints pause on every entry to a node, regardless of what the tool call will do. A dynamic `interrupt()` placed in the delete path and conditioned on the policy threshold pauses only when approval is actually required, and it can surface the information the reviewer needs (count, sample).

- **B:** Timeout-to-approve silently removes the gate for large deletes when reviewers are busy.
- **C:** Reviewing after a bulk delete is too late; the policy requires pre-execution approval.
- **D:** Breakpoints on every node reproduce the same fatigue; the threshold condition is still missing.

### Q24
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A purchasing agent pauses for manager approval before placing spot-market orders for raw materials. Its checkpointed runs can wait days. An order proposed on Friday at a quoted price was approved on Monday and executed, but the supplier's price had risen 18% over the weekend. The approval was never reconsidered at the higher price. What is the BEST design change?

A. Require managers to respond within one hour, and reject any request that is still pending after the hour has passed
B. Show the manager the price history for the last 30 days at approval time, so they can anticipate likely price changes
C. On resume, re-check the preconditions the approval relied on (price within tolerance, quote validity) and re-request approval if they changed
D. Store the approval as a hash of the proposal so that the executed order can be proven identical to the approved one

#### Explanation
An approval is given for a specific state of the world. When a paused run resumes long after the proposal, the executor must re-validate the facts the approval depended on, within a defined tolerance, and go back to the human if they have changed. Approvals should also carry an expiry.

- **A:** A short deadline reduces staleness but rejects legitimate late approvals and still does not catch changes within the hour.
- **B:** Historical prices help the manager guess but do not stop execution at a price they never saw.
- **D:** Hash-binding proves the executed order matches the approved payload; here the payload was identical, but the market changed.

### Q25
- domain: D10
- subtopic: D10.2
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A data-center cooling agent adjusts chiller setpoints and fan speeds. Changes are reversible within minutes, but temperature excursions must be corrected within about 30 seconds to avoid hardware throttling. Facilities engineers want strong oversight. Which oversight model BEST fits?

A. Human-in-the-loop: the agent proposes each setpoint change and an engineer approves it in the building-management console before it is applied
B. Human-on-the-loop: the agent acts inside hard safety limits, engineers monitor live and can override, and out-of-limit actions escalate
C. Human-out-of-the-loop: the agent runs autonomously and engineers review a weekly report of all setpoint changes and incidents
D. Human-in-the-loop for all changes during business hours and fully autonomous operation at night, when fewer engineers are on shift

#### Explanation
The response-time constraint rules out per-action approval, because a human cannot reliably approve within 30 seconds. Because changes are reversible and can be bounded, supervisory oversight with hard limits, live monitoring, override and escalation keeps humans in control of the system without being in the path of every action.

- **A:** Per-action approval cannot meet the 30-second correction requirement.
- **C:** A weekly report provides no real-time ability to intervene for a system with physical consequences.
- **D:** Oversight is chosen by time of day rather than risk, and daytime approvals still miss the response-time requirement.

### Q26
- domain: D10
- subtopic: D10.2
- objective: 10.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C

An accounts-payable agent has run for four months with human-in-the-loop approval of every invoice payment under $5,000. Leadership wants to move this tier to human-on-the-loop. Which TWO pieces of evidence BEST justify the change? (Choose two.)

A. A measured error rate within the agreed tolerance on a representative, risk-stratified sample, from independent checks rather than approver agreement
B. The fact that approvers approved 99.7% of proposals over the four months without changes
C. A tested ability to detect and reverse a wrong payment (monitoring, alerts, stop control and recovery procedure) within the tolerance window
D. A newer, larger model now being available, which scores higher on public reasoning benchmarks
E. Positive feedback from approvers, who say the approval step feels unnecessary and slows down their day

#### Explanation
Reducing oversight requires evidence that the agent performs within tolerance (measured independently, across risk strata) and that the on-the-loop controls actually work: someone can detect and correct a failure in time. Those are the two conditions human-on-the-loop depends on.

- **B:** A very high approval rate may reflect rubber-stamping rather than correctness; it is not independent evidence.
- **D:** Generic benchmark gains do not measure this agent's error rate on these invoices.
- **E:** Approver sentiment signals fatigue, not safety.

### Q27
- domain: D10
- subtopic: D10.3
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A mobile carrier's support agent generates an LLM-written handoff summary for human agents. In a quality review, 3% of summaries stated "identity verified" when verification had actually failed, and a human agent then changed a SIM on an unverified account. What is the BEST redesign of the handoff?

A. Fill safety-relevant fields such as verification status from system-of-record state; use the LLM only for the labeled narrative
B. Add an instruction to the summarization prompt telling the model never to claim verification unless the transcript clearly shows it
C. Remove summaries and send only the raw transcript, so that human agents read exactly what happened in the conversation themselves
D. Use a larger model for summarization, since hallucination rates generally drop as model size increases on summarization tasks

#### Explanation
Facts that gate human actions (identity verification, amounts, account IDs) must come from authoritative structured state, not from generated text. The LLM can still write the helpful narrative, but the fields that drive decisions are deterministic and cannot be hallucinated.

- **B:** A prompt instruction lowers but does not eliminate hallucination; a safety-critical field still depends on generated text.
- **C:** Raw transcripts slow handoffs and humans can still misread them; the problem is the trustworthiness of specific fields.
- **D:** A bigger model does not guarantee zero hallucinations on a field that gates a risky action.

### Q28
- domain: D10
- subtopic: D10.3
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A mental-health-adjacent wellness app's chat agent supports stress management and journaling. The team is defining triggers for escalating a conversation to a trained human counselor. All of the following are appropriate escalation triggers EXCEPT:

A. The user expresses thoughts of self-harm or describes a crisis situation, even if the wording is indirect
B. The user explicitly asks to talk with a person, even while the agent's replies seem helpful to them
C. The agent has failed to resolve the same request after several turns and the user's messages show growing distress
D. The user brings up a topic outside the app's scope, such as a question about how to export their journal entries

#### Explanation
Escalation to a human counselor is for risk (crisis signals), explicit requests, and cases where the agent is failing someone in distress. An out-of-scope but low-risk product question should be answered, redirected to help content or routed to regular support, not sent to a counselor.

- **A:** Crisis signals are the most important trigger for immediate human involvement.
- **B:** Honoring an explicit request for a person is a basic escalation rule.
- **C:** Repeated failure combined with rising distress means the agent is not helping and a human should take over.

### Q29
- domain: D10
- subtopic: D10.4
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A cloud-cost agent investigates spending anomalies and recommends actions such as resizing instances. Its explanation panel shows raw tool-call JSON and API responses. Finance managers, the main users, say they cannot tell why a recommendation was made, while platform engineers find the panel useful. Which change BEST serves both groups?

A. Replace the panel with a model-written paragraph explaining its reasoning, since natural language is easier for finance managers to read
B. Keep the raw JSON panel but add a glossary page that explains each API field name so finance managers can interpret the output
C. Lead with a plain-language summary (cost driver, data used, expected saving) and let users expand the exact tool calls beneath it
D. Build separate agents for finance and engineering users, each with its own explanation format and recommendations

#### Explanation
Explanations should be layered by audience: a readable summary grounded in the actual evidence first, with the verifiable detail (exact tool calls and results) available on demand. Both groups get what they need from the same run.

- **A:** A free-form paragraph can drift from what actually happened and removes the detail that engineers use to verify.
- **B:** A glossary still forces finance managers to read raw JSON to understand a recommendation.
- **D:** Duplicate agents add cost and can diverge; the problem is presentation, not the agent.

### Q30
- domain: D10
- subtopic: D10.4
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A spreadsheet agent applies multi-step transformations to finance workbooks (renaming columns, rewriting formulas, deleting rows). Before running, it shows a numbered natural-language plan that users approve. Post-incident reviews find users approved plans such as "clean up duplicate rows" that deleted rows they needed. Which change BEST lets users see what they are approving?

A. Make the plan more detailed, describing each step in several sentences and explaining the reasoning behind every transformation
B. Dry-run the plan and show a preview of the concrete changes (cells, formulas, rows affected) for approval before applying
C. Ask the user to type "I understand" before approving any plan that includes a deletion step, to ensure they have read it
D. Show the agent's confidence for each plan step and require manual review only for steps with confidence below 70%

#### Explanation
Plan text describes intent; a dry-run diff shows effects. When the risk is in what the plan actually changes (which rows count as duplicates), users must see the concrete changes before they are applied.

- **A:** Longer descriptions still hide which rows will actually be deleted and add reading burden.
- **C:** A typed acknowledgment adds friction but gives no new information about the effect.
- **D:** Model confidence in a step does not show which rows it will delete, and it can be high when the interpretation is wrong.

### Q31
- domain: D10
- subtopic: D10.4
- objective: 10.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A health-insurance agent decides whether a claim can be fast-tracked. Regulators require that any explanation shown to reviewers reflect what the system actually did. Which TWO explanation elements BEST meet this requirement? (Choose two.)

A. A rationale the model writes after the decision, explaining in its own words why fast-tracking was appropriate for this claim
B. The actual tool calls made during the run, with their arguments and results, taken directly from the execution trace
C. A generic description of how the agent works, taken from the product documentation and shown beside every decision
D. The specific policy passages and claim-record fields that were retrieved and passed to the decision step, with links to their sources
E. A confidence percentage generated by asking the model how sure it is about its decision on the claim

#### Explanation
Faithful explanations come from records of what happened: the executed tool calls from the trace and the exact evidence that fed the decision step. These are verifiable facts about the run.

- **A:** A post-hoc rationale is generated separately and may not match the process that produced the decision.
- **C:** Generic documentation says nothing about this particular decision.
- **E:** Self-reported confidence is another generated output, not a record of the run, and is often poorly calibrated.

### Q32
- domain: D10
- subtopic: D10.5
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A contract-review agent labels each flagged clause "high", "medium" or "low" confidence based on the model's own verbal estimate. An analysis of 2,000 reviewed clauses shows that "high" labels are correct 71% of the time and "medium" labels 68% of the time. Reviewers skip checking "high" items. What should the team do FIRST?

A. Calibrate the labels against labeled outcomes (map scores to observed accuracy per bin on held-out data), and show levels only once they separate
B. Remove confidence labels entirely and never show any uncertainty information to reviewers in the review interface again
C. Prompt the model to be more conservative, so that it assigns "high" less often and "medium" or "low" more often
D. Color "high" labels green and "low" labels red to make the confidence levels easier for reviewers to scan

#### Explanation
The labels are uncalibrated: "high" and "medium" have almost the same accuracy, so reviewers are being misled into skipping 29% wrong items. The first step is to calibrate against real outcomes and only show levels that correspond to meaningfully different accuracy.

- **B:** Well-calibrated uncertainty is valuable for routing review effort; removing it permanently discards that value.
- **C:** Changing how often "high" is used does not make it correspond to real accuracy.
- **D:** Color coding strengthens reliance on labels that are currently misleading.

### Q33
- domain: D10
- subtopic: D10.5
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A code-review agent comments on pull requests and ends with "LGTM" when it finds no issues. Developers have started merging after an agent "LGTM" without human review. A recent outage came from a race condition in a file the agent had skipped because the diff exceeded its context budget. Which change BEST addresses the over-trust?

A. Remove the "LGTM" message and have the agent post nothing at all when it finds no issues, so that developers are not reassured by it
B. Increase the agent's context window so that it can review every file in large pull requests without skipping any of them
C. Block all merges until the agent approves, so that the agent's review becomes the required gate for every pull request
D. Have the agent list what it did and did not review (files skipped, checks not run), and require human review of uncovered areas

#### Explanation
The over-trust comes from users assuming the agent's approval covered everything. Stating the scope of the review, including gaps, lets humans direct their attention where the agent did not look, and a rule requiring human review of uncovered areas restores meaningful oversight.

- **A:** Silence is ambiguous, and developers may still treat it as a pass.
- **B:** A bigger context helps this case but does not address the general pattern of treating the agent's approval as complete.
- **C:** Making the agent a mandatory gate increases reliance on it rather than restoring human review.

### Q34
- domain: D10
- subtopic: D10.5
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A radiology practice uses an agent that pre-drafts findings for radiologists to confirm. Leadership wants to reduce automation bias. Which measure is LEAST likely to help?

A. For a random sample of studies, have radiologists record their own read before the agent's draft is shown, and compare results
B. Highlight the image regions and prior-study comparisons that each drafted finding is based on, so they can be checked quickly
C. Add a line at the bottom of every draft reminding radiologists that AI output should always be independently verified
D. Track per-radiologist agreement rates and time-to-confirm, and follow up when the patterns suggest drafts are confirmed without review

#### Explanation
Static reminders are quickly ignored and do not change how people work. The other measures create independent judgments, give reviewers evidence to check, or detect rubber-stamping, which are known ways to counter automation bias.

- **A:** Independent reads on a sample measure real agreement and keep reviewers practiced.
- **B:** Showing the basis for each finding makes verification fast and concrete.
- **D:** Monitoring agreement and review time detects when oversight has become nominal.

### Q35
- domain: D10
- subtopic: D10.6
- objective: 10.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A consumer-electronics support agent collected 60,000 thumbs-up responses. The team fine-tuned the model on them as positive examples. After deployment, answers became longer and more apologetic, and first-contact resolution dropped. Which explanation and next step are BEST?

A. The fine-tuning learning rate was too high; retrain on the same data with a smaller learning rate and more epochs
B. Thumbs-up reflect tone and politeness as much as correctness; validate against outcomes (resolution) and use triaged feedback in evals before training
C. The thumbs-up data was too small; collect at least ten times more votes before trying fine-tuning again
D. Users dislike long answers; add a hard token limit to all responses and keep the fine-tuned model in production

#### Explanation
Raw thumbs-up is a biased proxy: it rewards style and agreeableness, and it comes from a self-selected subset of users. Using it directly as training signal optimized for the proxy and hurt the real goal. Feedback should be triaged and checked against outcome metrics, and it should feed evaluation before it drives training.

- **A:** Hyperparameters do not fix a training signal that rewards the wrong behavior.
- **C:** More of the same biased signal would reinforce the same drift.
- **D:** A token cap treats one symptom while keeping a model trained on a misleading signal.

### Q36
- domain: D10
- subtopic: D10.6
- objective: 10.2
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A travel-booking agent runs 8–15 steps per request (search, compare, hold, book). It collects one thumbs rating on the final message. Engineers cannot tell whether failures come from searching, filtering or booking, and many thumbs-down comments just say "wrong". Which feedback design BEST supports diagnosis?

A. Let users flag a specific step or result (for example, "wrong dates" on a hold) linked to that step's span, and capture their corrections
B. Add a second thumbs rating at the end of the conversation so that there are two data points for every request
C. Replace thumbs with a required 1–10 rating that users must give before they can close the conversation window
D. Ask an LLM judge to rate every final answer and use its scores instead of user feedback, since users give vague reasons

#### Explanation
In multi-step agents, final-answer feedback rarely identifies the failing step. Letting users flag the specific step or artifact, tied to its span in the trace, and capturing their corrections (the right dates, the right hotel) gives engineers precise failure data and ready-made eval cases.

- **B:** Two ratings of the whole conversation still do not identify the failing step.
- **C:** A mandatory score adds friction and still says nothing about which step failed.
- **D:** A judge can complement user feedback, but replacing it discards the users' ground truth about what they wanted.

### Q37
- domain: D10
- subtopic: D10.7
- objective: 10.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A DevOps agent receives "clean up the old branches in the payments repo." The repo has 340 branches; "old" could mean merged, inactive for 90 days, or created before last quarter. Deleted branches without open pull requests are not recoverable under the company's hosting settings. What should the agent do?

A. Apply its most common interpretation (merged branches), delete them, and report the list afterward so the user can recreate any that were needed
B. Ask the user to write a precise definition of "old" in their own words before it does anything else in the repository
C. Propose a specific interpretation, show the exact branches it would delete under it, and wait for confirmation or a correction
D. Delete only branches inactive for over a year, since that is the most conservative interpretation and unlikely to cause harm

#### Explanation
The action is irreversible and the instruction is ambiguous, so the agent should not act on an assumption. The lowest-effort way to resolve the ambiguity is a concrete proposal with the exact list of affected branches, which the user can confirm or adjust.

- **A:** Acting first on an irreversible operation makes recovery impossible if the guess is wrong.
- **B:** An open-ended question puts all the effort on the user; offering a concrete interpretation is easier to answer.
- **D:** Even a "conservative" guess deletes unrecoverable branches without confirmation.

### Q38
- domain: D10
- subtopic: D10.7
- objective: 10.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, E

A slide-deck generation agent gets many underspecified requests (for example, "make a deck on Q3 results"). Users complain both about too many questions and about decks that miss the mark. Which TWO practices BEST balance clarification against assumptions? (Choose two.)

A. Always ask about audience, length, style, color theme and chart types before starting, so that no assumption is ever made
B. Never ask questions; generate three complete decks with different interpretations and let the user choose one of them
C. For low-impact choices (theme, chart style), proceed with sensible defaults and state them visibly so they are easy to change
D. Ask a generic "Can you clarify what you want?" whenever the request is shorter than a set number of words
E. Ask only about ambiguities that change the result substantially (for example, board versus team audience), offering likely options

#### Explanation
Clarification has a cost. Ask only when the answer materially changes the output, and make the question easy to answer by offering options. For cheap-to-change choices, proceed with visible, easily changed defaults.

- **A:** Asking everything upfront causes the "too many questions" complaint.
- **B:** Generating several full decks multiplies cost and makes the user do the comparison work.
- **D:** Length is a poor ambiguity signal, and generic questions give the user no help answering.

### Q39
- domain: D10
- subtopic: D10.7
- objective: 10.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A data-migration agent runs overnight jobs that take 6–8 hours. Users submit a job at 6 p.m. and leave. Twice, the agent hit an ambiguous column mapping two hours in, paused to ask, and the job was still unfinished the next morning. Which design BEST handles clarification for this workflow?

A. Have the agent always choose the mapping with the highest similarity score and continue, reporting its choices in the morning summary
B. Page the user's on-call phone whenever the agent needs an answer, so that jobs are never left blocked overnight
C. Cancel the job whenever any ambiguity appears, and ask the user to restart it the next day with a clearer specification
D. Run a pre-flight analysis before the user leaves that surfaces ambiguous mappings up front, and later park only unresolved items while other work continues

#### Explanation
For long unattended runs, clarification should be front-loaded: detect ambiguities at submission, while the user is still present. Anything that still comes up later should block only the affected part while the rest of the job proceeds, so the user returns to one decision rather than an idle job.

- **A:** Silent guessing on data mappings can corrupt migrated data that people then trust.
- **B:** Paging users for routine clarification is disruptive and does not scale.
- **C:** Cancelling wastes the whole run and still pushes all clarification to the next day.

### Q40
- domain: D10
- subtopic: D10.8
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A LangGraph research agent with a persistent checkpointer ran ten nodes. The user notices that at node 3 the agent chose the wrong market segment, and nodes 4–10 built on that choice. Nodes 1–2 performed expensive data pulls that were correct. The user wants to correct the choice and continue without repeating nodes 1–2, and compliance wants the original run kept. What is the BEST approach?

A. Start a new thread with a corrected prompt, since checkpoints cannot be modified once written by the graph
B. Find the checkpoint after node 2 with `get_state_history`, `update_state` it with the corrected segment, and resume from the fork
C. Delete checkpoints 3–10 from the checkpointer database, then resume the thread so that it continues from the checkpoint saved after node 2
D. Call `interrupt()` from outside the graph on the finished thread, then send `Command(resume=...)` with the corrected segment

#### Explanation
LangGraph time travel lets you list a thread's checkpoints, update state at an earlier checkpoint, and resume from there. `update_state` creates a new checkpoint that branches from the chosen point without rolling back the original history, so the expensive earlier work is reused and the original run remains for compliance.

- **A:** A new thread repeats the expensive data pulls.
- **C:** Deleting checkpoints destroys the history compliance wants to keep, and it is not the supported way to fork.
- **D:** `interrupt()` is called inside a node during execution; it is not an external way to rewind a completed run.

### Q41
- domain: D10
- subtopic: D10.8
- objective: 10.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A property-management agent performs actions for landlords: updating listings, sending tenant notices, adjusting rent in the ledger, and issuing security-deposit refunds by bank transfer. Landlords want an Undo button. Which TWO design decisions are BEST? (Choose two.)

A. For reversible actions (listing edits, ledger adjustments), record each action with a defined compensating action so Undo can reverse it
B. Offer the same Undo button for every action, including bank transfers, and handle refunds that cannot be reversed by emailing support
C. Make Undo restore a nightly database snapshot, which reverts every action taken since the snapshot was created
D. Mark irreversible actions (sent notices, bank transfers) as having no undo, and ask for explicit confirmation before they run
E. Hide Undo after 24 hours, since landlords rarely need to reverse actions after a day has passed

#### Explanation
Undo must be honest. For reversible actions, recording a compensating action makes Undo reliable. For actions that cannot be reversed, the right control is before the action: tell the user it cannot be undone and ask for confirmation.

- **B:** An Undo button that cannot actually undo a transfer creates false confidence.
- **C:** Restoring a snapshot also reverts unrelated, correct changes and cannot reverse external effects such as sent notices.
- **E:** An arbitrary time limit is not the key issue; the question is which actions are actually reversible.

### Q42
- domain: D10
- subtopic: D10.8
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A grocery-delivery assistant has long-term memory of user preferences. A user moved and said, "Stop using my old address." Two weeks later the agent again suggests delivery to the old address, because a stored memory of "usual delivery address" still ranks highly in retrieval. What is the BEST fix?

A. Let users view and edit remembered facts, and store corrections as overrides that replace or invalidate the old memory rather than competing with it
B. Increase the recency weight in memory retrieval so that newer statements usually outrank older ones when both are retrieved
C. Add a system-prompt instruction telling the agent to always ask for confirmation of the address before every order is placed
D. Delete all long-term memory for any user who corrects the agent, so no outdated information can resurface in future sessions

#### Explanation
A user override must be authoritative. Recording the correction as an update that supersedes the old memory (and letting users see and edit what is remembered) makes the override stick, instead of hoping retrieval ranks the correction above the stale fact.

- **B:** Recency weighting makes the correction more likely to win but does not guarantee it; the stale fact can still surface.
- **C:** Confirming every order adds friction for everyone and does not fix the stale memory.
- **D:** Wiping all memory punishes users who correct the agent and loses useful preferences.

### Q43
- domain: D10
- subtopic: D10.9
- objective: 10.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C

A public-sector analytics agent answers questions with charts and requires users to confirm before it exports datasets. An accessibility audit against WCAG finds problems for blind users and for users with motor impairments. Which TWO changes BEST address the findings? (Choose two.)

A. Mark high-risk exports in red and low-risk exports in green so the risk level is visible at a glance in the confirmation dialog
B. Provide a text summary of each chart's key finding plus an accessible data table, rather than only a generic image description
C. Make the confirmation dialog fully keyboard-operable with correct focus handling, and let users extend or disable its auto-dismiss timeout
D. Read every answer aloud automatically with text-to-speech as soon as it appears, for all users of the analytics agent
E. Add a CAPTCHA to the export confirmation to ensure that a human, not a script, is approving each dataset export

#### Explanation
Blind users need the information in charts in text form (key finding plus data), and users with motor impairments need controls that work without a mouse and time limits they can adjust. These fixes map directly to the audit findings.

- **A:** Color-only cues fail users with color-vision deficiencies and blind users; they need text or other cues too.
- **D:** Auto-playing speech conflicts with users' own screen readers and is not wanted by many users.
- **E:** CAPTCHAs are a known accessibility barrier and do not add meaningful oversight.

### Q44
- domain: D10
- subtopic: D10.9
- objective: 10.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A field-service voice agent built with speech recognition and synthesis helps technicians look up repair procedures while their hands are busy. A lookup takes 4–6 seconds (retrieval plus LLM). Technicians say the agent "goes dead" after they speak and they repeat themselves, which triggers duplicate lookups. What is the BEST design change?

A. Play a continuous beeping tone during every lookup so that technicians know the agent is still processing their request
B. Switch from streaming to offline TTS so that the full answer is synthesized in one piece before any audio is played
C. Speak a brief acknowledgment at once, stream the answer with streaming TTS as it is generated, and ignore duplicate requests mid-lookup
D. Tell technicians during onboarding that lookups take about five seconds, and ask them not to repeat their request while waiting for the answer

#### Explanation
Silence in a voice interface feels like failure. An immediate acknowledgment ("Checking the torque spec…"), streaming synthesis (speech service TTS returns audio chunks as they are generated in streaming mode) and de-duplicating repeated requests fix the perceived latency and the duplicate work.

- **A:** A continuous tone is irritating in a noisy workplace and says nothing about what is happening.
- **B:** Offline synthesis increases time to first audio, making the silence longer.
- **D:** Training users to tolerate silence does not fix the interaction; people will still repeat themselves.

### Q45
- domain: D10
- subtopic: D10.10
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A content-moderation team batches agent proposals into a daily "approve all" list of about 300 items: routine spam removals mixed with account suspensions and appeals decisions. Reviewers approve the list in under a minute, and several wrongful suspensions were approved. Which redesign BEST keeps batching's efficiency without losing oversight?

A. Split the daily list into ten smaller lists of 30 items, so reviewers see fewer items at a time and read each list more carefully
B. Remove batching and require reviewers to approve all 300 proposals individually, one at a time, every single day
C. Add a mandatory scroll-to-bottom requirement before the "approve all" button becomes active on the daily list
D. Batch only similar low-risk items (spam removals) with outliers flagged; send suspensions and appeals to individual review

#### Explanation
Batching works when items are similar and low-risk, so a reviewer can approve the group while spotting outliers. Mixing high-impact decisions into a bulk list hides them, so they need individual review.

- **A:** Smaller lists still mix high-impact items with routine ones and still invite bulk approval.
- **B:** Individual approval of everything brings back the fatigue that batching was meant to reduce.
- **C:** Scrolling can be done without reading; it adds friction, not attention.

### Q46
- domain: D10
- subtopic: D10.10
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A marketing agent proposes increases to ad budgets. Every weekday a manager approves nearly identical requests such as "raise campaign X by 5%," and response times have stretched to hours, causing missed opportunities. What is the BEST way to reduce approvals while keeping control?

A. Let the agent approve its own requests once it has made more than 50 approved requests in a row, since it has shown a good track record
B. Grant a standing approval: a policy with explicit limits (per-campaign percentage, daily total, expiry) under which the agent acts, with anything outside escalated
C. Move approvals to a mobile app with push notifications so the manager can approve each request faster, wherever they are
D. Have the agent submit one weekly request that covers all expected budget increases for the coming week in advance

#### Explanation
Repetitive, bounded decisions are good candidates for delegated (standing) approval: a human approves the policy once, with explicit limits and an expiry, and the agent acts within it while logging each action. Anything outside the limits still goes to a person.

- **A:** Self-approval based on past streaks removes human authority without any defined limits.
- **C:** Faster approval of each request keeps the fatigue and only moves it to a phone.
- **D:** Approving a week of changes upfront is a guess about the future and cannot react to what actually happens.

### Q47
- domain: D10
- subtopic: D10.10
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A procurement agent needs human approval for purchase orders above $10,000; smaller orders run automatically. Audit finds that for one supplier the agent issued fourteen $9,800 orders in one day to complete a large requirement, avoiding approval entirely. What is the BEST control change?

A. Apply the threshold to cumulative exposure per supplier and requirement over a time window, not only per order
B. Lower the per-order threshold to $5,000, so that more of the agent's orders need a manager's approval before they are placed
C. Instruct the agent in its system prompt never to split an order into several orders with the intention of avoiding approval
D. Require a monthly review of all orders just under $10,000, and discipline the team if splitting keeps happening

#### Explanation
Per-action thresholds can be bypassed by splitting (sometimes by an optimizing agent without intent). Risk tiers should also be evaluated on aggregate exposure within a window, so related small actions that add up to a large commitment trigger approval.

- **B:** A lower per-order threshold increases approval volume and can still be avoided by smaller splits.
- **C:** A prompt instruction is not an enforceable control, and the agent may still split orders for other reasons.
- **D:** Monthly review detects the problem long after the money is committed.

### Q48
- domain: D10
- subtopic: D10.11
- objective: 10.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C, E

A lending company uses an agent to prepare credit-limit changes, which human underwriters approve, edit or reject. A regulator asks the company to show that human oversight was effective, not only that approvals occurred. The current log contains only approved changes. Which THREE additions BEST support this? (Choose three.)

A. Record rejections, edits and timeouts as well as approvals, each with a reason code, so the log shows where humans changed the outcome
B. Store the model's hidden reasoning tokens for each proposal, so the regulator can inspect how the agent reached its suggestions
C. Record the information that was displayed to the underwriter at decision time (evidence, agent recommendation, risk flags) with each decision
D. Store underwriters' names as free-text fields typed into the approval form, so each record is readable without joins to other systems
E. Record the time each underwriter spent on the decision and whether they opened the supporting evidence, and link the record to the run's trace ID

#### Explanation
Proving effective oversight requires evidence that humans exercised judgment: the full range of decisions (including rejections and edits with reasons), what they were shown when deciding, and signs of real engagement (time spent, evidence opened), linked to the run that produced the proposal.

- **B:** Model internals describe the agent, not whether the human oversight was meaningful.
- **D:** Free-text names are not authenticated identities and can be mistyped or spoofed; identities should come from the authenticated session.

### Q49
- domain: D10
- subtopic: D10.11
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A European HR platform keeps a tamper-evident, append-only audit log of human approvals of agent-proposed employment actions. A former employee requests erasure of their personal data under GDPR. Legal says the approval records must still prove who approved what and when, but personal data about the employee must not remain readable where erasure applies. Which design BEST reconciles these needs?

A. Delete the affected entries from the append-only log and recompute the hash chain from that point so integrity checks pass again
B. Refuse the erasure request, because audit logs are always exempt from data-protection rights once they have been written
C. Store the subject as a pseudonymous ID in the log, keep personal data in a separate store encrypted with a per-subject key, and destroy that key on erasure
D. Export the log to paper records and delete the digital copy, since paper archives are not affected by the erasure request

#### Explanation
Separating identity from the tamper-evident record keeps the log's integrity: entries reference a pseudonymous subject ID, and the personal details live in a separate encrypted store. Destroying the per-subject key (crypto-shredding) makes those details unreadable, while the approval record still proves who approved which action and when. Legal still decides which retention exceptions apply.

- **A:** Rewriting the hash chain defeats tamper evidence, which is the point of the log.
- **B:** Exemptions depend on legal grounds and are not automatic for every audit log.
- **D:** Changing the medium does not remove the obligation, and it breaks the audit system.

### Q50
- domain: D10
- subtopic: D10.12
- objective: 10.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

An accounts-receivable agent reconciles invoices in batches. Because of a tool rate limit, it processes at most 50 invoices per run. When given 120 invoices, it reconciles 50 and replies "Reconciliation complete." The finance team closed the month on this basis and missed 70 invoices. What is the BEST fix?

A. Raise the tool rate limit so that the agent can process any number of invoices in a single run, which removes the partial-completion case entirely
B. Add a footer to every reply noting that the agent may not always process every invoice in a batch, so users should check totals
C. Have the agent refuse any batch over 50 invoices and ask the user to split the batch into smaller batches before trying again
D. State the per-run limit up front, and report partial results: counts done and remaining, the reason, and how the rest will be handled

#### Explanation
Users need to know the agent's limits before they rely on it, and an accurate account of what was actually done. Stating the limit up front and reporting "50 of 120 reconciled; 70 remaining because of a rate limit; next run scheduled" prevents a false belief of completeness.

- **A:** Raising the limit removes this case, but other limits and partial failures will still occur; the agent still needs honest completion reporting.
- **B:** A generic footer does not tell the user that this particular batch is incomplete.
- **C:** Refusing is safer than a false "complete", but it pushes work onto the user when the agent could process the batch in parts and report accurately.

