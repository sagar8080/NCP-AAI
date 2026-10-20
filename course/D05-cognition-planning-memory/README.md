---
id: D05
domain: D5
title: "Cognition, Planning, and Memory"
weight: 10
hours: 7
---
# D5 · Cognition, Planning, and Memory

## Domain structure: Reasoning, planning and memory systems

**Prerequisites:** D1 planning and graph orchestration; context windows and persistence.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Reasoning search | CoT; self-consistency; ToT; GoT; test-time compute | Compare candidate generation, branching, reuse and evaluation costs. |
| Planning | Task decomposition; HTN-style structure; DAG scheduling; replanning | Identify prerequisites and invalidate only affected work after new evidence. |
| Memory representation | Working; episodic; semantic; procedural; short/long-term storage | Match content semantics and access policy to storage and retrieval. |
| Memory lifecycle | Write admission; decay; dedupe; recency/relevance/importance; Reflexion | Resolve conflicts, reject invalid learned rules and preserve provenance. |

```mermaid
flowchart TD
  Task["Current task"] --> Working["Working context"]
  Working --> Plan["Reasoning + dependency plan"]
  Plan --> Act["Action + feedback"]
  Act --> Write["Validated memory-write policy"]
  Write --> Store["Episodic / semantic / procedural store"]
  Store --> Retrieve["Permission + relevance + recency + authority"]
  Retrieve --> Working
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=8). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 5.1 | [D05-L03 · Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation](lessons/03-memory-architecture.md); [D05-L04 · Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion](lessons/04-memory-lifecycle-reflection.md) |
| 5.2 | [D05-L01 · Reasoning Strategies, Self-Consistency and Test-Time Compute](lessons/01-reasoning-strategies-test-time-compute.md); [D05-L02 · Task Decomposition, Replanning, Uncertainty and DAG Planning](lessons/02-planning-decomposition-dag.md) |
| 5.3 | [D05-L02 · Task Decomposition, Replanning, Uncertainty and DAG Planning](lessons/02-planning-decomposition-dag.md); [D01-L02 · Plan-and-Execute, ReWOO and Reflection Loops](../D01-agent-architecture/lessons/02-planning-and-reflection-patterns.md) |
| 5.4 | [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](../D01-agent-architecture/lessons/05-graph-orchestration-and-durable-agents.md); [D05-L03 · Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation](lessons/03-memory-architecture.md) |
| 5.5 | [D05-L04 · Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion](lessons/04-memory-lifecycle-reflection.md); [D03-L04 · Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer](../D03-evaluation-tuning/lessons/04-prompting-vs-finetuning-peft-and-preference-tuning.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D5.1, D5.2, D5.3 | [D05-L01 · Reasoning Strategies, Self-Consistency and Test-Time Compute](lessons/01-reasoning-strategies-test-time-compute.md) |
| D5.4, D5.11, D5.12 | [D05-L02 · Task Decomposition, Replanning, Uncertainty and DAG Planning](lessons/02-planning-decomposition-dag.md) |
| D5.5, D5.6, D5.9 | [D05-L03 · Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation](lessons/03-memory-architecture.md) |
| D5.7, D5.8, D5.10 | [D05-L04 · Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion](lessons/04-memory-lifecycle-reflection.md) |

## Learning objectives

- Choose between chain-of-thought, Tree-of-Thoughts and Graph-of-Thoughts for a task based on step structure, evaluability of intermediate states and cost (D5.1)
- Apply self-consistency and best-of-N correctly: temperature > 0, vote on normalised answers, use agreement as confidence, stop early, and budget test-time compute per step (D5.2)
- Place reasoning models (thinking on/off, thinking budgets) in an agent: planning and verification vs routing and formatting; Nemotron toggles and NIM `max_thinking_tokens` (D5.3)
- Decompose tasks (flat, least-to-most, as-needed, HTN-style methods with preconditions) and name the events that should trigger a replan vs a retry (D5.4)
- Distinguish short-term (context/working) memory from long-term memory and manage the context window with windows, summaries, pinned facts and retrieval (D5.5)
- Map episodic, semantic and procedural memory to storage (event log, profile KV, knowledge graph, vector store, versioned prompts/tools) (D5.6)
- Design memory write policies: salience, extraction, importance scoring, decay/forgetting, dedupe/merge, hot-path vs background writes (D5.7)
- Rank memories by recency × relevance × importance after hard filters, and resolve conflicting memories by time, validity intervals and source trust (D5.8)
- Enforce multi-user memory isolation (identity from the session, filter before ranking, fail closed) and handle PII, retention and erasure in memory (D5.9)
- Use Reflexion-style reflection memory with an external evaluator signal, bounded and scoped lessons, and promotion to procedural memory only after validation (D5.10)
- Decide when an agent should ask, clarify or act using confidence, reversibility and the cost of asking (D5.11)
- Design LLMCompiler-style DAG plans (planner, task fetching, parallel executor, joiner) and compute their critical-path latency (D5.12)

## Lessons and reading order

1. [Reasoning Strategies, Self-Consistency and Test-Time Compute](lessons/01-reasoning-strategies-test-time-compute.md) — 40 min (D5.1, D5.2, D5.3)
2. [Task Decomposition, Replanning, Uncertainty and DAG Planning](lessons/02-planning-decomposition-dag.md) — 40 min (D5.4, D5.11, D5.12)
3. [Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation](lessons/03-memory-architecture.md) — 40 min (D5.5, D5.6, D5.9)
4. [Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion](lessons/04-memory-lifecycle-reflection.md) — 40 min (D5.7, D5.8, D5.10)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Agent Toolkit documentation — https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NeMo Agent Toolkit, Test Time Compute — https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/test-time-compute.html
- NeMo Agent Toolkit, Reasoning Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/reasoning-agent/reasoning-agent.html
- NeMo Agent Toolkit, ReWOO Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/rewoo-agent/rewoo-agent.html
- NeMo Agent Toolkit, Parallel Executor — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/parallel-executor/parallel-executor.html
- NeMo Agent Toolkit, Memory — https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html
- NeMo Agent Toolkit, Automatic Memory Wrapper Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/auto-memory-wrapper/auto-memory-wrapper.html
- NeMo Agent Toolkit source (GitHub) — https://github.com/NVIDIA/NeMo-Agent-Toolkit
- NIM for LLMs, Thinking Budget Control — https://docs.nvidia.com/nim/large-language-models/1.12.0/thinking-budget-control.html
- NVIDIA-Nemotron-Nano-9B-v2 model card — https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2
- Llama-3.3-Nemotron-Super-49B-v1 model card — https://huggingface.co/nvidia/Llama-3_3-Nemotron-Super-49B-v1
- NVIDIA API catalog — https://build.nvidia.com/
- Papers: Self-Consistency https://arxiv.org/abs/2203.11171 · Tree of Thoughts https://arxiv.org/abs/2305.10601 · Graph of Thoughts https://arxiv.org/abs/2308.09687 · Test-time compute scaling https://arxiv.org/abs/2408.03314 · LLMCompiler https://arxiv.org/abs/2312.04511 · Generative Agents https://arxiv.org/abs/2304.03442 · Reflexion https://arxiv.org/abs/2303.11366 · CoALA https://arxiv.org/abs/2309.02427 · MemGPT https://arxiv.org/abs/2310.08560
