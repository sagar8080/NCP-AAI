# NCP-AAI Exam Blueprint & Mock Authoring Spec

## Official exam facts (NVIDIA certification page, checked Oct 1, 2026)

| Item | Value |
|---|---|
| Credential | NVIDIA-Certified Professional: Agentic AI (NCP-AAI) |
| Level | Professional (intermediate) — 1–2 yrs AI/ML, hands-on production agentic work |
| Questions | 60–70, multiple choice / multiple response |
| Time | 120 minutes (~1.8 min per question) |
| Delivery | Online, remotely proctored, English |
| Price / validity | $200 / 2 years (recertify by retaking) |
| Pass score | Not published — these mocks use **70%** as the target line |

## Domain weights → questions per mock (65 questions)

| # | Domain | Weight | Q / mock | Q across 4 mocks |
|---|---|---|---|---|
| D1 | Agent Architecture and Design | 15% | 10 | 40 |
| D2 | Agent Development | 15% | 10 | 40 |
| D3 | Evaluation and Tuning | 13% | 9 | 36 |
| D4 | Deployment and Scaling | 13% | 8 | 32 |
| D5 | Cognition, Planning, and Memory | 10% | 7 | 28 |
| D6 | Knowledge Integration and Data Handling | 10% | 7 | 28 |
| D7 | NVIDIA Platform Implementation | 7% | 5 | 20 |
| D8 | Run, Monitor, and Maintain | 5% | 3 | 12 |
| D9 | Safety, Ethics, and Compliance | 5% | 3 | 12 |
| D10 | Human-AI Interaction and Oversight | 5% | 3 | 12 |
| | **Published weight total** | **98%** | **65** | **260** |

