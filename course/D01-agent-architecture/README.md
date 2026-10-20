---
id: D01
domain: D1
title: "Agent Architecture and Design"
weight: 15
hours: 9
---
# D1 · Agent Architecture and Design

## Domain structure: Control architecture and orchestration

**Prerequisites:** LLM inference, message history, JSON schemas and API calls.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Agent control | ReAct; deliberative planning; hybrid/replanning controllers; termination | Track where observations can alter the next action. |
| Execution topology | Routers; sequential executors; fan-out/fan-in; DAG dependencies | Calculate the critical path and distinguish routing from concurrent execution. |
| Coordination | Supervisor; hierarchy; swarm/handoff; blackboard; MCP; A2A | Separate request ownership, communication protocol and context isolation. |
| State and durability | State transitions; reducers; checkpoints; interrupts; operation identity | Explain replay, failure recovery and external side-effect reconciliation. |

```mermaid
flowchart TD
  Goal["Goal + constraints"] --> Control["ReAct / plan-execute / fixed workflow"]
  Control --> State["State + transition policy"]
  State --> Tools["Typed tools + authorization"]
  Tools --> Observation["Observations"]
  Observation --> State
  State --> Coordination["Supervisor / handoff / DAG"]
  State --> Durable["Checkpoints + interrupts + idempotency"]
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=4). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 1.1 | [D10-L03 · Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX](../D10-human-ai-oversight/lessons/03-calibrated-trust-explainability-voice.md); [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](../D10-human-ai-oversight/lessons/01-risk-tiered-oversight-and-approval-gates.md) |
| 1.2 | [D01-L01 · The ReAct Loop and Tool Design](lessons/01-react-loop-and-tool-design.md); [D01-L02 · Plan-and-Execute, ReWOO and Reflection Loops](lessons/02-planning-and-reflection-patterns.md) |
| 1.3 | [D01-L04 · Multi-Agent Topologies, MCP and A2A](lessons/04-multi-agent-topologies-and-protocols.md) |
| 1.4 | [D05-L03 · Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation](../D05-cognition-planning-memory/lessons/03-memory-architecture.md); [D05-L04 · Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion](../D05-cognition-planning-memory/lessons/04-memory-lifecycle-reflection.md) |
| 1.5 | [D01-L03 · Routing, Workflows and Parallel Execution](lessons/03-routing-and-workflow-topologies.md); [D01-L04 · Multi-Agent Topologies, MCP and A2A](lessons/04-multi-agent-topologies-and-protocols.md) |
| 1.6 | [D01-L03 · Routing, Workflows and Parallel Execution](lessons/03-routing-and-workflow-topologies.md); [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](lessons/05-graph-orchestration-and-durable-agents.md); [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](../D02-agent-development/lessons/01-function-calling-and-tool-prompts.md) |
| 1.7 | [D06-L04 · Agentic RAG, GraphRAG and Text-to-SQL](../D06-knowledge-integration/lessons/04-agentic-rag-graphrag-text-to-sql.md) |
| 1.8 | [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](lessons/05-graph-orchestration-and-durable-agents.md); [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](../D04-deployment-scaling/lessons/04-stateless-services-routing-backpressure.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D1.1, D1.10 | [D01-L01 · The ReAct Loop and Tool Design](lessons/01-react-loop-and-tool-design.md) |
| D1.2, D1.3 | [D01-L02 · Plan-and-Execute, ReWOO and Reflection Loops](lessons/02-planning-and-reflection-patterns.md) |
| D1.4, D1.7 | [D01-L03 · Routing, Workflows and Parallel Execution](lessons/03-routing-and-workflow-topologies.md) |
| D1.5, D1.6, D1.9, D1.11 | [D01-L04 · Multi-Agent Topologies, MCP and A2A](lessons/04-multi-agent-topologies-and-protocols.md) |
| D1.8, D1.12 | [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](lessons/05-graph-orchestration-and-durable-agents.md) |

## Learning objectives

- Trace a ReAct Thought → Action → Observation loop, name its failure modes (loops, oscillation, runaway tokens, hung tools), and match each to a guard: step cap, token budget, repeat detection, timeout, errors-as-observations (D1.1)
- Choose between ReAct, Plan-and-Execute, ReWOO and LLMCompiler from observation-dependence, LLM-call budget and parallelism, and explain what ReWOO gives up by never replanning on observations (D1.2, D1.7)
- Design reflection, self-critique and evaluator-optimizer loops with an external signal and bounded rounds, and distinguish Reflexion's episodic verbal memory from Self-Refine (D1.3)
- Decide between one generalist agent, a single-pass intent router with fallback, and a supervisor, and state the router's single-branch limitation (D1.4, D1.5)
- Compare supervisor, hierarchical, swarm/handoff and blackboard topologies on control, context isolation, cost and failure modes (D1.5, D1.6)
- Pick deterministic sequential, parallel (fan-out/fan-in) or DAG workflows over autonomous agents when the path is known, and estimate latency and cost for each (D1.7)
- Model an agent as a graph (state, reducers, nodes, conditional edges, cycles), and use checkpoints, threads and interrupts for resume and HITL without duplicating side effects (D1.8, D1.12)
- Explain MCP (host/client/server; tools, resources, prompts; stdio and Streamable HTTP) versus A2A (Agent Cards, tasks, streaming and push), and when to use each or both (D1.9)
- Design tool schemas with the right granularity, enums and required fields, a side-effect class, idempotency keys and confirmation gates (D1.10)
- Quantify single- vs multi-agent trade-offs (calls, tokens, latency, error compounding, context isolation), and design async/event-driven long-running agents with job IDs, idempotent handlers and durable state (D1.11, D1.12)

## Lessons and reading order

1. [The ReAct Loop and Tool Design](lessons/01-react-loop-and-tool-design.md): 40 min (D1.1, D1.10)
2. [Plan-and-Execute, ReWOO and Reflection Loops](lessons/02-planning-and-reflection-patterns.md): 40 min (D1.2, D1.3)
3. [Routing, Workflows and Parallel Execution](lessons/03-routing-and-workflow-topologies.md): 35 min (D1.4, D1.7)
4. [Multi-Agent Topologies, MCP and A2A](lessons/04-multi-agent-topologies-and-protocols.md): 45 min (D1.5, D1.6, D1.9, D1.11)
5. [Graph Orchestration, Checkpoints and Long-Running Agents](lessons/05-graph-orchestration-and-durable-agents.md): 40 min (D1.8, D1.12)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Agent Toolkit documentation: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NeMo Agent Toolkit, ReAct agent: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/react-agent/
- NeMo Agent Toolkit source and examples: https://github.com/NVIDIA/NeMo-Agent-Toolkit
- NeMo Agent Toolkit agents docs (ReAct, ReWOO, Router, Sequential/Parallel executors, Tool calling, Reasoning): https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/docs/source/components/agents
- NeMo Agent Toolkit A2A integration: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/components/integrations/a2a.md
- NeMo Agent Toolkit MCP client: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/build-workflows/mcp-client.md
- NVIDIA Technical Blog, *Introduction to LLM Agents*: https://developer.nvidia.com/blog/introduction-to-llm-agents/
- NVIDIA-Certified Professional: Agentic AI: https://www.nvidia.com/en-us/learn/certification/agentic-ai-professional/
- NVIDIA API catalog (NIM endpoints for live labs): https://build.nvidia.com/
- Model Context Protocol specification: https://modelcontextprotocol.io/specification/2025-06-18
- A2A Protocol specification: https://a2a-protocol.org/latest/specification/
- Papers: ReAct https://arxiv.org/abs/2210.03629 · ReWOO https://arxiv.org/abs/2305.18323 · LLMCompiler https://arxiv.org/abs/2312.04511 · Reflexion https://arxiv.org/abs/2303.11366 · Self-Refine https://arxiv.org/abs/2303.17651
