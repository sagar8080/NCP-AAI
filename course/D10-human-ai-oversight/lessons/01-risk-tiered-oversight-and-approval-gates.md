---
id: D10-L01
title: "Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails"
subtopics: [D10.1, D10.2, D10.10, D10.11]
minutes: 40
---
# Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails

> After this lesson you will be able to decide which agent actions need a human *before* they run, which need a human watching, and which need no one. You will also be able to implement the approval as a durable interrupt with an audit trail that holds up in review.

## Scope and prerequisites

**Prerequisites:** Durable interrupts, side effects and action authorization. Preparatory readings: [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](../../D01-agent-architecture/lessons/05-graph-orchestration-and-durable-agents.md); [D02-L03 · Resilient Tool Execution and Loop Guards](../../D02-agent-development/lessons/03-resilient-execution-and-loop-guards.md).

**Official study-guide objective references:** 1.1, 9.1, 10.1, 10.4. **Local course tags:** D10.1, D10.2, D10.10, D10.11. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Three oversight postures (D10.2)
2. Classify actions by reversibility × impact (D10.2, D10.10)
3. The approval gate as a durable interrupt (D10.1)
4. Approval fatigue (D10.10)
5. Audit trail for human decisions (D10.11)

## Problem and design context

An agent that only answers questions can embarrass you. An agent that calls tools can **move money, delete data, e-mail customers and change infrastructure**. Most real incidents with production agents are not model failures in the abstract. They are cases where a model's plausible-but-wrong decision reached an irreversible side effect with no checkpoint in between.

Adding "human approval" is the obvious fix, and it goes wrong in two ways:

1. **Implementation.** A naive approval blocks a request thread while it waits. That breaks as soon as the approver takes an hour, the pod is rescheduled, or you scale to zero. Approvals need **interrupt → persist → resume**, the same durable-execution pattern as D1.8/D1.12.
2. **Design.** If every action needs approval, reviewers are soon approving in under two seconds. That is **approval fatigue**, and it gives you the *appearance* of oversight with none of its value. Oversight must be **tiered by risk**, so human attention goes where it changes outcomes.

