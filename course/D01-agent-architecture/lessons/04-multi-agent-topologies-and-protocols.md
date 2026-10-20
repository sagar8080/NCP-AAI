---
id: D01-L04
title: "Multi-Agent Topologies, MCP and A2A"
subtopics: [D1.5, D1.6, D1.9, D1.11]
minutes: 45
---
# Multi-Agent Topologies, MCP and A2A

> After this lesson you can decide whether a problem justifies multiple agents at all, choose between a supervisor/hierarchy and a swarm/blackboard, and pick MCP or A2A (or both) for each connection.

## Scope and prerequisites

**Prerequisites:** Routing, DAGs, tool schemas and scope. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](01-react-loop-and-tool-design.md); [D01-L03 · Routing, Workflows and Parallel Execution](03-routing-and-workflow-topologies.md).

**Official study-guide objective references:** 1.3, 1.5. **Local course tags:** D1.5, D1.6, D1.9, D1.11. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Single agent vs multi-agent (D1.11)
2. Supervisor and hierarchical topologies (D1.5)
3. Swarm, peer-to-peer handoffs and blackboards (D1.6)
4. MCP vs A2A (D1.9)

## Problem and design context

Multi-agent systems are attractive and expensive. The exam's multi-agent questions tend to test one of three judgements:

1. **Should this be multi-agent at all?** Weigh the extra LLM calls, latency, token cost and error compounding against the benefits: context isolation, specialisation, parallelism and team ownership.
2. **Which topology?** Choose centralised control (supervisor, hierarchy) or decentralised handoffs (swarm, peer-to-peer, blackboard).
3. **Which protocol for which link?** MCP connects an agent to *tools and context*. A2A connects an agent to *another agent*. The exam often gives a scenario where one of the two is the obvious fit and the other is a plausible distractor.

## Single agent vs multi-agent (D1.11)

| Dimension | Single agent | Multi-agent |
|---|---|---|
| LLM calls / tokens | Lowest for the same task | Higher: coordination hops, repeated instructions, handoff summaries |
| Latency | Sequential loop | More hops, but independent sub-tasks can run **in parallel** |
| Context | One window holds everything and can overflow or get distracted | **Context isolation**: each agent sees only its sub-task and tools |
| Tool selection | Degrades as the tool count grows | Each specialist has a small, focused toolset |
| Error behaviour | One trajectory to debug | **Error compounding** across hand-offs; misunderstandings at interfaces |
| Ownership | One prompt, one team | Separate teams, deployments, models, and even frameworks |
| Evaluation | Trajectory eval of one loop | Evaluate each agent **and** the coordination (D3.1) |

**Error compounding.** If a task passes through *n* agents and each one handles its part correctly with probability *p*, the chance the whole chain succeeds is roughly *pⁿ*: 0.95⁵ ≈ 0.77. Every extra hop is another place where information is lost, misread or hallucinated. Verification steps, structured hand-off formats and fewer hops are the mitigations.

**Cost.** Anthropic's write-up of its multi-agent research system reports that agents used about 4× the tokens of chat interactions, and multi-agent systems about 15×. It concludes that multi-agent systems fit valuable tasks with heavy parallelism, information that exceeds a single context window, or many complex tools. They fit poorly when all agents need the same context or when there are many dependencies between agents. Treat these multiples as that team's observation, not a law. The direction is what matters for the exam.

**Rule of thumb:** start with one agent and good tools. Split when you hit a concrete limit: too many tools, context overflow, independent parallel work, different security or ownership boundaries, or different model needs.

## Supervisor and hierarchical topologies (D1.5)

A **supervisor** is a coordinator agent. It decomposes the request, delegates focused sub-tasks to worker agents (usually exposed to it as tools), receives their results, and decides the next step or finishes. A **hierarchy** nests this: a top supervisor delegates to team supervisors, which delegate to workers.