The [official webpage](https://www.nvidia.com/en-us/learn/certification/agentic-ai-professional/) currently totals 98%, not 100%. We normalize by 98 and use largest-remainder rounding to 65 items; the tied final D3/D4 remainder is assigned to D3. The linked [study-guide PDF](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf) instead lists D4 at 5% and D8 at 7%, totaling 92%. We use the webpage for weights and the PDF for numbered objectives. This is a documented local allocation, not a claim about a private exam form. The 120 local subtopic IDs below are teaching subdivisions; each question separately records an official `objective`.

## Subtopic map (numbered so the four mocks split coverage)

Mock *k* makes subtopics with number ≡ *k* (mod 4) its **primary** focus (e.g. mock 1 → .1, .5, .9; mock 2 → .2, .6, .10 …). A mock may touch other subtopics only from a clearly different angle.

**D1 Agent Architecture and Design**
1. ReAct loop (thought/action/observation), when it fails (loops, runaway cost)
2. Plan-and-Execute / ReWOO (planner–worker–solver, fewer LLM calls, no observation-conditioned replanning)
3. Reflexion / self-critique / evaluator-optimizer loops
4. Router agents and intent routing vs single generalist agent
5. Multi-agent supervisor/hierarchical topology
6. Swarm / peer-to-peer handoffs, shared blackboard
7. Sequential vs parallel executors, fan-out/fan-in, DAG workflows vs autonomous agents
8. Agent state machines & graph orchestration (LangGraph nodes/edges/checkpoints, cycles)
9. MCP (client/server, tools/resources/prompts, transports) vs A2A (agent cards, tasks) — which solves what
10. Tool schema design: granularity, idempotency, side-effect classification
11. Single-agent vs multi-agent trade-offs: latency, cost, error compounding, context isolation
12. Event-driven / long-running agents, async jobs, durable execution

**D2 Agent Development**
1. Function calling mechanics: JSON schema, required fields, enums, `tool_choice`
2. Structured output / guided (constrained) decoding — JSON schema, regex, grammar (NIM guided_json)
3. Parallel tool calls and result merging, tool-call IDs
4. Error handling: retries with exponential backoff + jitter, idempotency keys, circuit breakers, fallback models
5. Prompt engineering for agents: system prompts, few-shot tool examples, tool descriptions as prompts
6. NeMo Agent Toolkit: YAML config (`llms`, `embedders`, `functions`, `function_groups`, `workflow`), `_type` agents, `nat run/serve/eval/validate`, registering custom functions
7. Framework interop: LangChain/LangGraph, LlamaIndex, CrewAI with NeMo Agent Toolkit (framework-agnostic wrappers)
8. Sandboxed code execution, least-privilege tool credentials
9. Context-window management inside the loop: truncation, summarization, tool-output compaction
10. Streaming, timeouts, cancellation, max-iterations and budget guards
11. Tool-result validation and hallucinated tool/argument detection
12. Converting OpenAPI specs / existing APIs into tools; MCP server wrapping

**D3 Evaluation and Tuning**
1. Trajectory evaluation vs final-answer evaluation; tool-call accuracy
2. LLM-as-a-judge: bias (position, verbosity, self-preference), rubric design, pairwise vs pointwise, calibration with human labels
3. RAG metrics: faithfulness/groundedness, answer relevance, context precision/recall (RAGAS-style)
4. Retrieval metrics: recall@k, MRR, nDCG — which to use when
5. Benchmarks: GAIA, SWE-bench, AgentBench, τ-bench, pass@k vs pass^k reliability
6. Golden sets, adversarial sets, regression suites, eval in CI
7. NeMo Agent Toolkit `nat eval` + profiler (token usage, latency per step, bottleneck identification)
8. Prompt tuning vs few-shot vs fine-tuning decision
9. PEFT: LoRA/QLoRA hyper-parameters (rank, alpha, target modules), catastrophic forgetting
10. Preference tuning: SFT → DPO / RLHF / RL with verifiable rewards; NeMo Customizer
11. Latency/cost/quality trade-off tuning (temperature, max tokens, model size, reasoning budget)
12. A/B tests, online metrics, statistical significance on small eval sets

**D4 Deployment and Scaling**
1. NIM container deployment: NGC API key, model cache, OpenAI-compatible endpoint, health/readiness probes
2. Kubernetes: NIM Operator / Helm, GPU requests, HPA on custom metrics (queue depth, KV-cache util, TTFT) vs CPU
3. Inference metrics: TTFT, ITL/TPOT, throughput, concurrency, p95/p99 — what each exposes
4. Batching: continuous/in-flight batching, KV cache, paged attention, prefix caching
5. Quantization: FP8, INT8/INT4 weight-only, NVFP4 — accuracy vs memory trade-offs
6. Speculative decoding, tensor/pipeline parallelism — when they help
7. Stateless agent services with externalized state (Redis/DB), session affinity
8. Multi-model routing: small model for simple steps, large for hard; model cascades
9. Rate limiting, backpressure, queueing for bursty agent traffic
10. Blue/green, canary, shadow rollouts for agents and prompts; versioning prompts/tools/models together
11. Cost modeling: tokens per task × steps, GPU sizing, self-host vs API
12. Edge / air-gapped / on-prem deployment constraints

**D5 Cognition, Planning, and Memory**
1. Chain-of-Thought vs Tree-of-Thoughts vs Graph-of-Thoughts — when each pays off
2. Self-consistency and majority voting; test-time compute scaling
3. Reasoning models (thinking budgets, reasoning on/off toggles) vs standard models in agents
4. Task decomposition, HTN-style planning, replanning triggers
5. Short-term (working/context) memory vs long-term memory
6. Episodic vs semantic vs procedural memory — mapping to storage
7. Memory write policies: what to store, summarization, importance scoring, decay/forgetting, dedupe
8. Memory retrieval: recency × relevance × importance scoring; conflict resolution when memories disagree
9. Multi-user memory isolation, PII in memory
10. Reflection and learning from failures (Reflexion memory)
11. Planning under uncertainty: ask-clarify vs act, confidence thresholds
12. LLMCompiler / DAG planning for parallel tool execution

**D6 Knowledge Integration and Data Handling**
1. Chunking: fixed vs recursive vs semantic vs structure-aware (tables, headings), overlap
2. Embedding models: asymmetric query/passage embeddings, dimension, domain fit; NeMo Retriever embedding NIMs
3. Rerankers (cross-encoder) — two-stage retrieval, latency trade-off; NeMo Retriever reranking NIM
4. Hybrid search: BM25 + dense, Reciprocal Rank Fusion
5. Vector indexes: HNSW vs IVF vs flat; GPU-accelerated (cuVS / CAGRA) indexing
6. Metadata filtering, access control / document-level permissions in retrieval
7. Multimodal ingestion: PDFs, tables, charts, images (NeMo Retriever extraction / NV-Ingest)
8. Agentic RAG: query rewriting, multi-hop, retrieval as a tool, self-RAG / corrective RAG
9. GraphRAG / knowledge graphs vs vector RAG
10. Structured data: text-to-SQL agents, schema grounding, read-only guards
11. Freshness: incremental re-indexing, stale embeddings after model change, deletes
12. Data quality: dedupe, PII redaction before indexing, provenance/citations

**D7 NVIDIA Platform Implementation**
1. NIM for LLMs: profiles (TensorRT-LLM vs vLLM backends), auto-selected optimized profile per GPU, `NIM_MODEL_PROFILE`
2. NeMo Agent Toolkit role (framework-agnostic orchestration + profiling + eval), MCP/A2A support
3. NeMo Guardrails integration points and NemoGuard NIMs (content safety, topic control, jailbreak detect)
4. NeMo Retriever (extraction, embedding, reranking NIMs) and the RAG Blueprint
5. NVIDIA Blueprints (AI-Q research assistant, AI virtual assistant, video search & summarization) — what they are for
6. NeMo Customizer / Evaluator / microservices for fine-tuning and evaluation
7. Triton Inference Server & TensorRT-LLM — relationship to NIM
8. Riva ASR/TTS for voice agents
9. Nemotron model family choice (reasoning on/off, size tiers) and build.nvidia.com API catalog
10. NVIDIA AI Enterprise support/licensing, NGC catalog
11. GPU selection & MIG partitioning for multi-model serving
12. cuDF/RAPIDS or cuVS acceleration in data pipelines

**D8 Run, Monitor, and Maintain**
1. Tracing agent runs: OpenTelemetry spans per LLM/tool call, trace IDs across agents
2. Key production metrics: task success, tool error rate, steps per task, tokens per task, cost, latency
3. Drift: input/topic drift, model version drift, retrieval corpus drift; detection
4. Incident response: kill switch, feature flags, rollback of prompt/model/tool versions
5. Logging with PII redaction; retention
6. Alerting on SLOs; distinguishing infra vs model failures
7. Feedback loops: user thumbs, escalations into eval set (eval debt)
8. Dependency failures: upstream API changes breaking tools, schema drift
9. Runaway loops / cost anomalies detection
10. Root-cause analysis from traces (wrong tool, bad retrieval, bad plan)
11. Scheduled regression evals after model upgrades
12. Capacity monitoring: GPU util, KV-cache pressure, queue depth

**D9 Safety, Ethics, and Compliance**
1. NeMo Guardrails rail types: input, output, dialog, retrieval, execution rails; Colang flows; config.yml
2. Prompt injection vs indirect prompt injection (via retrieved docs/tool outputs) defenses
3. Jailbreak detection, content safety classifiers
4. Least privilege, scoped credentials, allow-lists for tools, confirmation for destructive actions
5. PII handling, data minimization, GDPR (right to erasure incl. memory & vector stores)
6. EU AI Act risk tiers, transparency obligations; audit logs
7. Bias/fairness evaluation, red-teaming (e.g. garak) for agents
8. Hallucination mitigation & grounding with citations
9. Data exfiltration via tools (markdown image links, URLs), output sanitization
10. Supply-chain risk: third-party MCP servers/tools, tool poisoning
11. Secure multi-tenant isolation
12. Responsible disclosure/model cards/documentation

**D10 Human-AI Interaction and Oversight**
1. HITL approval gates for irreversible/high-impact actions (interrupts, resume from checkpoint)
2. Human-on-the-loop vs in-the-loop vs out-of-the-loop — choosing by risk
3. Escalation/handoff to human agents with context summary
4. Explainability: showing plans, tool calls, citations; progress transparency
5. Confidence communication and over-trust / automation bias mitigation
6. Feedback capture UX and using it for improvement
7. Clarifying questions vs assumptions UX
8. Interruptibility, undo, and user override
9. Accessibility and multimodal (voice) interaction design
10. Approval fatigue — risk-tiered approvals, batching
11. Audit trail for human decisions
12. Setting user expectations of agent capabilities/limits

## Question authoring rules (hard mode)

- **Style:** ≥ 80% scenario-based (a team/company, a constraint, a symptom). Mirror the real exam: 4 options (A–D), one best answer, or *multiple response* with exactly "(Choose two.)" or "(Choose three.)" and 5 options (A–E).
- **Mix per mock:** 52–56 single-answer, 9–13 multiple-response. 3–5 stems with NOT / EXCEPT / LEAST (capitalized).
- **Hard means:** every distractor is plausible and technically true in some other context; the discriminator is a specific constraint in the stem (latency SLO, irreversibility, cost, data residency, observation-dependence …). No "all of the above", no joke options, no length tell (correct answer is not systematically the longest).
- **Answer balance:** across single-answer questions, A/B/C/D each 20–30%.
- **Balanced knowledge:** exactly 250 general and 250 NVIDIA implementation questions in the bank; exactly 130 of each across four mocks. Mock 1/4 have 32 NVIDIA and 33 general; Mock 2/3 have 33 NVIDIA and 32 general. Allow domain variation: D7 is NVIDIA-focused; architecture, planning/memory, and oversight lean general. `focus: foundation` means general agent engineering, not easy or introductory. Count by the component capability, interface, configuration, or integration boundary being tested, never by a product-name prefix. This ratio is a preparation choice, not an official exam statistic.
- **Objective mapping:** every item records `objective: N.N` from the official study guide, independently of its local `subtopic: DN.N`. All official objectives must be represented across the complete collection. Keep source and classification rationale in `question-coverage.json`.
- **NVIDIA grounding:** use real product names accurately (NIM, NeMo Agent Toolkit `nat`, NeMo Guardrails, NemoGuard NIMs, NeMo Retriever, NeMo Customizer/Evaluator, TensorRT-LLM, Triton, Riva, cuVS, Nemotron, build.nvidia.com, NGC, Blueprints). Do **not** invent flags, env vars, or version numbers you are not sure of. If unsure of an exact name, test the concept instead.
- **Explanation:** say *why the correct answer wins given the constraint*, then one line per distractor saying why it loses here.

## Markdown format (parsed by `webapp/scripts/build-content.mjs` — follow exactly)

```markdown
---
id: mock-01
title: "Mock Exam 1"
theme: "short description of scenario flavour"
---

### Q1
- domain: D1
- subtopic: D1.5
- objective: 1.5
- focus: foundation
- type: single            # or: multi
- difficulty: hard        # hard | very-hard
- answer: B               # multi: comma-separated, e.g. A, D

A retail company ... Which design BEST ...?

A. option text
B. option text
C. option text
D. option text

#### Explanation
Why B wins ...

- **A:** why wrong here
- **C:** ...
- **D:** ...
```

Questions are numbered Q1..Q65 and **shuffled by domain** (not grouped), like the real exam.