The exam tests both. The typical scenario gives you a constraint (irreversibility, long approval latency, stateless pods, an auditor's question), and the correct answer is the one that respects it.

## Three oversight postures (D10.2)

| Posture | What the human does | The agent… | Typical fit |
|---|---|---|---|
| **Human-in-the-loop (HITL)** | Approves, edits or rejects *each* action before it executes | Pauses and waits | Irreversible or high-impact actions: payments, deletions, external communications on behalf of the company, clinical or legal decisions |
| **Human-on-the-loop (HOTL)** | Monitors a live stream or dashboard, can intervene or stop, audits after the fact | Proceeds without waiting | Reversible, moderate-impact, high-volume actions where waiting would destroy the value (rescheduling, ticket triage, draft generation) |
| **Human-out-of-the-loop** | Sets policy and reviews aggregate metrics and samples | Fully autonomous within guardrails | Low-impact, easily reversible, well-evaluated actions (read-only lookups, internal notes, formatting) |

These postures are properties of an **action class**, not of the whole agent. The same agent can auto-execute a lookup, act under monitoring when it reschedules, and stop for approval before it refunds. An exam answer that picks *one* posture for a whole mixed-risk agent is usually wrong.

## Classify actions by reversibility × impact (D10.2, D10.10)

Two questions decide the tier. **Can it be undone?** A reversible action has a compensating action (restore the old address, delete the note). An irreversible one does not (money sent, e-mail delivered, data purged, a message to a regulator). **How bad is a wrong execution?** That depends on money, safety, legal exposure, reach (one record vs. all records) and visibility to customers.

```text
                     impact →   LOW                 MEDIUM                 HIGH
 reversible     │  AUTO (out-of-loop,      BATCH / on-the-loop      INTERRUPT
                │   log + sample audit)    (grouped approval or     (per-item approval)
                │                           monitored auto-run)
 irreversible   │  BATCH (grouped         INTERRUPT                 INTERRUPT (+ two-person
                │   approval)             (per-item approval)        rule, cooling-off)
 unknown tool / unclassified ───────────────────────────────────────► INTERRUPT (fail closed)
```

Three refinements matter in practice:

* **Argument-dependent escalation.** The tier depends on the *call*, not just the tool. `issue_refund(amount=20)` and `issue_refund(amount=20000)` are different risks. Use a predicate on the arguments (amount thresholds, number of recipients, production vs. staging, count of affected rows).
* **Fail closed.** A tool the policy does not know, or one that a model hallucinated (D2.11), gets the *strictest* tier. Never let "unclassified" default to auto.
* **The model does not choose the tier.** Policy code does, outside the LLM. A prompt instruction such as "ask before refunding over $200" is advice to the model. The gate is enforcement.

## The approval gate as a durable interrupt (D10.1)

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent (graph)
    participant C as Checkpointer (Postgres)
    participant Q as Approval queue / UI
    participant H as Approver
    U->>A: "Refund order A-17 in full"
    A->>A: plan → tool call issue_refund(480)
    A->>A: policy: irreversible + >$200 → INTERRUPT
    A->>C: save state (thread_id, pending payload, payload hash)
    A->>Q: approval request (payload, context, hash)
    A-->>U: A supervisor must approve, you will be notified
    Note over A: process can exit / be rescheduled
    H->>Q: edit amount → 200, approve
    Q->>A: resume(thread_id, decision)
    A->>C: load state
    A->>A: verify hash, execute edited call, record result
    A->>C: save state
    A-->>U: "Refund of $200 issued"
```

Properties of a correct gate:

1. **The pause is data, not a blocked thread.** The run's state is written to a durable store under a `thread_id`, and compute is released. Resume can happen in any process, hours later.
2. **Decisions are richer than yes/no.** At minimum there is approve, **edit** (change the arguments, such as a smaller refund or a corrected recipient) and reject with a reason. The reason is fed back to the agent so it can re-plan. LangChain's HITL middleware also offers "respond", which returns the human's message as the tool result.
3. **Resume must not replay side effects.** The actions executed before the interrupt must not run again. In LangGraph the node that called `interrupt()` **re-executes from its beginning** on resume, so any side effect placed before the `interrupt()` call runs twice unless it is idempotent.
4. **The approver sees what will execute.** The approval request carries the exact payload, and execution checks that the payload is still that one (see audit trail below).
5. **Timeouts fail closed.** An approval that expires becomes a rejection plus a notification. It never becomes an auto-approve.

## Approval fatigue (D10.10)

Signs of approval fatigue: median review time of a few seconds, approval rates near 100%, reviewers approving in bursts, and approved errors found in QA. Fixes, in order of leverage:

* **Tier the actions.** Remove low-risk reversible actions from the queue entirely. Log them and audit a sample.
* **Batch medium-risk items.** Group them into one decision with a readable diff ("12 address changes, 3 flagged"), and allow item-level exceptions.
* **Make high-risk reviews meaningful.** Show the evidence, a diff against the current state and the agent's rationale, and highlight what is unusual. Consider two-person approval for the top tier.
* **Measure the reviewers,** not only the agent. Use decision latency, approval rate and disagreement with blind re-review (D10.5).

Adding friction everywhere (forced timers, double confirmations on routine items) reduces throughput without restoring attention. The exam treats it as a distractor.

## Audit trail for human decisions (D10.11)

An audit trail must answer *who* decided *what*, *when*, *on which exact payload*, with *what information in front of them*, and what actually executed. Minimum fields per event:

```json
{"seq": 14, "ts": "2026-09-25T10:04:11Z", "thread_id": "case-42", "action_id": "c5",
 "event": "edited", "actor": "lee.supervisor", "tool": "issue_refund",
 "args_hash": "6ec61e…", "detail": {"edited_args_hash": "91ab0c…", "reason": "policy cap"},
 "prev_hash": "c0ffee…", "hash": "5e1f…"}
```

* **Named actor.** A person or `policy:auto`, never "system" or anonymous. Accountability is the point (EU AI Act Art. 14 requires effective human oversight of high-risk systems, and you must be able to show it happened).
* **Payload binding.** Store a hash of the payload the approver was shown, and have the **executor verify that hash** before running. That proves the agent, or anyone else, did not change the order after approval. A transcript containing "yes" does not prove this.
* **Tamper evidence.** Use append-only storage (WORM bucket, ledger table), and chain each entry to the hash of the previous one so that edits and deletions are detectable.
* **Both sides of the decision.** Record the automatic approvals made by policy as well as the human ones, the policy version that tiered the action, and rejections with their reasons (rejections are training and eval data, see Lesson 2).
* **Link to traces.** The audit event and the OpenTelemetry trace (D8.1) share IDs, so an investigator can move from "who approved" to "what the agent saw and did".

## Implementation walkthrough

### LangGraph: `interrupt()` + checkpointer + `Command(resume=…)`

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.postgres import PostgresSaver   # durable; InMemorySaver only for tests

class S(TypedDict):
    order_id: str
    amount: float
    result: str

def refund_node(state: S):
    # Everything above interrupt() re-runs on resume -> keep it side-effect free.
    payload = {"tool": "issue_refund", "order_id": state["order_id"], "amount": state["amount"]}
    decision = interrupt({"question": "Approve refund?", "payload": payload})   # JSON-serializable
    if decision["type"] == "reject":
        return {"result": f"rejected: {decision.get('reason', '')}"}
    amount = decision.get("amount", state["amount"])          # 'edit' may change args
    return {"result": issue_refund(state["order_id"], amount, idempotency_key=f"{state['order_id']}:{amount}")}

builder = StateGraph(S)
builder.add_node("refund", refund_node)
builder.add_edge(START, "refund"); builder.add_edge("refund", END)

with PostgresSaver.from_conn_string(DB_URI) as saver:
    saver.setup()                                # create checkpoint tables (first run)
    graph = builder.compile(checkpointer=saver)
    cfg = {"configurable": {"thread_id": "case-42"}}
    out = graph.invoke({"order_id": "A-17", "amount": 480.0, "result": ""}, cfg)
    print(out["__interrupt__"])                  # the payload to show the approver
    # ... hours later, in another process, after the approver acts:
    graph.invoke(Command(resume={"type": "edit", "amount": 200.0}), cfg)
```

Rules from the LangGraph docs that the exam likes: `interrupt()` needs a **checkpointer** and a **`thread_id`**. Resume is `Command(resume=value)`, and `value` becomes the return value of `interrupt()`. Do **not** wrap `interrupt()` in a bare `try/except`, because it works by raising. Multiple interrupts in one node are matched **by order**, so keep their order deterministic. Static `interrupt_before=[...]`/`interrupt_after=[...]` at compile time exist mainly for debugging. For approvals, dynamic `interrupt()` inside the node or tool is the recommended pattern. At the agent level, LangChain's `HumanInTheLoopMiddleware(interrupt_on={"execute_sql": {"allowed_decisions": ["approve", "reject"]}, ...})` wraps this for tool calls, with the decision types approve/edit/reject/respond.

### A tiering policy in plain code

The core of Lab 1 is small, and it deliberately lives outside the prompt:

```python
def classify(action, specs) -> Tier:
    spec = specs.get(action.tool)
    if spec is None:
        return Tier.INTERRUPT                                  # fail closed
    impact = Impact.HIGH if spec.escalate_if and spec.escalate_if(action.args) else spec.impact
    if impact is Impact.HIGH:
        return Tier.INTERRUPT
    if not spec.reversible:
        return Tier.INTERRUPT if impact is Impact.MEDIUM else Tier.BATCH
    return Tier.BATCH if impact is Impact.MEDIUM else Tier.AUTO
```

## NVIDIA implementation

* **NeMo Agent Toolkit interactive workflows.** A function pauses the workflow and asks the user for input through the `UserInteractionManager`: `Context.get().user_interaction_manager.prompt_user_input(prompt)`. The prompt models live in `nat.data_models.interactive`. They include `HumanPromptText`, `HumanPromptBinary` (exactly two options), `HumanPromptRadio`, `HumanPromptCheckbox`, `HumanPromptDropdown` and `HumanPromptNotification`, and a prompt can carry a `timeout` (seconds) and an `error` message shown when it expires. The docs state that `nat serve` supports all of these models, while `nat run` supports only `HumanPromptText`. In the UI, WebSocket mode must be enabled.
* **Reference examples** in the toolkit repo, under `examples/HITL/`. In `simple_calculator_hitl`, a `retry_react_agent` asks the human for permission to raise the iteration limit when the ReAct agent runs out of steps, which is a budget-guard approval (D2.10). In `por_to_jiratickets`, a `hitl_approval_tool` asks "yes/no" before Jira tickets are created, with `timeout=60` and the error "Approval window has expired."
* **HTTP interactive execution.** Without WebSockets, the FastAPI front end can return `202 Accepted` with an execution ID. The status becomes `interaction_required`, and the client posts the answer to `/executions/{execution_id}/interactions/{interaction_id}/response`. Polling and SSE streaming modes are both documented.
* **Durability caveat.** As documented, the toolkit's prompt is an in-flight pause of a running execution with an optional timeout. It is not described as a checkpoint that survives a process restart. For approvals that can take hours across pod restarts, persist the pending action yourself (as in Lab 1), or orchestrate that part with a checkpointed LangGraph graph. The toolkit wraps LangGraph agents, so the two can be combined (D2.7).
* **NeMo Guardrails** execution rails check the inputs and outputs of actions and tools (D9.1). They *filter* automatically. The approval gate *routes to a human*. Most production agents need both, one layered on the other.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Per-action HITL interrupt | Irreversible or high-impact action, and a wrong execution is expensive or unsafe | High-volume routine actions, where it produces rubber-stamping | Human latency (minutes to hours) per action, plus durable state |
| Batched approval | Many medium-risk or irreversible-but-low-impact items with a similar shape | Items that need individual evidence review | One human decision per batch, plus a delay until the batch closes |
| Human-on-the-loop (auto + monitor + stop) | Reversible, time-sensitive actions with a working undo | No undo exists, or nobody actually watches the dashboard | No added latency, but it needs monitoring staff and a kill switch |
| Out-of-the-loop + sampled audit | Low impact, reversible, well evaluated | Regulated decisions about people (credit, hiring, clinical) | Minimal, plus periodic audit effort |
| Blocking synchronous wait | Sub-minute confirmations in the same session ("Send this e-mail? Yes/No") | Approver is a different person, or approval can take longer than request timeouts | Holds a connection or thread, and state is lost on restart |
| Two-person rule | Top tier: large payments, production deletes | Anything below the top tier (it doubles fatigue) | 2× reviewer time |

## Exam distinctions

* **"Add a second LLM to approve."** An LLM reviewer is a useful *filter*, but it is not human oversight. If the requirement says a human (or a named role) must approve, a model cannot satisfy it.
* **"Poll a table while the request thread waits."** This fails with stateless or rescheduled pods and long approvals. The fix is interrupt, persist, and resume by `thread_id`.
* **"Execute now, review later" for irreversible actions.** Post-hoc review suits only reversible actions (on-the-loop). You cannot un-send a wire.
* **Approving everything as the "safest" choice.** It produces approval fatigue and approved errors on the rare high-impact items. Tiering is the safer design.
* **A transcript "yes" as the audit trail.** Without payload binding (a hash that the executor verifies) you cannot prove that what ran is what was approved.
* **Treating static `interrupt_before` as the approval mechanism.** It pauses *before a node* for debugging. Approvals of specific tool calls with editable payloads use dynamic `interrupt()` and `Command(resume=…)`.
* **Forgetting that the node re-runs on resume.** Side effects before `interrupt()` execute twice. Make them idempotent or move them after the interrupt.
* **`InMemorySaver` in production.** It works in demos, and every pending approval is lost on restart.

## Technical self-assessment

1. A DevOps agent can restart pods (reversible, low impact), scale deployments (reversible, medium) and delete namespaces (irreversible, high). Operators currently approve everything, with a median review of 3 s. Propose the oversight design.
   <details><summary>Answer</summary>Restarts: out-of-the-loop, logged and sample-audited. Scaling: on-the-loop (auto-execute with monitoring, a stop control and automatic rollback), or batched approval if policy requires one. Namespace deletes: a per-item interrupt that shows a diff of what will be deleted, possibly with a two-person rule, and an expiry that fails closed. Track reviewer latency to confirm that attention returned to the high tier.</details>
2. Your LangGraph approval node sends a Slack notification and then calls `interrupt()`. Approvers report receiving two notifications per approval. Why, and what is the fix?
   <details><summary>Answer</summary>On resume the node re-executes from its beginning, so the notification before `interrupt()` is sent again. Send it in a separate upstream node (which completes and is checkpointed), make it idempotent (dedupe on a key), or move it after the interrupt if it belongs there.</details>
3. An auditor asks you to prove that each executed purchase order is exactly the one the approver saw. What must you store and check?
   <details><summary>Answer</summary>At request time, an append-only, tamper-evident log entry with the approver identity, a timestamp and a hash of the exact payload shown. At execution time, the executor recomputes the payload hash and refuses to run on a mismatch. Edits are logged as a new hash approved by the same person.</details>

## Applied exam analysis

**Existing course bank Q21 · D10.1.** A Toolkit interactive workflow requests a radio-choice approval. It works through the served UI but not with nat run’s text interaction. Which integration assumption is wrong?

- **A.** Radio choices require a larger NIM GPU profile
- **B.** Use a client supporting the requested interactive prompt type
- **C.** The model must be fine-tuned to enable CLI widgets
- **D.** A reranker must order the radio options

**Answer: B.** Toolkit interactive prompt types require a compatible client. Preserve the approval semantics and use an interface that can collect the required response.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/interactive-workflows.html).

- **A:** UI prompt support is unrelated to inference capacity.
- **C:** Frontend rendering is not learned model behavior.
- **D:** Ranking is unrelated to the unsupported interface type.

## References

* LangGraph: Interrupts (`interrupt`, `Command(resume=…)`, re-execution rules): https://docs.langchain.com/oss/python/langgraph/interrupts
* LangGraph: Persistence and checkpointers: https://docs.langchain.com/oss/python/langgraph/persistence
* LangChain: Human-in-the-loop middleware (approve/edit/reject/respond): https://docs.langchain.com/oss/python/langchain/human-in-the-loop
* NeMo Agent Toolkit: Interactive Workflows Guide: https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/interactive-workflows.html
* NeMo Agent Toolkit: HTTP Interactive Execution: https://docs.nvidia.com/nemo/agent-toolkit/latest/reference/rest-api/http-interactive-execution.html
* NeMo Agent Toolkit HITL examples: https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/examples/HITL
* EU AI Act, Article 14 (Human oversight): https://artificialintelligenceact.eu/article/14/
* Parasuraman & Riley (1997), "Humans and Automation: Use, Misuse, Disuse, Abuse": https://doi.org/10.1518/001872097778543886
* NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
