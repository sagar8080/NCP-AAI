---
id: D01-L05
title: "Graph Orchestration, Checkpoints and Long-Running Agents"
subtopics: [D1.8, D1.12]
minutes: 40
---
# Graph Orchestration, Checkpoints and Long-Running Agents

> After this lesson you can model an agent as an explicit state machine or graph (nodes, edges, cycles, checkpoints), and design agents that survive crashes, wait hours for humans or jobs, and resume without repeating side effects.

## Scope and prerequisites

**Prerequisites:** Agent state and coordination; idempotency. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](01-react-loop-and-tool-design.md); [D01-L04 · Multi-Agent Topologies, MCP and A2A](04-multi-agent-topologies-and-protocols.md).

**Official study-guide objective references:** 1.6, 1.8, 5.4. **Local course tags:** D1.8, D1.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Agents as state machines / graphs (D1.8)
2. Checkpoints, threads and interrupts
3. Long-running, async and event-driven agents (D1.12)

## Problem and design context

A ReAct loop in a `while True:` works in a notebook. In production, agents have to:

- **pause for approval** and resume the next day;
- **survive a pod restart** halfway through a 40-minute task;
- run **asynchronously**, where the HTTP request returns immediately and the work continues in the background;
- **react to events** (a webhook, a queue message, a scheduled trigger) instead of a chat message.

These requirements push the architecture toward **explicit state machines with persisted state**. The exam checks that you know the vocabulary: graph nodes, edges, conditional edges, cycles, checkpoints, threads, interrupts, durable execution, async jobs. It also checks the classic pitfall, **side effects re-executing on resume**.

## Agents as state machines / graphs (D1.8)

Represent the agent as a **graph**:

- **State**: a typed object (messages, plan, intermediate results, counters) passed between nodes. Each field can have a **reducer** that defines how updates merge, e.g. append to a message list rather than overwrite it.
- **Nodes**: functions that read the state and return an update: an LLM call, a tool executor, a validator, a human-approval step.
- **Edges**: fixed transitions (A → B).
- **Conditional edges**: a routing function picks the next node from the state, e.g. "the last message has tool calls → `tools`, otherwise → END".
- **Cycles**: edges back to earlier nodes. This is what makes it an *agent* rather than a DAG workflow. `agent ⇄ tools` is ReAct expressed as a graph.
- **Entry / exit**: special START and END nodes.

```mermaid
stateDiagram-v2
    [*] --> agent
    agent --> tools: has tool_calls
    agent --> review: wants to send email
    agent --> [*]: final answer
    tools --> agent
    review --> send_email: approved (resume)
    review --> agent: rejected + feedback
    send_email --> agent
```

What the explicit graph buys you over a hand-rolled loop:

| Concern | Implicit loop | Explicit graph |
|---|---|---|
| Control flow | Hidden in code branches | Declared, visualisable, testable per edge |
| Termination | You remember to add guards | Recursion or step limit enforced by the runtime; END states |
| Human-in-the-loop | Ad hoc | Interrupt before or inside a node; resume with input |
| Crash recovery | Start over | Resume from the last checkpoint |
| Parallel branches | Manual threads | Fan-out nodes run in the same step; reducers merge the results |
| Debugging | Logs | Inspect and replay state at any checkpoint ("time travel") |

**LangGraph** is the most common framework for this model, and its terms appear in exam questions:
- `StateGraph(State)`, `add_node`, `add_edge`, `add_conditional_edges`, `START`/`END`, then `compile(checkpointer=...)`.
- Execution proceeds in **super-steps**. Nodes that run in parallel belong to the same super-step.
- `Send` does map-reduce fan-out. A node can return `Command` to update state and choose the next node in one step.
- A **recursion limit** bounds the number of super-steps and raises `GraphRecursionError` when exceeded. The default has changed between releases (it was 25 for a long time, and current docs state 1000 from version 1.0.6), so set it explicitly for your agent.

## Checkpoints, threads and interrupts

