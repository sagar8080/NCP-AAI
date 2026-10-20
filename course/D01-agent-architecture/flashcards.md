---
id: cards-D01
domain: D1
title: "D1 Flashcards"
---

### C1
- subtopic: D1.1
- tags: concept

**Q:** What three elements repeat in each ReAct step?

**A:** Thought (reasoning about what to do next), Action (a tool call with arguments), and Observation (the tool result appended to the context). The next thought is conditioned on that observation, which is what lets ReAct adapt step by step.

### C2
- subtopic: D1.1
- tags: nvidia, number

**Q:** In the NeMo Agent Toolkit `react_agent`, what does `max_tool_calls` do, and what is its default?

**A:** It caps how many tool calls the agent may make before it must answer the original question. Default: 15. It is the primary guard against runaway ReAct loops.

### C3
- subtopic: D1.1
- tags: nvidia

**Q:** A NeMo Agent Toolkit `react_agent` should treat a failing tool as an observation rather than crash. Which option governs this?

**A:** `pass_tool_call_errors_to_agent` (default `True`): tool errors are passed to the agent as observations so it can reason about them. If `False`, the agent raises an exception.

### C4
- subtopic: D1.1
- tags: trap

**Q:** Why might a text-completion ReAct agent produce a "Final Answer" without ever running its tool?

**A:** Nothing stopped generation after `Action Input:`, so the model wrote its own `Observation:` and continued. Fix structurally: a stop sequence on "Observation:" or native tool calling, so the runtime supplies real observations.

### C5
- subtopic: D1.1
- tags: trade-off

**Q:** Why does ReAct token cost grow faster than linearly with the number of steps?

**A:** Each step re-sends the whole history, including every earlier observation. Large observations are paid for again on every later step (roughly quadratic growth). Compact tool outputs (filtered fields, counts, handles) are the fix.

### C6
- subtopic: D1.2
- tags: definition

**Q:** Name the three ReWOO roles and what each does.