```mermaid
flowchart TD
    U[User] --> S[Supervisor<br/>plans, delegates, aggregates]
    S -- "sub-task" --> W1[Research agent]
    S -- "sub-task" --> W2[Coding agent]
    S -- "sub-task" --> T[Team lead: Data]
    T --> W3[SQL agent]
    T --> W4[Viz agent]
    W1 -- result --> S
    W2 -- result --> S
    T -- result --> S
    S --> A[Answer]
```

Properties:
- **Central control and auditability.** Every delegation passes through one place, which makes it easy to trace, apply policy and stop the run.
- **Context isolation.** Workers get a sub-task, not the whole conversation, which saves tokens, keeps each worker's context focused, and limits data exposure (least privilege for context).
- **Cost.** At least one supervisor LLM call per delegation round, plus the workers' own calls. The supervisor's context grows with every result it collects.
- **Bottleneck and single point of failure.** A weak supervisor misroutes or loses details when it summarises. Guard it with max turns and an enum-constrained routing tool.
- **Parallel delegation.** A supervisor can fan out several independent sub-tasks in one turn (Lesson 3).
- **Hierarchy** keeps each supervisor's span of control small. The cost is more hops, and so more latency and more compounding.

A supervisor with a loop differs from a **router** (Lesson 3), which dispatches once and never aggregates.

## Swarm, peer-to-peer handoffs and blackboards (D1.6)

In a **swarm**, there is no central coordinator. One agent is *active* at a time and either responds or **hands off** control to a peer, typically by calling a `transfer_to_<agent>` tool. OpenAI's educational Swarm library popularised the term. LangGraph also offers swarm-style handoffs.

```mermaid
flowchart LR
    U[User] --> Tr[Triage agent]
    Tr -- handoff --> B[Billing agent]
    B -- handoff --> Sh[Shipping agent]
    Sh -- handoff --> B
    Sh --> A[Answer to user]
    H[(Shared conversation<br/>history / state)] -.-> Tr & B & Sh
```

Properties:
- **Fewer coordination calls.** A handoff is a single tool call by the active agent, with no supervisor round-trip.
- **Shared context.** Agents usually share the conversation history, so nothing is lost at a handoff. For the same reason nothing is isolated, and the history keeps growing.
- **Decentralised control.** Each agent needs to know its peers and when to hand off. It is harder to audit the overall flow, and there is a risk of **ping-pong** handoffs, which need a max-handoffs guard.
- **Good fit:** conversational flows where the "owner" of the dialogue changes, such as customer service triage → billing → returns.

A **blackboard** architecture is the shared-memory form of peer-to-peer coordination. Agents read from and write to a common workspace of facts, partial solutions and tasks. A control component, or the agents themselves, decides who acts next based on the blackboard's contents. The blackboard decouples agents from one another (they need not know each other), but you have to design concurrency control, a schema for entries, and a termination condition.

| Topology | Control | Context | Typical failure |
|---|---|---|---|
| Supervisor | Central loop | Isolated per worker | Supervisor bottleneck/misrouting; growing supervisor context |
| Hierarchical | Tree of supervisors | Isolated per team | Latency and compounding across levels |
| Swarm / handoff | Decentralised, active agent | Shared history | Ping-pong, unclear ownership, context bloat |
| Blackboard | Shared state + scheduler | Shared workspace | Conflicting writes, no convergence |

## MCP vs A2A (D1.9)

**Model Context Protocol (MCP)** standardises how an AI application gets **tools and context**.
- **Roles.** A **host** (the AI application) runs one **client** per **server** it connects to.
- **Server features:**
  - **Tools**: model-controlled functions, with `tools/list` and `tools/call`.
  - **Resources**: application-controlled data identified by URIs.
  - **Prompts**: user-controlled templates.