A **checkpointer** saves a snapshot of the graph state at each step, keyed by a **thread** (`thread_id`). This one mechanism provides:
- **Conversation memory within a thread**: short-term, thread-scoped memory. Cross-thread long-term memory lives in a separate **store** (D5.5).
- **Human-in-the-loop.** A node calls `interrupt(payload)`. The runtime saves the state and returns to the caller. Later, you invoke the graph again with the same `thread_id` and `Command(resume=value)`, and `interrupt()` returns `value` inside the node.
- **Fault tolerance.** After a crash, re-invoke with the same thread and execution continues from the last saved checkpoint.
- **Time travel.** Inspect or fork from an earlier checkpoint.

Production checkpointers must be **durable and shared** (e.g. PostgreSQL), not in-memory. That lets any replica resume any thread, which is how agent services stay stateless (D4.7).

**The re-execution pitfall.** When resuming from an interrupt, LangGraph re-runs the **interrupted node from its beginning**. It does not resume from the exact line. Any side effect *before* `interrupt()` in that node runs again. The fixes:
- put side effects **after** the interrupt, or in a separate downstream node;
- make them **idempotent** (upserts, idempotency keys; Lesson 1).

## Long-running, async and event-driven agents (D1.12)

**Async jobs.** Don't hold an HTTP connection open for a 20-minute agent run. Instead:
1. `POST` the task and immediately get a `job_id` back (status `submitted`).
2. Workers run it in the background, recording status and results in a job store.
3. The client polls a status endpoint or receives a callback, webhook or push notification.
4. The job has an **expiry and retention policy**, and cancellation is supported.

A2A builds this into the protocol, with task states (`working`, `input-required`, `completed` …), streaming and push-notification configuration (Lesson 4).

**Event-driven agents.** The trigger is an event rather than a user turn, for example "new ticket created", "CI failed", a nightly schedule or a Kafka message. Design considerations:
- **At-least-once delivery.** Queues redeliver, so handlers must be **idempotent**: dedupe on the event id.
- **Backpressure.** Bursts of events have to be queued and rate-limited (D4.9).
- **Correlation.** Map each event to the right thread or state (for example `thread_id = ticket_id`).
- **Timeouts and dead-letter queues** for runs that never finish.

**Durable execution** means the system remembers progress *outside the process*, so a run can resume after crashes, deploys and long waits, and completed steps are not redone. Common implementations:
- **Checkpoint-based.** Save the state after each step and resume from the last checkpoint. This is LangGraph's approach. Its durability modes (`exit`, `async`, `sync`) trade how often and how synchronously checkpoints are written against overhead.
- **Workflow engines.** Temporal-style engines record an event history and *replay* deterministic workflow code; non-deterministic work (LLM calls, API calls) goes into *activities* whose results are recorded, so replay does not call them again. The same principle applies everywhere: **wrap non-deterministic and side-effecting operations so their results are recorded and not re-executed on recovery.**

```text
Durable agent run (checkpoint after every node)

t0  plan        ✔ checkpoint#1
t1  search      ✔ checkpoint#2
t2  draft       ✔ checkpoint#3
t3  approval    ⏸ interrupt → state saved, worker freed (hours pass)
t4  ── pod restarted ──
t5  resume(thread_id, Command(resume="approved")) → loads checkpoint#3 → approval node re-runs
t6  send_email  ✔ (idempotency key = thread_id + step) checkpoint#5
```

## Implementation walkthrough

A LangGraph agent with a tool loop, an approval interrupt, and a durable checkpointer (illustrative; needs `langgraph` and a Postgres checkpointer package):

```python
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.types import interrupt, Command

class State(TypedDict):
    messages: Annotated[list, add_messages]   # reducer: append, don't overwrite

def agent(state):          ...               # LLM call with tools bound
def tools(state):          ...               # executes tool_calls, returns tool messages
def approve(state):
    decision = interrupt({"action": "send_email", "draft": state["messages"][-1].content})
    return {"messages": [("user", f"approval: {decision}")]}   # side effects NOT here
def send_email(state):     ...               # idempotent: key = thread_id + message id

def next_step(state):
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "approve" if last.tool_calls[0]["name"] == "send_email" else "tools"
    return END

g = StateGraph(State)
g.add_node("agent", agent); g.add_node("tools", tools)
g.add_node("approve", approve); g.add_node("send_email", send_email)
g.add_edge(START, "agent")
g.add_conditional_edges("agent", next_step, ["tools", "approve", END])
g.add_edge("tools", "agent"); g.add_edge("approve", "send_email"); g.add_edge("send_email", "agent")
app = g.compile(checkpointer=postgres_checkpointer)

cfg = {"configurable": {"thread_id": "ticket-4812"}, "recursion_limit": 40}
app.invoke({"messages": [("user", "Reply to the customer")]}, cfg)   # stops at interrupt
# ... hours later, any replica:
app.invoke(Command(resume="approved"), cfg)
```