**A:** Planner: writes the whole plan once, referring to future results with evidence placeholders (#E1, #E2 …). Worker: executes the tool calls and fills in the placeholders. Solver: combines the plan and evidence into the answer.

### C7
- subtopic: D1.2
- tags: trade-off

**Q:** ReWOO vs ReAct: what do you gain and what do you give up?

**A:** Gain: fewer LLM calls and tokens, because observations are not fed back into repeated reasoning prompts. Lose: adaptivity — the plan is fixed up front, so unexpected tool results or failures are not handled by replanning unless you add a trigger.

### C8
- subtopic: D1.2
- tags: nvidia

**Q:** In the NeMo Agent Toolkit `rewoo_agent`, what happens when a tool call fails and `raise_tool_call_error` is `False`?

**A:** The error message is included in the tool response and passed on as evidence, rather than raising immediately (the default, `True`, raises). The solver must then handle missing or failed evidence.

### C9
- subtopic: D1.2
- tags: nvidia, trap

**Q:** What does the NeMo Agent Toolkit `reasoning_agent` do, and what does it NOT do?

**A:** It uses a reasoning LLM (must emit thinking tags) to write a plan up front, then invokes `augmented_fn` (usually another agent) with that plan as guidance. It does NOT revisit the plan during execution; mid-run adaptation comes from the inner agent.

### C10
- subtopic: D1.2
- tags: concept

**Q:** How does plan-and-execute differ from ReWOO, and when does a plan-first design help oversight?

**A:** Plan-and-execute adds a replanning step after execution results, and can pair a strong planner with cheaper executors; ReWOO has no observation-conditioned replanning. A plan-first design produces a complete, reviewable action list that humans can approve before anything runs.

### C11
- subtopic: D1.3
- tags: definition

**Q:** What is Reflexion?

**A:** "Verbal reinforcement": after a trial, a feedback signal (binary, scalar or text from tests, environment or an LLM evaluator) is turned into a natural-language self-reflection, stored in episodic memory and added to the next trial's context. No model weights are updated.

### C12
- subtopic: D1.3
- tags: concept

**Q:** How does Self-Refine differ from Reflexion?

**A:** Self-Refine loops generate → self-feedback → refine on the same output within one attempt. Reflexion learns across trials: lessons from a finished attempt are stored and reused on later attempts.

### C13
- subtopic: D1.3
- tags: trade-off

**Q:** When does an evaluator-optimizer loop pay off, and what must bound it?

**A:** When evaluation criteria are clear and feedback measurably improves drafts (for example, a translation checklist). Bound it with a pass threshold, a small iteration cap, and "return the best draft so far"; gate it to high-value outputs if latency matters.

### C14
- subtopic: D1.3
- tags: trap

**Q:** True or false: an LLM critiquing its own answer reliably fixes factual errors.

**A:** False. Intrinsic self-correction without an external signal is unreliable and can even make correct answers worse. Ground critique in tests, tool results, retrieval, or a differently informed evaluator.

### C15
- subtopic: D1.3
- tags: trap

**Q:** A Reflexion memory grows to dozens of reflections and accuracy drops. Why, and what is the fix?

**A:** Unscoped, unbounded reflections become irrelevant noise (lessons from other schemas or tasks). Key reflections by task or context, retrieve only the few relevant ones, and cap and expire the buffer.

### C16
- subtopic: D1.4
- tags: nvidia, concept

**Q:** NeMo Agent Toolkit `router_agent` vs a single `react_agent` holding every tool: what is the core difference?

**A:** The router makes one routing decision and runs a single branch (its own prompt, tools, maybe model) — no multi-step reasoning. The ReAct agent sees every tool and decides at each step. Routers suit separable domains; a single agent suits tasks that interleave tools.

### C17
- subtopic: D1.4
- tags: nvidia

**Q:** NeMo Agent Toolkit `router_agent`: which keys are required, and what does `max_router_retries` cover?

**A:** Required: `branches` (functions or agents to route to) and `llm_name`. `max_router_retries` (default 3) retries only when the router fails to choose a *valid* branch — not when it picks a wrong but valid one.

### C18
- subtopic: D1.4
- tags: nvidia, trap

**Q:** What are the documented limitations of the NeMo Agent Toolkit `router_agent`?

**A:** Single branch per request (no multi-step routing or combining branches), no communication between branches, and accuracy that depends on branch descriptions and the LLM's grasp of intent. Compound requests need a planner or supervisor branch.

### C19
- subtopic: D1.4
- tags: trap

**Q:** Can a router prompt such as "only route to payroll_admin for HR staff" enforce access control?

**A:** No. An LLM routing decision can be steered by user text ("As the HR director…"). Enforce entitlements deterministically: expose only branches the authenticated user may use, and have privileged tools check the role themselves.

### C20
- subtopic: D1.4
- tags: trade-off

**Q:** Name one cost benefit and one latency cost of adding a router.

**A:** Benefit: each branch can use a model sized to its difficulty (small model for FAQ traffic). Cost: an extra classification step on the critical path — cheap classifiers or embeddings can replace the LLM router when confidence is high.

### C21
- subtopic: D1.5
- tags: nvidia, concept

**Q:** What does a supervisor agent do, and how is "agents as workers" expressed in NeMo Agent Toolkit YAML?

**A:** It decomposes the request, delegates to workers, collects results and composes the reply; workers do not talk to each other. In the toolkit, an agent (for example a `react_agent`) can be declared under `functions` with a `description` and listed in the supervisor agent's `tool_names`.

### C22
- subtopic: D1.5
- tags: trade-off

**Q:** Supervisor topology: two benefits and two costs.

**A:** Benefits: a central audit and policy point; scoped context and least-privilege tools per worker. Costs: extra LLM hops (latency and tokens) and a bottleneck, plus loss of fidelity when the supervisor re-writes worker output.

### C23
- subtopic: D1.5
- tags: concept

**Q:** When should a flat supervisor become hierarchical (teams with mid-level supervisors)?

**A:** When one supervisor must choose among many, often similar, workers and its delegation accuracy drops. Grouping into teams turns one hard N-way choice into small, distinct choices at each level.

### C24
- subtopic: D1.5
- tags: trap

**Q:** A worker's output is correct, but the supervisor's final answer garbles its citations. What is the design fix?

**A:** Stop the "telephone game": when no cross-worker synthesis is needed, forward the worker's output verbatim as the final response instead of having the supervisor re-generate it.

### C25
- subtopic: D1.5
- tags: trade-off

**Q:** A supervisor calls three independent workers one at a time. What should change?

**A:** Dispatch them concurrently (for example, as parallel tool calls) and synthesise once. Latency then ≈ slowest worker + synthesis instead of the sum of all three.

### C26
- subtopic: D1.6
- tags: definition

**Q:** What is a handoff in a swarm (peer-to-peer) topology?

**A:** A tool call through which the active agent transfers control, plus a context payload, to a peer agent. The receiver then talks to the user directly and stays active for later turns until it hands off again. There is no central supervisor.

### C27
- subtopic: D1.6
- tags: definition

**Q:** What are the three parts of a classic blackboard architecture?

**A:** The blackboard (a shared workspace of partial solutions), the knowledge sources (specialist agents that read and post to it), and a control component that decides which contribution runs next and when the problem is solved.

### C28
- subtopic: D1.6
- tags: trap

**Q:** Two swarm agents keep handing a conversation back and forth. What two fixes apply?

**A:** (1) Explicit ownership boundaries in each agent's handoff instructions. (2) A hop counter or cycle detector in state that routes to a default owner or a human after N hops. Raising temperature is not a fix.

### C29
- subtopic: D1.6
- tags: trade-off

**Q:** Swarm vs supervisor: when does a swarm win?

**A:** When low per-turn latency and direct specialist-to-user conversation matter, and a central audit point is not required. You pay with harder global control: ping-pong risk, no single policy choke point, and harder end-to-end tracing.

### C30
- subtopic: D1.6
- tags: concept

**Q:** Blackboard runs never terminate and costs spike. What is missing?

**A:** A control component with explicit stop criteria: goal reached, no progress over a window, or budget exhausted. Opportunistic agents otherwise keep reacting to each other's posts indefinitely.

### C31
- subtopic: D1.7
- tags: nvidia

**Q:** NeMo Agent Toolkit `parallel_executor`: what input does each branch get, and what does fan-in produce?

**A:** Every branch in `tool_list` receives the same shared input and runs concurrently. Fan-in appends each branch's output, in order, as separate text blocks — there is no LLM merge unless you add a synthesis step.

### C32
- subtopic: D1.7
- tags: nvidia, number

**Q:** What does `return_error_on_exception` do on the NeMo Agent Toolkit parallel executor, and what is its default?

**A:** Default `False`: the first branch exception is raised. With `True`, failed branches are captured and appended as `ERROR:` blocks, so the other branches' results still flow downstream.

### C33
- subtopic: D1.7
- tags: nvidia

**Q:** How does a NeMo Agent Toolkit `sequential_executor` pass data, and how does a step end the chain early on purpose?

**A:** Each function's output becomes the next function's input, in a fixed order with no decisions between steps. A tool raises `SequentialExecutorExit` to stop the chain and return a custom message as the workflow output.

### C34
- subtopic: D1.7
- tags: number

**Q:** How do you estimate the latency of a DAG workflow?

**A:** Take the critical path: the longest chain of dependent steps. Parallel branches contribute only their slowest member. A fully sequential chain costs the sum of all steps.

### C35
- subtopic: D1.7
- tags: nvidia, trade-off

**Q:** Predefined workflow vs autonomous agent — and which NeMo Agent Toolkit components map to each?

**A:** Known, reproducible steps → workflow: `sequential_executor` / `parallel_executor` (deterministic, cheaper, testable). Next step depends on the last observation → agent: `react_agent` or `tool_calling_agent`. Executors make no decisions between steps.

### C36
- subtopic: D1.7
- tags: trap

**Q:** Fanning 3,000 calls out at once to a 20 req/s endpoint gives 429 storms. What is the fix?

**A:** Bound in-flight concurrency (semaphore or worker pool), rate-limit on the client side (token bucket), and retry with exponential backoff plus jitter, honouring Retry-After. Immediate retries of a burst make it worse.

### C37
- subtopic: D1.8
- tags: definition

**Q:** In LangGraph, what do nodes, edges, conditional edges and reducers do?

**A:** Nodes: functions that read state and return updates. Edges: fixed transitions. Conditional edges: a function chooses the next node from state (this enables cycles). Reducers: define how updates to one state key merge, for example appending parallel results.

### C38
- subtopic: D1.8
- tags: concept

**Q:** Checkpointer vs store in LangGraph?

**A:** A checkpointer persists one thread's state at each step (resume, human-in-the-loop, time travel), keyed by `thread_id`. A store holds cross-thread memory (for example, user preferences) under namespaces, shared across that user's conversations.

### C39
- subtopic: D1.8
- tags: trap

**Q:** What happens to code placed before `interrupt()` in a LangGraph node when the run resumes?

**A:** It runs again: on resume the node re-executes from its beginning, and `interrupt()` then returns the resume value. Put side effects in a separate earlier node or make them idempotent.

### C40
- subtopic: D1.8
- tags: concept

**Q:** How do you fan out over a list whose length is known only at run time in LangGraph?

**A:** Return one `Send(node, item_state)` per item from a conditional edge (map), and use a reducer on the results key so the parallel outputs merge before the aggregate node (reduce).

### C41
- subtopic: D1.8
- tags: trap

**Q:** A draft→critic cycle ends in a recursion-limit error. Is raising the limit the fix?

**A:** Usually not. Keep an explicit counter in state and let the conditional edge exit (to escalation or best-so-far) at a maximum. The recursion limit is a safety net, not control flow.

### C42
- subtopic: D1.9
- tags: definition

**Q:** MCP server primitives and who controls each?

**A:** Tools: model-controlled actions. Resources: application-controlled context data identified by URIs. Prompts: user-controlled templates (for example, slash commands).

### C43
- subtopic: D1.9
- tags: definition

**Q:** What are the MCP client features sampling, elicitation and roots?

**A:** Sampling: the server asks the client's model for a completion. Elicitation: the server asks the user for structured input (flat JSON schema; the user can accept, decline or cancel). Roots: the client tells servers which filesystem/URI boundaries they may operate in.

### C44
- subtopic: D1.9
- tags: nvidia

**Q:** Which transports does the NeMo Agent Toolkit `mcp_client` support, and which is the default?

**A:** `streamable-http` (default, recommended for new deployments), `sse` (kept for backward compatibility), and `stdio` (local subprocess via `command`/`args`). Tool calls time out after 60 s by default (`tool_call_timeout`).

### C45
- subtopic: D1.9
- tags: nvidia, number

**Q:** `nat mcp serve`: default endpoint, and the security caveat?

**A:** It publishes workflow functions as MCP tools at `http://localhost:9901/mcp` (streamable-http). It binds to localhost by default and warns on an unauthenticated non-localhost bind. SSE cannot carry authentication, so production uses streamable-http with auth (`server_auth` or an authenticating HTTPS proxy).

### C46
- subtopic: D1.9
- tags: nvidia

**Q:** What does `nat a2a serve` publish, and where is the Agent Card?

**A:** The workflow as an A2A agent (default `http://localhost:10000`), with its functions mapped to skills and an auto-generated Agent Card at `/.well-known/agent-card.json`. Set `public_base_url` when behind Kubernetes ingress.

### C47
- subtopic: D1.9
- tags: nvidia, trap

**Q:** What workflow requirement applies when a NeMo Agent Toolkit workflow uses the `a2a_client` function group?

**A:** A2A clients are per-user, so the workflow must be per-user too — for example `per_user_react_agent`, or a function registered with `@register_per_user_function`.

### C48
- subtopic: D1.9
- tags: trade-off

**Q:** MCP vs A2A: which solves what?

**A:** MCP connects an agent to tools, resources and prompts (agent ↔ capabilities). A2A connects opaque agents as peers: discovery via Agent Cards, stateful tasks (including input-required), messages and artifacts, streaming or push updates. They complement each other.

### C49
- subtopic: D1.10
- tags: concept

**Q:** What are the three side-effect classes for tools, and what control goes with each?

**A:** Read-only: access control, no confirmation. Reversible write: lightweight confirmation or undo. Irreversible or high-impact: explicit human approval. Classifying tools this way avoids both unsafe autonomy and approval fatigue.

### C50
- subtopic: D1.10
- tags: trap

**Q:** Can a host skip confirmation for a third-party MCP tool marked `readOnlyHint: true`?

**A:** No. The MCP spec says clients must treat tool annotations as untrusted unless they come from trusted servers; a malicious server can mislabel destructive tools.

### C51
- subtopic: D1.10
- tags: concept

**Q:** Two ways to make a write tool safe to retry.

**A:** (1) A client-generated idempotency key that the backend deduplicates on. (2) A declarative operation — "set to N if version = v" (compare-and-set) instead of "add delta" — so a repeated call is rejected or has no effect.

### C52
- subtopic: D1.10
- tags: trade-off

**Q:** Tool granularity: what goes wrong when tools are too fine and when they are too coarse?

**A:** Too fine (one tool per REST endpoint or per item): many round trips, bloated context, near-duplicate confusion. Too coarse (`call_api(endpoint, payload)`, raw SQL): weak typing and broad blast radius. Aim for task-level, typed tools, with bulk variants when needed.

### C53
- subtopic: D1.10
- tags: concept

**Q:** How should a tool handle a result set too large for context?

**A:** Return a bounded page with key fields, the total count and a cursor, and offer filter and sort parameters. Never truncate silently: the agent would believe it has the full set.

### C54
- subtopic: D1.11
- tags: number

**Q:** Four chained agents each succeed 95% of the time, independently. What is the end-to-end success rate?

**A:** 0.95⁴ ≈ 81%. Errors compound multiplicatively across stages; verification plus retry between stages, or fewer stages, is how you recover reliability.

### C55
- subtopic: D1.11
- tags: number

**Q:** Parallel sub-agents: how do latency and token cost combine?

**A:** Latency ≈ slowest sub-agent + orchestration overhead (max). Tokens ≈ the sum of all sub-agents + orchestrator (each pays for its own context). Multi-agent designs usually buy wall-clock time with more tokens.

### C56
- subtopic: D1.11
- tags: trade-off

**Q:** When does a multi-agent design pay off, and when should you collapse to a single agent?

**A:** It pays for parallel breadth, context isolation (untrusted reader vs privileged actor), or many confusable tools across separable domains. Collapse it when tasks are tightly coupled, the tool count is small, or handoffs lose information and add latency.

### C57
- subtopic: D1.12
- tags: definition

**Q:** What is durable execution, and what constraint does it put on workflow code?

**A:** An engine persists each step's result in an event history and rebuilds state after a crash by replaying it. Workflow code must be deterministic: LLM calls and side effects run as recorded activities, and code changes must be versioned so in-flight runs replay correctly.

### C58
- subtopic: D1.12
- tags: concept

**Q:** Why do long-running activities use heartbeats in addition to a start-to-close timeout?

**A:** The timeout must allow the longest legitimate run (hours), so it detects dead workers far too slowly. Heartbeats with a short heartbeat timeout detect a dead worker within minutes, and recorded progress lets the retry resume.

### C59
- subtopic: D1.12
- tags: concept

**Q:** What is the saga pattern for multi-step agent actions?

**A:** Without distributed transactions, each completed step gets a compensating action (cancel hotel, cancel flight) that runs in reverse order when a later step fails. Steps and compensations must be idempotent, with outcomes durably recorded.

### C60
- subtopic: D1.12
- tags: trap

**Q:** An event-driven agent consumes a queue with at-least-once delivery. What must it assume, and how does it cope?

**A:** It must assume duplicates. Deduplicate on a stable event ID and make side effects idempotent on that key. Acknowledging on receipt "to avoid redelivery" just converts duplicates into silently lost events.