- **Client features** that servers can use: **sampling** (the server asks the host's model for a completion), **roots** (the filesystem or URI boundaries the server may use) and **elicitation** (the server asks the user for input).
- **Wire format.** JSON-RPC 2.0, with capability negotiation during initialisation.
- **Transports.** **stdio** (the host launches a local server as a subprocess) and **Streamable HTTP** (a remote server on a single endpoint, optionally streaming via SSE). Streamable HTTP replaced the older HTTP+SSE transport from spec version 2024-11-05, which remains only for backwards compatibility.

**Agent2Agent (A2A)** standardises how **agents talk to agents** that may be opaque, remote, and built on different frameworks. It is now a Linux Foundation project.
- **Agent Card**: JSON metadata advertising identity, endpoint, capabilities (such as streaming and push notifications), input/output modes, security schemes and **skills**. By convention it is served at a well-known URL (`/.well-known/agent-card.json` in recent spec versions).
- **Task**: the unit of work, which has a lifecycle. In the v0.3 JSON-RPC binding the states are `submitted`, `working`, `input-required`, `auth-required`, `completed`, `canceled`, `failed`, `rejected` and `unknown`. Newer spec versions rename them in `TASK_STATE_*` form.
- **Messages and Artifacts**: exchanges are made of **Parts** (text, file or structured data).
- **Operations**: send a message (synchronous or streaming), get or cancel a task, resubscribe to a stream, and push-notification configuration for long-running work. The v0.3 JSON-RPC methods are `message/send`, `message/stream`, `tasks/get` and `tasks/cancel`.

| Question | MCP | A2A |
|---|---|---|
| What is on the other end? | A tool/data server (deterministic capability) | Another agent (autonomous, may reason, ask for input, take long) |
| Granularity | Function call with a JSON-Schema input | Task delegation, with a message and artifacts |
| Discovery | `tools/list`, `resources/list`, `prompts/list` after connecting | Agent Card (skills) before connecting |
| Long-running work | Tool calls are request/response (progress notifications exist) | First-class: task states, streaming, push notifications, `input-required` |
| Opacity | Server exposes its operations | Agent keeps its internals, memory and tools private |
| Typical link | Agent → GitHub/DB/search tools | Supervisor → another team's agent |

They are **complementary**: an agent may be an A2A server to its callers and an MCP client to its tools. Security applies to both. Third-party MCP servers and remote agents are supply-chain risks (D9.10): tool descriptions can carry injected instructions, and annotations or Agent Card claims are not proof of behaviour.

## Implementation walkthrough

Supervisor routing tool with an enum, so the supervisor cannot invent workers (Lab 3):

```python
route_tool = {"type": "function", "function": {
    "name": "route",
    "description": "Delegate a focused sub-task to one worker, or FINISH. Workers: "
                   "billing: invoices/refunds; shipping: delivery/tracking; tech: login/errors",
    "parameters": {"type": "object", "additionalProperties": False,
        "properties": {"worker": {"type": "string", "enum": ["billing", "shipping", "tech", "FINISH"]},
                       "task": {"type": "string"}, "answer": {"type": "string"}},
        "required": ["worker", "task"]}}}
```

Swarm handoff tools are zero-argument functions, one per allowed peer:

```python
def handoff_tools(peers):
    return [{"type": "function", "function": {"name": f"transfer_to_{p}",
             "description": f"Hand the conversation to {p}.",
             "parameters": {"type": "object", "properties": {}}}} for p in peers]
```

A minimal A2A Agent Card (the shape follows the v0.3 required fields):

```json
{
  "protocolVersion": "0.3.0",
  "name": "Currency Agent",
  "description": "Converts amounts between currencies using live rates.",
  "url": "https://agents.example.com/currency",
  "version": "1.2.0",
  "capabilities": {"streaming": true, "pushNotifications": false},
  "defaultInputModes": ["text/plain"],
  "defaultOutputModes": ["text/plain", "application/json"],
  "skills": [{"id": "convert_currency", "name": "Convert currency",
              "description": "Convert an amount from one currency to another",
              "tags": ["finance"], "examples": ["How much is 100 USD in EUR?"]}]
}
```

## NVIDIA implementation

**Hierarchies in NeMo Agent Toolkit.** In NAT, agents are functions, so any agent can be listed in another agent's `tool_names`. The repository's *mixture of agents* example has a `react_agent` acting as the orchestrator over specialist `tool_calling_agent`s (for example a math agent and an internet agent), each with its own tools and its own `llm_name`:

```yaml
functions:
  math_agent:
    _type: tool_calling_agent
    tool_names: [calculator]
    llm_name: agent_executor
    description: "Useful for performing simple mathematical calculations."
  internet_agent:
    _type: tool_calling_agent
    tool_names: [wikipedia_search, current_datetime]
    llm_name: agent_executor
    description: "Useful for performing simple internet searches."
workflow:
  _type: react_agent            # supervisor
  tool_names: [math_agent, internet_agent]
  llm_name: agent_orchestrator
```

NAT's `router_agent` covers the single-pass case. The profiler and observability integrations show you per-agent tokens and latency, so you can quantify the multi-agent overhead.

**MCP in NAT.**
- **Client.** The `mcp_client` function group connects to an MCP server, discovers its tools and registers them as NAT functions. Configure it with `server.transport` (`stdio`, `sse` or `streamable-http`), `server.url` or `server.command`/`args`, `include`/`exclude` filters and `tool_overrides`. Documented options also include `tool_call_timeout` (default 60 s) and reconnect with backoff. MCP client support needs the `nvidia-nat[mcp]` extra.
- **Server.** `nat mcp serve --config_file …` publishes a workflow's functions as MCP tools. The defaults are `localhost:9901` and `/mcp` over streamable-http, with `--transport sse` for backwards compatibility. `nat mcp client tool list` and `nat mcp client ping` inspect a server. The security guidance: SSE does not support authentication; do not bind to a non-localhost address without authentication (the server logs a warning if you do); for production use streamable-http behind a trusted network or an authenticating HTTPS reverse proxy. The docs' security section still says server-side authentication is not built in, while recent releases add a `server_auth` option (OAuth 2.0 resource-server token verification) for streamable-http.

```yaml
function_groups:
  mcp_tools:
    _type: mcp_client
    server:
      transport: streamable-http
      url: "http://localhost:9901/mcp"
    include: [tool_a, tool_b]
workflow:
  _type: react_agent
  tool_names: [mcp_tools]
  llm_name: nim_llm
```

**A2A in NAT.**
- **Server.** `nat a2a serve --config_file …` publishes a workflow as an A2A agent with an Agent Card.
- **Client.** The `a2a_client` function group (configured with the remote agent's `url` and a `task_timeout`) exposes a remote agent to a NAT agent as a callable tool. The docs' examples pair it with the `per_user_react_agent` workflow type, noting that a per-user workflow is required for A2A clients.
- **Install.** A2A needs the `nvidia-nat[a2a]` extra and is built on the official A2A Python SDK.

NAT's own docs summarise the split this way: A2A is agent-level (high-level tasks, Agent Card with skills, for multi-agent systems), and MCP is tool-level (specific functions, tool list with schemas). You can use both together.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Single agent + good tools | One domain, modest toolset, context fits | Tool count or context overflows; hard ownership boundaries | Lowest |
| Supervisor | Multi-step tasks spanning specialists; need central audit/control; context isolation | Simple single-intent requests (use a router) | +1 supervisor call per round |
| Hierarchical | Many specialists; organisational teams | Latency-critical; shallow problems | Most hops; most compounding |
| Swarm / handoffs | Conversational ownership changes; low-latency handoffs | You need central policy/audit or strict isolation | Fewest coordination calls; shared-context growth |
| Blackboard | Many loosely coupled contributors to a shared solution | Simple pipelines | Scheduler + concurrency overhead |
| MCP link | Agent needs tools/data/prompts from a server | Delegating open-ended work to an autonomous peer | Request/response tool calls |
| A2A link | Delegating tasks to independently built/deployed agents; long-running work | Calling a simple deterministic function | Task lifecycle, streaming/push |

## Exam distinctions

- **"Multi-agent is always more accurate."** It adds hops, tokens and compounding error. Its benefits (isolation, parallelism, specialisation) must outweigh that. Start single-agent.
- **"MCP is for agent-to-agent communication."** MCP connects an application to tools, resources and prompts. Agent-to-agent task delegation with discovery via Agent Cards, task lifecycle and push notifications is A2A's job. The reverse mistake, using A2A to expose a stateless function, adds needless ceremony.
- **"A2A replaces MCP."** They are complementary and often used together in one system.
- **"A swarm isolates context like a supervisor does."** Swarm agents usually share the conversation history. Isolation is the supervisor/worker property.
- **"A supervisor is just a router."** A router dispatches once. A supervisor loops, delegates several times, and aggregates.
- **"SSE is the current MCP remote transport."** Streamable HTTP replaced HTTP+SSE. SSE remains only for backwards compatibility.
- **Trusting remote metadata.** Agent Cards, tool descriptions and annotations from third parties are untrusted input. Vet servers, pin versions, and enforce authorisation on your side.

## Technical self-assessment

1. Your support assistant must hand the *conversation* to a returns specialist once the user mentions a return, and the specialist needs the full chat so far. Supervisor or swarm?
<details><summary>Answer</summary>Swarm-style handoff. The active agent transfers ownership of the dialogue, and the peer continues with the shared history, with no supervisor round-trip on each turn. A supervisor would isolate context (the specialist sees only a sub-task) and add a coordination call per hop. Add a max-handoffs guard.</details>

2. Team A's forecasting agent (LangGraph, deployed separately, can take 10+ minutes, sometimes asks for clarification) must be callable from Team B's NAT orchestrator. MCP or A2A?
<details><summary>Answer</summary>A2A. It connects two independently built agents across frameworks. It has an Agent Card for discovery, a task lifecycle with `working`/`input-required` states, and streaming or push notifications for long-running work. In NAT, Team B would use an `a2a_client` function group, and Team A could be served with `nat a2a serve` if it were a NAT workflow.</details>

3. A single agent has 45 tools across 5 domains, and tool-selection errors are rising. Name two architectural fixes and one cost each.
<details><summary>Answer</summary>(a) A router in front of domain specialists. Cost: misrouting risk, and it cannot serve multi-intent requests. (b) A supervisor with domain workers. Cost: an extra LLM call per delegation plus compounding error. Filtering the tools per request (retrieval over tool descriptions) is a third option; its cost is that the right tool may be filtered out.</details>

## Applied exam analysis

**Existing course bank Q30 · D1.5.** A supplier-risk agent must follow ownership through three subsidiaries and explain which sanctioned entity controls a vendor. Documents contain many similar names. Which architecture best supports this relational question?

- **A.** Resolve entities to stable IDs and traverse provenance-bearing ownership edges, retrieving source documents to substantiate the resulting path
- **B.** Use only dense similarity over company-name strings and infer ownership from proximity
- **C.** Ask each specialist to guess the ultimate owner and majority-vote the names
- **D.** Place all company descriptions in a larger context without representing ownership relationships

**Answer: A.** A knowledge graph represents typed relationships needed for multi-hop reasoning. Entity resolution, edge validity, and source provenance matter; text similarity alone does not establish an ownership path.

- **B:** Semantic similarity is not proof of an ownership relationship.
- **C:** Correlated guesses do not establish an auditable path through entities.
- **D:** A larger context does not by itself create validated relational structure.

## References

- NeMo Agent Toolkit, A2A integration (source doc, includes the A2A vs MCP table): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/integrations/a2a.md
- NeMo Agent Toolkit, MCP client: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/build-workflows/mcp-client.md
- NeMo Agent Toolkit, MCP server (`nat mcp serve`): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/run-workflows/mcp-server.md
- NeMo Agent Toolkit, mixture-of-agents example: https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/examples/agents/mixture_of_agents
- Model Context Protocol specification (2025-06-18): https://modelcontextprotocol.io/specification/2025-06-18
- MCP transports: https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
- A2A Protocol specification: https://a2a-protocol.org/latest/specification/
- A2A v0.3.0 specification: https://a2a-protocol.org/v0.3.0/specification/
- Anthropic, *How we built our multi-agent research system*: https://www.anthropic.com/engineering/multi-agent-research-system
- OpenAI Swarm (educational handoff framework): https://github.com/openai/swarm