An event handler that is safe under redelivery:

```python
def on_event(evt):
    if job_store.exists(evt["id"]):                 # at-least-once delivery → dedupe
        return
    job_store.create(evt["id"], status="submitted")
    run_agent_async(thread_id=evt["ticket_id"], payload=evt, job_id=evt["id"])
```

## NVIDIA implementation

**Async jobs in NeMo Agent Toolkit.** `nat serve` exposes a workflow over HTTP. With the `async_endpoints` extra installed (`nvidia-nat[async_endpoints]`), it adds an asynchronous generate route:
- `POST /v1/workflow/async` (legacy `/generate/async`) returns a `job_id` and `status` immediately.
- Optional fields: a caller-supplied `job_id` (re-submitting an existing id returns that job's latest status); `sync_timeout` (wait up to that many seconds for a quick result; default 0, maximum 300); and `expiry_seconds` for output retention.
- Status is fetched per job id (in the current source, `…/async/job/{job_id}`).
- Jobs run on **Dask**: a local cluster by default, or an existing scheduler via `scheduler_address`. Job history and metadata go to a SQL database through SQLAlchemy: temporary SQLite by default, or a persistent database via `db_url`.

That is the async-job pattern from this lesson, packaged.

**Human-in-the-loop in NAT.** Interactive workflows get a `user_interaction_manager` from the runtime `Context` and call `prompt_user_input(...)` with prompt models such as `HumanPromptText` or binary/radio/checkbox prompts. The workflow pauses until the user responds. `nat serve` supports all interaction models (the UI uses WebSocket mode for this). `nat run` supports only text prompts. The public plugin API also exposes HITL middleware for gating function invocations.

**Graph frameworks.** NAT's `react_agent`, `tool_calling_agent`, `rewoo_agent` and `router_agent` are implemented as graphs on LangGraph (hence the `nvidia-nat[langchain]` requirement). The docs describe the ReAct and tool-calling agents as a dual-node agent ⇄ tool graph with a conditional edge. An existing LangGraph application can be brought into NAT unchanged with `_type: langgraph_wrapper` (`graph: path/to/agent.py:agent`), which adds NAT configuration, observability and evaluation around it. Checkpointing and interrupts then come from LangGraph itself.

**A2A for long-running delegation.** Exposing a NAT workflow with `nat a2a serve` gives other agents the A2A task lifecycle (status, streaming) for work that outlives a single request.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| In-process loop, no persistence | Short, interactive, cheap-to-redo tasks | Any approval wait, long run, or costly side effects | Lowest overhead; lost on crash |
| Graph + in-memory checkpointer | Development, tests, single-process demos | Multi-replica production, restarts | Low; no durability |
| Graph + durable checkpointer (DB) | HITL pauses, resumable runs, stateless replicas | Ultra-low-latency paths where per-step writes hurt | A write per step (tunable durability mode) |
| Async job API (submit → poll/callback) | Runs longer than client/gateway timeouts | Sub-second interactive chat | Adds a job store and workers; frees connections |
| Event-driven triggers | Work starts from system events/schedules | The user needs a synchronous answer | Needs idempotent handlers, DLQ, backpressure |
| Workflow engine (replay-based durable execution) | Long, multi-day, business-critical processes with strict exactly-once side effects | Simple agents; teams without determinism discipline | Engine ops and learning curve |

## Exam distinctions

- **"Resuming after an interrupt continues from the same line."** In LangGraph the interrupted node restarts from its beginning. Side effects before `interrupt()` run twice unless they are idempotent or moved after it.
- **"InMemorySaver is fine for production HITL."** Paused threads vanish on restart and cannot be resumed on another replica. Use a durable, shared checkpointer.
- **"Checkpoints make tool calls exactly-once."** They record graph state, not the external world. If a crash lands between a side effect and the next checkpoint, the step re-runs. You still need idempotency keys.
- **"Long-running = keep the HTTP request open longer."** Gateways and clients time out. Use submit → `job_id` → poll or callback (NAT async endpoint, A2A tasks).
- **"A graph without cycles is an agent."** A DAG is a workflow. Cycles, with a termination guard, are what let the model loop until done.
- **"Event consumers see each event once."** Most queues are at-least-once. Dedupe on the event id.
- **Relying on a framework default recursion limit.** Defaults change between versions, so set an explicit bound tied to your cost budget.

## Technical self-assessment

1. An approval node first writes an "approval requested" row to the DB, then calls `interrupt()`. After approval, the table has two rows for the request. Why, and what are two fixes?
<details><summary>Answer</summary>On resume the whole node re-executes from the top, so the insert runs again. Fix: move the write into an earlier or separate node (or after the interrupt), or make it idempotent (an upsert keyed by thread and request id).</details>

2. Your NAT research workflow takes 12 minutes, and the API gateway times out at 60 s. What do you change?
<details><summary>Answer</summary>Serve it with `nat serve` with async endpoints enabled. Clients `POST /v1/workflow/async`, get a `job_id` immediately (optionally waiting up to `sync_timeout` for fast jobs), and poll the job status. Point `db_url` at a persistent database and `scheduler_address` at a shared Dask cluster so jobs and history survive restarts and scale out.</details>

3. What is the difference between a checkpointer's `thread_id` and a long-term memory store?
<details><summary>Answer</summary>The checkpointer persists the graph state for one thread: conversation continuity, interrupts/resume, fault tolerance and time travel within that thread. A store holds cross-thread data such as user preferences or facts learned over many conversations (long-term memory, D5.5), and is retrieved explicitly.</details>

## Applied exam analysis

**Existing course bank Q37 · D1.8.** A LangGraph contract-review graph must run a `review_clause` step on every clause of an uploaded bundle and then aggregate the findings. Bundles contain anywhere from 3 to 400 clauses, and the count is known only after a `split_clauses` node runs. Which construct BEST implements this fan-out?

- **A.** Static parallel edges from `split_clauses` to 400 pre-declared `review_clause_N` nodes, with the unused nodes left idle
- **B.** A conditional edge that returns one `Send("review_clause", ...)` per clause, with a reducer collecting results
- **C.** A loop edge from `review_clause` back to itself that pops one clause per step until the clause list is empty
- **D.** A separate `thread_id` per clause, each running a full copy of the graph, with the aggregator polling every thread

**Answer: B.** Dynamic map-reduce in LangGraph uses the `Send` API: a conditional edge emits one `Send` per item, each with its own input, the branches run in parallel, and a reducer on the results key merges them for the aggregate node.

- **A:** The number of branches must be fixed at compile time and becomes unmanageable; it does not fit a count known only at run time.
- **C:** Serialises 400 reviews and pushes the run toward the recursion limit.
- **D:** Creates 400 independent runs with no built-in join, which means custom polling and lost graph-level state.

## References

- LangGraph Graph API (StateGraph, reducers, super-steps, `Send`, `Command`, recursion limit): https://docs.langchain.com/oss/python/langgraph/graph-api
- LangGraph persistence (checkpointers, threads, stores): https://docs.langchain.com/oss/python/langgraph/persistence
- LangGraph interrupts (resume re-runs the node): https://docs.langchain.com/oss/python/langgraph/interrupts
- LangGraph `Durability` type reference: https://reference.langchain.com/python/langgraph/types/Durability
- NeMo Agent Toolkit, API server endpoints incl. asynchronous generate (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/reference/rest-api/api-server-endpoints.md
- NeMo Agent Toolkit, interactive workflows / HITL (source doc): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/build-workflows/advanced/interactive-workflows.md
- NeMo Agent Toolkit, running existing LangGraph agents (`langgraph_wrapper`): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/run-workflows/existing-agents/langgraph.md
- Temporal documentation, Workflows (deterministic replay, activities): https://docs.temporal.io/workflows
- A2A Protocol specification (task lifecycle, push notifications): https://a2a-protocol.org/latest/specification/
