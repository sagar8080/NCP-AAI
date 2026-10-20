---
id: mock-04
title: "Mock Exam 4"
theme: "Final boss: telecom network operations, public sector and air-gapped environments, legal/compliance research, media"
---

### Q1
- domain: D1
- subtopic: D1.4
- objective: 1.5
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

A telecom NOC assistant is built with the NeMo Agent Toolkit `router_agent`, with three branches: an alarm-lookup agent (read-only), a configuration-change agent (writes, behind approval), and a ticketing agent. Log analysis shows about 30% of requests are compound, for example "Why is cell site DAL-114 degraded? If it's the last config push, roll it back and open a ticket." These compound requests get routed to one branch and come back half-answered. Which change BEST fixes this without giving up the benefits of routing for the other 70%?

A. Raise `max_router_retries` so the router gets more attempts to choose the branch that covers the whole request.
B. Add a planner/supervisor agent as a fourth branch that can call the three specialists in sequence, and route compound requests to it.
C. Replace the router with one ReAct agent that has every tool from all three specialists, so any request can be handled in a single loop.
D. Change the router so it fans every request out to all three branches in parallel and concatenates their responses, so each intent in a compound request is covered by the specialist that owns it.

#### Explanation
The NeMo Agent Toolkit router agent is single-pass. It picks exactly one branch per request and cannot combine branches or pass results between them. Compound requests where one step depends on another (diagnose, then decide on a rollback) need something that can plan across specialists. Adding a supervisor/planner as one more branch keeps the cheap, accurate one-hop routing for the 70% of simple requests and still handles the dependent multi-intent 30%.

NVIDIA implementation reference: [Toolkit agents and control flow](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** `max_router_retries` only applies when the router fails to return a valid branch name. It cannot make one branch cover several intents.
- **C:** One generalist with every tool gives up specialisation and context isolation, lowers tool-selection accuracy, and exposes write tools on every request, including read-only ones.
- **D:** Blind parallel fan-out would run the config-change branch speculatively on a write path. It also ignores the dependency: whether to roll back depends on what the diagnosis finds.

### Q2
- domain: D6
- subtopic: D6.6
- objective: 6.5
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

A shared NeMo Retriever deployment reranks passages from multiple tenants. The search service postpones ACL checks until after generation. Where must the authorization boundary move?

A. Only to the final displayed citation list
B. Only to a system prompt asking the NIM not to reveal secrets
C. Authorize passages before reranking and generation
D. Only to the relevance threshold

#### Explanation
Retriever NIMs do not substitute for application ACLs. The retrieval service must assemble an authorized candidate set before model stages consume it.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Restricted text has already crossed model-processing boundaries.
- **B:** Prompt instructions do not replace data-access enforcement.
- **D:** High relevance is not authorization.

### Q3
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A telecom provisioning agent calls an `activate_service` tool that wraps a non-idempotent POST to the OSS. When the OSS is under load, the call times out at 30 s even though the activation sometimes succeeded on the server. The team's retry policy (exponential backoff with jitter, three attempts) has created duplicate paid activations. What is the BEST fix?

A. Add more jitter to the backoff so retries from different agent instances do not collide on the OSS.
B. Put a circuit breaker in front of the tool so it stops calling the OSS when the error rate passes a threshold.
C. Have the tool generate a fresh UUID `Idempotency-Key` header on every attempt, so the OSS can trace each individual retry and reject malformed duplicates.
D. Derive one idempotency key per logical activation, persist it in agent state, reuse it on every retry, and check activation status after a timeout.

#### Explanation
The failure is an ambiguous outcome on a non-idempotent write: the call timed out but the activation may have happened. Backoff does not help with that. A stable idempotency key tied to the logical operation lets the server recognise a retry as the same request, and a status check after a timeout avoids blind re-execution.

- **A:** Jitter prevents thundering herds. It does nothing to stop a second activation.
- **B:** A circuit breaker limits calls during an outage but does not deduplicate a request that already succeeded.
- **C:** A new key per attempt defeats the purpose, because the server sees each retry as a new operation.

### Q4
- domain: D4
- subtopic: D4.9
- objective: 4.5
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

A Triton dynamic-batching configuration waits too long for preferred batches during low traffic. The latency SLO matters more than peak throughput. Which adjustment targets intentional waiting?

A. Reduce deliberate batching delay and benchmark sizes
B. Increase queue delay so larger batches are more likely
C. Change only the repository polling interval
D. Increase the agent’s tool-call budget

#### Explanation
The batcher’s queue-delay setting controls deliberate aggregation waits. Separate this from overload queues and model compute time.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **B:** This moves against the low-traffic latency objective.
- **C:** Repository management is not request scheduling.
- **D:** Workflow action limits do not reduce inference queue waiting.

### Q5
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A regulatory-compliance agent must find every clause across a regulation corpus that applies to a given product change. Each query has between 3 and 12 relevant clauses. The agent always reads all top-20 retrieved chunks before it reasons, and missing any applicable clause is a compliance failure. Which retrieval metric should be the PRIMARY gate for choosing between embedding models?

A. MRR, because it rewards putting the first applicable clause as high as possible.
B. Recall@20, because the harm comes from applicable clauses missing from the 20 chunks the agent reads.
C. nDCG@5, because graded relevance with a position discount best reflects answer quality.
D. Precision@20, because irrelevant chunks in the context window distract the reasoning model.

#### Explanation
The costly error is omission: an applicable clause that never enters the context. The agent consumes all 20 chunks, so ordering inside the top 20 hardly matters. What matters is how many of the relevant clauses are in that set, which is exactly recall@20.

- **A:** MRR only looks at the first relevant hit. A model could score well while missing 8 of 12 applicable clauses.
- **C:** nDCG@5 focuses on the top 5, which the agent does not treat specially, and it does not measure coverage at depth 20.
- **D:** Precision matters secondarily for noise, but a noisy-yet-complete set is recoverable. A clean-but-incomplete set is a compliance failure.

### Q6
- domain: D5
- subtopic: D5.4
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An outage-remediation agent runs an HTN-style plan: diagnose → isolate faulty link → reroute traffic to backup → verify KPIs. The `reroute_traffic` tool returns success, but its observation shows the backup link is now at 92% utilization, and the next step is to reroute a second service onto that same link. Which replanning policy handles this BEST?

A. Replan only when a tool raises an error or returns a non-2xx status, which keeps planning cost predictable.
B. Replan from scratch after every executed step, so each later decision always uses the freshest network state and topology and never relies on stale assumptions.
C. Give each step preconditions and expected effects. Replan whenever an observation breaks a precondition of a remaining step, even if the tool call succeeded.
D. Keep the original plan and add a retry with backoff to the second reroute step in case the link congests.

#### Explanation
The tool succeeded, but the world changed: the backup link no longer has the headroom that the next step assumes. Checking preconditions and effects catches this semantic failure and triggers replanning only when it is needed. That balances adaptivity against planning cost.

- **A:** Error-only triggers miss exactly this case: a successful call whose outcome invalidates the rest of the plan.
- **B:** Replanning after every step multiplies LLM calls and latency, and it can make the plan thrash. It is adaptive but wasteful.
- **D:** Retrying a step whose precondition is false would push more traffic onto a nearly saturated link.

### Q7
- domain: D1
- subtopic: D1.8
- objective: 1.6
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: A, C

A LangGraph workflow for network configuration changes includes a node that calls `interrupt()` to wait for an engineer's approval. The approval can take hours, and the pods running the graph are regularly rescheduled during that time. After a restart, the team needs the run to continue exactly at the approval point. Which TWO are required? (Choose two.)

A. Compile the graph with a durable checkpointer (for example, a Postgres-backed saver) instead of an in-memory saver.
B. Raise the graph's `recursion_limit` so the paused run is not treated as a runaway loop while it waits.
C. Resume by invoking the graph with the same `thread_id` in its config and passing the approval as a resume value (for example, `Command(resume=...)`).
D. Keep the in-memory saver and turn on sticky sessions so the engineer's approval reaches the same pod that paused the run.
E. On restart, re-run the graph from `START`, passing in the saved message history so the nodes re-execute up to the approval point.

#### Explanation
An interrupt persists the graph state at the pause point through the checkpointer. Continuing after a process restart needs two things. The checkpoint must live in durable storage (A). The run must be resumed on the same thread, with the human's input supplied as the resume value (C).

- **B:** `recursion_limit` caps the number of super-steps. A paused run is not consuming steps, so the limit is irrelevant.
- **D:** In-memory state is lost when the pod is rescheduled, and sticky sessions cannot bring it back.
- **E:** Re-running from `START` re-executes earlier nodes, including any side effects. It is not a resume.

### Q8
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A law firm has run the NVIDIA RAG Blueprint for months with dense-only search over a Milvus collection. To improve exact-citation queries, they set the vector-store search type to `hybrid` and restart the services. Queries against the existing collection now fail to return hybrid results. What is the MOST likely cause and the fix?

A. Hybrid mode requires the NeMo Retriever reranking NIM to merge dense and sparse results. Without it the blueprint silently falls back to dense-only search, so the reranker must be deployed.
B. The embedding NIM must be redeployed with a larger embedding dimension so the vectors can also carry sparse keyword weights.
C. Hybrid search depends on LLM query rewriting to produce keyword queries, so query rewriting must be enabled in the RAG server.
D. The existing collection was created for dense search and has no sparse (keyword) representation. A new collection must be created and the documents re-ingested with hybrid enabled.

#### Explanation
Hybrid search needs sparse/full-text representations built at ingestion time alongside the dense vectors. The RAG Blueprint documentation says that collections created with the dense search type do not work after switching to hybrid, and that documents must be re-ingested into a new collection. This matches the general principle that a change to the index representation needs a re-index.

NVIDIA implementation reference: [NVIDIA RAG deployment architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** The reranker is an optional second stage and is independent of hybrid retrieval.
- **B:** The dense embedding dimension has nothing to do with sparse keyword matching.
- **C:** Query rewriting is a separate, optional feature. The lexical side of hybrid search uses the user query directly.

### Q9
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit code_execution result contains printed text, but the application needs an approved file artifact. Which design fits the function boundary without giving the agent host access?

A. A scoped artifact-export interface
B. Assume the NIM can read the sandbox filesystem from the filename in stdout
C. Mount the entire host home directory writable to bypass transfer code
D. Serialize all sandbox environment variables alongside the result

#### Explanation
The built-in execution return path is not a general host-file bridge. Artifacts require an explicit scoped transfer contract.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/functions/code-execution.html).

- **B:** A filename does not grant the model file access.
- **C:** This unnecessarily expands the execution boundary.
- **D:** This can disclose secrets and does not define a safe artifact interface.

### Q10
- domain: D8
- subtopic: D8.8
- objective: 8.2
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

A Toolkit MCP function group exposes a renamed vendor tool, but the agent’s configured tool list still refers to its old alias. What should be compared first?

A. Only NIM model-profile compatibility
B. Discovered tool names versus configured references
C. Only Kubernetes CPU limits
D. Only the user-facing button label

#### Explanation
MCP metadata overrides affect the callable interface. Configuration references must match the exposed names.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html).

- **A:** The model is not responsible for missing local function wiring.
- **C:** Resources do not resolve alias mismatches.
- **D:** The relevant contract is the model/runtime tool registry.

### Q11
- domain: D9
- subtopic: D9.3
- objective: 9.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Guardrails deployment calls a NemoGuard safety NIM. During an outage the application continues because the integration’s configured failure policy permits it. What should be evaluated before release?

A. Only the safety model’s accuracy on reachable requests
B. Only the generator’s output length
C. Test dependency-failure behavior and explicit fallback policy
D. Only a larger retry count without a deadline

#### Explanation
Model-based rails depend on services and defined failure semantics. Verify the chosen integration rather than assuming every guard automatically fails closed.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Accuracy does not cover dependency outages.
- **B:** Length limits do not define checker failure handling.
- **D:** Unbounded retries can replace unsafe continuation with indefinite unavailability.

### Q12
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

A defense agency prepared a NIM for LLMs on an internet-connected staging host with H100 GPUs, running `download-to-cache` with the profile that was auto-selected there. The cache was carried across the air gap to a cluster of L40S GPUs. On startup, the NIM reports that no compatible profile is available. Which action would NOT help resolve this?

A. On the connected side, use `list-model-profiles` to find a profile that is compatible with L40S, and download that profile to the cache.
B. Include a hardware-agnostic profile (for example, a vLLM-based or generic profile) in the transferred cache as a fallback.
C. When starting the air-gapped container, set `NIM_MODEL_PROFILE` to the ID of the L40S-compatible profile that was transferred.
D. Pass `NGC_API_KEY` to the air-gapped container so the NIM can fetch the missing profile from NGC on its first start.

#### Explanation
NIM profiles are specific to the GPU and backend. An optimized TensorRT-LLM engine built for H100 cannot run on L40S. The fix is to stage a compatible profile, or a generic fallback, while still connected, and then select it explicitly in the air-gapped environment. NVIDIA's air-gap guidance says `NGC_API_KEY` is only for the connected download phase and must not be set in the air-gapped phase. With no egress, it cannot fetch anything anyway.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Helps. It finds and stages the right engine for the target hardware.
- **B:** Helps. A hardware-agnostic profile gives a working fallback when no optimized engine exists.
- **C:** Helps. It pins the NIM to the profile that is actually in the cache.

### Q13
- domain: D6
- subtopic: D6.12
- objective: 6.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A state records office is indexing 20 years of public-records correspondence for a RAG assistant that answers freedom-of-information (FOI) staff questions. Citizens' names, addresses and national IDs appear throughout. The office must honour deletion requests and every answer must cite its source. Which TWO ingestion practices are MOST appropriate? (Choose two.)

A. Index the raw text, then use an output guardrail to mask PII in generated answers.
B. Detect and redact or pseudonymize PII in chunk text before embedding and indexing, keeping any re-identification mapping in a separate access-controlled store.
C. Embed the raw text for best recall, then redact PII only in the stored chunk text shown to users, keeping the original embeddings.
D. Strip all metadata from chunks to minimize the personal data held in the vector store.
E. Store the source document ID, page/section, version hash and ingestion timestamp as metadata on every chunk.

#### Explanation
Redacting before embedding (B) keeps PII out of every downstream copy: the vector store, retrieved context, tool calls and logs. Provenance metadata (E) supports citations and makes targeted deletion or re-indexing possible when a source document has to be removed.

- **A:** The PII still sits in the index and flows into prompts, traces and tools. Masking at output time is too late.
- **C:** Embeddings are derived from the raw text and can leak information. Redacting only the display text leaves PII encoded in the index.
- **D:** Data minimization does not mean dropping provenance. Without source metadata, citations and targeted deletion are impossible.

### Q14
- domain: D1
- subtopic: D1.5
- objective: 1.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A supervisor built in Toolkit invokes a parallel executor. One noncritical branch may fail, and the supervisor must receive successful results plus the failure. Which configuration and consumer behavior fit?

A. return_error_on_exception with explicit error handling
B. Disable return_error_on_exception and assume partial results are always returned
C. Enable return_error_on_exception and treat every block as verified evidence
D. Increase NIM retries so the failed external branch is automatically committed

#### Explanation
Toolkit’s parallel executor can surface branch errors as output blocks. The consumer must preserve their failure status rather than synthesize them as evidence.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **B:** A raised branch error can abort the composition.
- **C:** Error text must not be mistaken for a successful tool result.
- **D:** Provider retries do not implement external tool recovery.

### Q15
- domain: D3
- subtopic: D3.8
- objective: 3.4
- type: single
- difficulty: very-hard
- focus: foundation
- answer: A

A national archive runs an agent on-premises that classifies incoming records into one of 140 retention-schedule categories as a tool step. The site is air-gapped with a single 8B model on the available GPUs, and the per-call latency budget allows about 1,500 input tokens. Covering all categories reliably with few-shot examples would take about 8,000 tokens. The archive has 25,000 historically labeled records, and the schedule has been stable for six years. Which approach is MOST appropriate?

A. Fine-tune the 8B model with parameter-efficient fine-tuning (for example, LoRA) on the labeled records, then check it against a held-out test set before deploying.
B. Keep prompting, and fit as many few-shot examples as possible into the 1,500-token budget, rotating which categories they cover.
C. Rewrite the system prompt with detailed definitions of all 140 categories and decision rules, and use no examples.
D. Switch to a 70B model with zero-shot prompting, because larger models need fewer examples to classify accurately.

#### Explanation
Every constraint points to fine-tuning. There is a large labeled set, the label space is stable, the token budget is too tight for in-context coverage, and the model size is fixed. PEFT moves the task knowledge into the weights at low training cost and keeps prompts short.

- **B:** Rotating partial examples leaves most of the 140 categories unrepresented on any given call, so accuracy suffers where it matters.
- **C:** Definitions of 140 categories alone would exceed the budget, and prose rules are weaker than learned mappings from 25k examples.
- **D:** The air-gapped site cannot run a 70B model on its available hardware, and zero-shot use still ignores 25k labels.

### Q16
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A telecom OSS exposes a 300-endpoint OpenAPI specification. The team wants to turn it into tools for a network-operations agent (and also publish them over MCP). Which TWO practices are MOST appropriate? (Choose two.)

A. Choose a small, task-oriented set of operations. Rewrite their names and descriptions for the LLM, and hide internal or rarely used parameters behind sensible defaults.
B. Generate one tool per endpoint automatically, so the agent can reach the full API surface without manual curation.
C. Put the full OpenAPI document in the system prompt and give the agent a generic `http_request` tool to build calls itself.
D. Classify operations by side effect (read-only vs mutating/destructive) and put mutating ones behind approval or on a separate, more tightly permissioned tool server.
E. Add `base_url` and `auth_header` as tool parameters so the agent can target different OSS environments as needed.

#### Explanation
An OpenAPI specification is an interface for developers, not for an LLM. Curating and rewriting a focused tool set (A) improves tool-selection accuracy and cuts prompt tokens. Classifying operations by side effect (D) lets you apply least privilege and human approval where actions are irreversible.

- **B:** Hundreds of near-duplicate tools degrade selection accuracy and inflate every prompt.
- **C:** A generic HTTP tool removes schema validation and per-operation controls, and the specification consumes context.
- **E:** Letting the model choose URLs and credentials invites SSRF, credential leakage and pointing the agent at production by mistake.

### Q17
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: very-hard
- focus: foundation
- answer: D

An enterprise-telecom account assistant keeps long-term memories about each customer. It retrieves them with a weighted score of relevance + recency + importance. In March a customer said, "Our primary data center is in Dallas" (importance 9). In August they said, "We've moved primary operations to Phoenix" (importance 6). Queries about failover planning still surface the Dallas memory first. What is the MOST robust fix?

A. Raise the recency weight in the retrieval score until the Phoenix memory outranks the Dallas memory for this customer.
B. Automatically delete long-term memories older than 90 days, so outdated facts cannot outrank recent ones.
C. Always retrieve both memories, and tell the LLM in the system prompt to prefer the newer one whenever two retrieved memories contradict each other about the same customer fact.
D. On write, detect that the new memory updates the same entity and attribute, and mark the Dallas memory as superseded (with a valid-until timestamp), keeping it as history.

#### Explanation
This is a knowledge-update conflict, not a ranking problem. Resolving it when the memory is written, by linking the new fact to the attribute it replaces and invalidating the old version, stops outdated facts from being served. Keeping the timestamped history supports audits and "where were you before?" questions.

- **A:** Tuning global weights to fix one conflict distorts ranking for every other memory and is fragile. A future high-importance stale fact would win again.
- **B:** Age-based deletion discards facts that are still valid and does not detect contradictions under 90 days old.
- **C:** Resolving the conflict in the LLM on every read is unreliable, since the stale Dallas memory ranks first and carries more importance. It also keeps spending context on a fact already known to be outdated.

### Q18
- domain: D10
- subtopic: D10.4
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: B

Attorneys using a legal research agent have started pasting its conclusions straight into briefs. A post-incident review found two cases the agent described as "controlling" that were actually distinguished on appeal. The firm wants the UI to support verification rather than blind trust, without slowing attorneys down too much. Which design BEST achieves this?

A. Show the model's full raw reasoning trace beside every answer, so attorneys can check step by step exactly how each conclusion was reached.
B. Show the plan and the searches run. Attach pinpoint citations that link each claim to its supporting passage, and flag claims with no retrieved support.
C. Show a model-reported confidence percentage next to each conclusion, and highlight anything below 80% in red.
D. Add a footer to every answer: "AI-generated content may contain errors; verify before use."

#### Explanation
Useful explainability is actionable and checkable. Linking each claim to a pinpoint citation lets an attorney verify it in seconds, and flagging unsupported claims shows where to look first. Showing the plan and searches reveals gaps in coverage.

- **A:** Raw reasoning traces are long, not guaranteed to reflect how the answer was actually produced, and hard to audit. They can increase over-trust.
- **C:** Self-reported model confidence is poorly calibrated. A red/green number invites automation bias.
- **D:** Generic disclaimers are quickly ignored and give nothing to verify against.

### Q19
- domain: D4
- subtopic: D4.8
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A supported NIM multi-LoRA deployment switches tenants through a Toolkit router. Responses look as if the base model is always used. Which request field and deployment state should be inspected?

A. Only the system prompt’s tenant display name
B. Only the shared API key’s expiry
C. Resolved request adapter ID and loaded PEFT artifacts
D. Only the model cache directory’s total size

#### Explanation
Verify the NIM adapter selection contract end to end. Bind tenant-to-adapter mapping from trusted policy and record the resolved selection.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **A:** Display text is not necessarily the serving adapter selector.
- **B:** Authentication success does not prove adapter selection.
- **D:** Cache size does not identify which adapter executed.

### Q20
- domain: D1
- subtopic: D1.7
- objective: 1.6
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

A Toolkit sequential executor runs validation, enrichment, and report generation. A validation failure should return a specific message and skip later steps. Which implementation uses the executor’s explicit exit contract?

A. SequentialExecutorExit from the validation function
B. Return ordinary text saying stop and expect the executor to infer it
C. Lower the NIM max_tokens to zero for later steps
D. Move all functions into a parallel executor

#### Explanation
SequentialExecutorExit provides explicit control flow for this executor. A natural-language stop message is only data unless the workflow treats it as a control signal.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **B:** Ordinary output does not necessarily terminate the sequence.
- **C:** Inference budget is not workflow termination.
- **D:** Later steps could run before validation completes.

### Q21
- domain: D7
- subtopic: D7.8
- objective: 7.5
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

A telecom field-technician voice assistant uses Riva ASR. It keeps mis-transcribing equipment terms ("OTDR", "eNodeB") and the site codes for each job (for example, "PHX-7Q2"), which change with every work order. The fix is needed this week, with no retraining and no server restarts during shifts. Which Riva ASR customization fits BEST?

A. Fine-tune the acoustic model on recordings of technicians saying the equipment terms and site codes.
B. Use word boosting, sending the equipment terms plus the current work order's site codes as the boosted-word list on each recognition request.
C. Fine-tune the n-gram language model on a corpus of past work orders and redeploy the ASR pipeline.
D. Add the terms and site codes to the custom pronunciation lexicon and reload it with the next server restart.

#### Explanation
Riva's word boosting is applied at runtime and specified on each request. That makes it the fastest fix and the only one that naturally handles vocabulary that changes per job, such as site codes.

NVIDIA implementation reference: [Riva speech services](https://docs.nvidia.com/deeplearning/riva/user-guide/docs/index.html).

- **A:** Acoustic model fine-tuning requires data collection, retraining and a rebuild. That is weeks, not days.
- **C:** Language model fine-tuning also needs retraining and a rebuild, and it cannot cover site codes invented for tomorrow's work orders.
- **D:** Lexicon changes take effect after a server restart and apply to every request. That breaks the no-restart constraint and cannot keep up with per-job codes.

### Q22
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A legal research agent uses an external case-law API (normally 2 s at p95). During a provider outage, every tool call retries 5 times with exponential backoff. Each agent run stalls for about 4 minutes, and worker threads pile up until the agent service itself stops responding. What is the BEST change?

A. Raise retries to 10 with a longer maximum backoff and a higher per-call timeout, so calls are far more likely to succeed eventually once the provider's outage clears.
B. Enlarge the worker thread pool, so stalled runs do not block new requests.
C. When the tool fails, switch the agent's LLM to a fallback model, since the primary model may be causing the malformed calls.
D. Add a circuit breaker on the case-law tool. While open, it fails fast with a structured "source unavailable" result, and half-open probes check for recovery.

#### Explanation
Once a dependency is clearly down, retries only add latency and use up resources. A circuit breaker turns a slow failure into a fast, typed one that the agent can reason about. Half-open probes restore service automatically when the provider comes back.

- **A:** More retries lengthen each stall and deepen the resource exhaustion.
- **B:** More threads just fill up with more blocked calls and move the saturation point without fixing it.
- **C:** The failing component is the external tool, not the LLM. Changing models does not help.

### Q23
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: C, E

A compliance team compares two prompt versions of a regulatory-research agent. They run the SAME 120 tasks through both versions. Version A succeeds on 94 tasks (78%) and version B on 101 (84%). Which TWO statements are correct? (Choose two.)

A. Version B is better, because a 6-point improvement on 120 tasks per arm exceeds the usual 5% significance threshold.
B. Running each version once at temperature 0 removes all variance, so the observed difference is exact and needs no statistical test.
C. Treated as independent proportions, the 6-point difference is not significant at α = 0.05 (z ≈ 1.2).
D. Running the same 120 tasks 10 times per version and treating the result as 1,200 independent samples per arm gives a valid, more powerful test.
E. Because both versions ran on the same tasks, a paired test on the discordant tasks (such as McNemar's) is the appropriate analysis.

#### Explanation
With pooled p ≈ 0.81, the standard error of the difference is √(0.81·0.19·2/120) ≈ 0.051. So z ≈ 0.06/0.051 ≈ 1.2 (p ≈ 0.24), which is not significant (C). Because the tasks are shared, the right test conditions on the tasks where the two versions disagree, as McNemar's test does (E). A paired test is usually more powerful, but it still needs enough discordant pairs.

- **A:** A 6-point difference is not significant here. Setting the difference against 5% confuses effect size with the significance level.
- **B:** Temperature 0 does not guarantee deterministic serving, and variation from which tasks were sampled remains regardless.
- **D:** Repeated runs of the same tasks are pseudo-replication. They are not independent samples and they understate the variance that comes from task sampling.

### Q24
- domain: D6
- subtopic: D6.8
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit agent uses an embedding NIM for retrieval and a generator NIM for answers. It also needs live order status. Which architecture adds the missing capability without pretending the model stores current orders?

A. An authenticated live-order Toolkit function
B. Re-download the generator’s model cache after each order update
C. Increase the embedding dimension until order status appears
D. Treat the reranker as an order database

#### Explanation
Toolkit functions connect authoritative external systems; NIMs provide model capabilities. Keep live-state access explicit.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **B:** Model artifacts are not a transactional order store.
- **C:** Representation size does not supply live records.
- **D:** A reranker scores supplied text, not authoritative business state.

### Q25
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

Two Toolkit runs report different scores under the same NIM alias. One report omits the actual image/profile and judge revision. Which conclusion is justified?

A. The unchanged alias proves all model artifacts were identical
B. The higher score proves the new deployment generalizes better
C. Recover serving/evaluator provenance before attribution
D. The report with more rows is automatically reproducible

#### Explanation
Toolkit experiment provenance should include the executed workflow, model/profile artifacts, dataset, and evaluators. A stable endpoint name is insufficient.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** Aliases may conceal upgrades.
- **B:** The compared configurations and grading may differ.
- **D:** Dataset size does not recover missing version identities.

### Q26
- domain: D1
- subtopic: D1.8
- objective: 1.6
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team wraps a checkpointed LangGraph agent in Toolkit for observability. It then removes the graph’s checkpointer because Toolkit has an LLM configuration. Why is resume now broken?

A. NIM stores checkpoints only when temperature is zero
B. Retain the graph’s persistence/checkpoint integration
C. A tracing exporter is automatically a writable LangGraph checkpointer
D. The wrapper requires removing all state from the graph

#### Explanation
Retain the framework’s state and persistence dependencies when wrapping it. Observe execution through Toolkit without confusing traces with durable resume state.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/existing-agents/langgraph.html).

- **A:** Sampling does not establish graph checkpoint storage.
- **C:** Trace export and execution persistence are distinct interfaces.
- **D:** Framework integration does not imply a stateless rewrite.

### Q27
- domain: D5
- subtopic: D5.12
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An agent platform team is deciding where to use LLMCompiler-style planning, where a planner emits a DAG of tool calls and independent tasks are dispatched in parallel. For which workload would this approach deliver the LEAST benefit?

A. Pulling 15-minute KPI series for 12 cell sites from separate element managers, then comparing them to find the outlier.
B. Searching statutes in five jurisdictions for data-retention requirements, then writing a comparison table.
C. Interactive fault isolation, where each diagnostic command is chosen from the output of the previous one.
D. For a news video, running transcription, on-screen text OCR and face-detection lookups, then combining the results into metadata.

#### Explanation
LLMCompiler reduces latency by running independent tasks in parallel from a plan made up front. In step-by-step fault isolation each action depends on the previous observation, so the DAG is essentially a chain and there is nothing to parallelize. An observation-driven loop such as ReAct fits better.

- **A:** Twelve independent fetches parallelize well, followed by a join.
- **B:** Five independent searches followed by a synthesis step form a classic fan-out/fan-in.
- **D:** Three independent media analyses parallelize well before the merge.

### Q28
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A security review of a public-sector agent's traces finds full bearer tokens in the logs. The `send_secure_message` tool schema has an `auth_token` parameter, and the LLM fills it from a token that the orchestration code placed in the conversation context. What is the BEST remediation?

A. Remove the credential from the schema and the context. Have the tool runtime inject a short-lived token, scoped to the user and the tool, from a secret manager when the call runs.
B. Keep the parameter, and add a trace-logging filter that detects and masks any string resembling a bearer token before spans or log lines are exported to the observability backend.
C. Keep the parameter, but change the orchestrator to use a token that never expires, so leaked tokens do not cause failed calls later.
D. Keep the parameter, and have the LLM encrypt the token with a key given in the system prompt before placing it in the tool arguments.

#### Explanation
Credentials should never pass through the LLM. Anything in the context can be echoed back, logged, or extracted by prompt injection. Injecting scoped, short-lived credentials at the tool layer when the call runs keeps secrets out of the model's view entirely.

- **B:** Masking in logs treats one symptom. The token is still in the context and exposed to injection and exfiltration.
- **C:** A token that never expires makes every leak permanent. That is the opposite of least privilege.
- **D:** A key in the system prompt is just another secret in the context, and the LLM is not a trustworthy crypto engine.

### Q29
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: B, E

A model server serving a legal research agent on one GPU shows many requests being preempted or queued at peak. KV-cache utilization sits near 100%, while compute utilization is moderate. Sessions carry long contexts because entire tool outputs are appended on every step. No GPUs can be added and the model cannot be changed. Which TWO actions will MOST increase effective concurrency? (Choose two.)

A. Disable continuous (in-flight) batching so each request gets the whole KV cache while it runs.
B. Compact tool outputs before appending them to the context and cap the maximum context and output tokens per request, which reduces KV memory per sequence.
C. Raise the maximum batch size well above the current KV capacity, so the scheduler admits more requests at once.
D. Add tensor parallelism to spread the KV cache across more GPU memory.
E. Use a lower-precision KV cache (for example, FP8 KV cache where the serving profile supports it), which roughly halves memory per cached token compared with FP16.

#### Explanation
Concurrency is limited by KV-cache memory, which scales with tokens per sequence × bytes per token. Cutting tokens per sequence (B) and cutting bytes per token (E) both let more sequences fit in the same memory, with only a modest accuracy trade-off for FP8 KV.

- **A:** Static processing lowers utilization and throughput, which makes queueing worse.
- **C:** Admitting more requests than the KV cache can hold only increases preemption and recomputation.
- **D:** Tensor parallelism needs additional GPUs, which the constraints rule out.

### Q30
- domain: D9
- subtopic: D9.8
- objective: 9.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Guardrails fact check passes a statement supported by a superseded policy. Which control targets the remaining problem?

A. Increase the same fact-check score threshold without providing current evidence
B. Use a toxicity rail as a currency check
C. Treat NIM readiness as proof current knowledge is loaded
D. Authoritative, current-source validation alongside grounding

#### Explanation
A grounding rail checks support by supplied evidence. Source currency needs its own data lifecycle and retrieval policy.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** The old evidence can still strongly support the outdated statement.
- **B:** Harmful-content classification does not establish policy dates.
- **C:** Readiness is not source freshness.

### Q31
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A telecom troubleshooting agent searches a runbook knowledge base. Each alarm type has exactly one correct runbook. The agent tries the retrieved runbooks in rank order, running each one's diagnostic steps (at a cost of minutes of engineer and network time) until one resolves the alarm. The team wants one number to compare retrievers. Which metric fits BEST?

A. Recall@50, because the correct runbook only needs to be somewhere in the candidate set.
B. nDCG@10 with graded labels, because it rewards ranking several partially relevant runbooks high.
C. MRR (mean reciprocal rank), because the cost grows with the position of the single correct runbook.
D. Precision@10, because it measures how many of the top 10 runbooks are relevant.

#### Explanation
There is one relevant item per query, and cost scales with how far down the list it sits. The reciprocal rank of the first (and only) relevant item captures exactly that.

- **A:** Recall@50 treats rank 1 and rank 49 the same, but rank 49 means 48 wasted procedures.
- **B:** Graded labels add labeling cost for nothing when there is a single correct item. nDCG then reduces to a log-discounted, cut-off-at-10 view of the same rank, which is less direct than MRR and gives no credit if the runbook sits at rank 11 or lower.
- **D:** With one relevant item, precision@10 is at most 0.1 and ignores where the item sits within the top 10.

### Q32
- domain: D1
- subtopic: D1.12
- objective: 1.8
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

A Toolkit API workflow runs longer than the gateway’s absolute response timeout. The team switches to token streaming, but requests still end at that timeout. Which Toolkit integration should replace the long connection?

A. Faster heartbeat chunks on the same connection
B. A larger NIM output budget
C. A router branch that retries the entire workflow after each disconnect
D. Asynchronous submission with explicit job lifecycle handling

#### Explanation
Asynchronous workflow APIs separate execution from request duration. Confirm the job state and resubmission contract rather than assuming streaming creates durability.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/launching-ui.html).

- **A:** Activity cannot defeat an absolute-duration gateway limit.
- **B:** This can lengthen execution without changing the connection contract.
- **C:** This risks duplicate work and leaves the transport limit unresolved.

### Q33
- domain: D6
- subtopic: D6.10
- objective: 6.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NIM can constrain generated SQL syntax, but the database account can update production tables. Which deployment requirement remains after guided generation succeeds?

A. No additional requirement because a grammar authorizes the operation
B. Independent database/tool execution restrictions
C. Only a lower temperature to discourage writes
D. Only a toxicity check on the SQL text

#### Explanation
Constrained NIM generation and database authorization have separate contracts. Enforce permitted operations at the executor and database.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html).

- **A:** Grammar validity is not permission.
- **C:** Sampling is not an access-control boundary.
- **D:** Content safety is not database privilege enforcement.

### Q34
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

A Toolkit MCP client should consume only three approved vendor tools and rename one for clarity. Which integration approach is most direct?

A. Expose every tool and rely only on a prompt to ignore unapproved ones
B. Modify the NIM profile to blacklist tool names
C. Function-group selection plus tool_overrides
D. Rename only the UI label while advertising the original ambiguous description

#### Explanation
Toolkit MCP integration can curate exposed tools and their metadata. Service-side permissions remain necessary even for the selected subset.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html).

- **A:** Prompt policy is weaker than restricting the callable set.
- **B:** Serving profiles do not control remote tool registration.
- **D:** Model-facing metadata remains unchanged.

### Q35
- domain: D7
- subtopic: D7.12
- objective: 7.5
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

The pipeline is evaluating NVIDIA RAPIDS/cuVS acceleration for its data or vector-search stage.

A media archive rebuilds a 400-million-vector frame-embedding index every night. Building an HNSW graph on its CPU fleet takes about 30 hours, which misses the nightly window. The search tier must stay on the existing CPU-only serving fleet for cost reasons, but GPUs are available for batch jobs. Which approach BEST meets both constraints?

A. Build a CAGRA graph index with cuVS on the batch GPUs, convert it to an HNSW-compatible index, and serve it from the CPU fleet.
B. Build and serve a GPU IVF-PQ index with cuVS, moving the search tier onto the GPU batch nodes.
C. Run the existing HNSW build under `cudf.pandas` so its DataFrame operations are accelerated on the GPU without code changes.
D. Replace HNSW with a flat (brute-force) index on the CPU fleet, which removes graph construction entirely.

#### Explanation
cuVS CAGRA builds graph indexes on GPU far faster than CPU HNSW construction. cuVS can convert a CAGRA graph into an HNSW-format index that CPU libraries can search. That delivers GPU build speed while keeping CPU serving.

NVIDIA implementation reference: [NVIDIA cuVS](https://github.com/rapidsai/cuvs).

- **B:** It moves serving onto GPUs, which violates the CPU-only serving constraint.
- **C:** `cudf.pandas` accelerates pandas DataFrame operations. It does not speed up building an ANN graph.
- **D:** Brute-force search over 400M vectors on CPUs is far too slow for interactive queries.

### Q36
- domain: D5
- subtopic: D5.4
- objective: 5.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A due-diligence agent must review 300 acquisition-target contracts for change-of-control clauses and produce a risk summary. Early prototypes either ran out of context or missed clauses that were in amendments referenced by the main contracts. Which TWO decomposition and replanning practices are MOST appropriate? (Choose two.)

A. Load all 300 contracts into one long-context call, so the model sees every cross-reference at once.
B. Break the work into one subtask per contract, each producing a fixed structured output (clause found, text, citation, risk level), and aggregate the results in a separate reduce step.
C. Replan the entire task after each contract is processed, so the plan always reflects everything learned so far.
D. Give each subtask explicit completion criteria. Trigger targeted replanning, such as adding a subtask to fetch a referenced amendment, only when a subtask fails its criteria or finds new scope.
E. Let each worker create further subtasks freely whenever it sees fit, with no depth or budget limit, to maximize coverage.

#### Explanation
A map-reduce split with structured outputs (B) keeps each context small and makes the aggregation reliable. Completion criteria with event-driven, targeted replanning (D) catches referenced amendments without paying to replan globally at every step.

- **A:** 300 contracts overflow the context or suffer lost-in-the-middle recall problems.
- **C:** Replanning everything 300 times is expensive and unstable. Most steps do not change the plan.
- **E:** Unbounded recursive spawning risks runaway cost and never terminating. Decomposition needs depth and budget guards.

### Q37
- domain: D10
- subtopic: D10.8
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A network-change agent carries out a 12-step approved change plan across core routers. At step 5 the operator watching the run realizes that the change targets the wrong VRF. Which interaction design BEST supports the operator?

A. A prominent Stop that halts at the next safe step boundary, shows applied and pending steps, and offers pre-defined compensating actions for the completed steps.
B. A Stop control that kills the agent process immediately, even in the middle of a command, guaranteeing that no further commands of any kind reach any router after the click.
C. A chat box where the operator can type "stop"; the agent reads it at the end of the current plan and rolls back if appropriate.
D. No mid-run control, because the plan was approved beforehand. The operator files a rollback request after the 12 steps finish.

#### Explanation
Interrupting safely means stopping at consistent points, showing clearly what has changed, and offering prepared undo (saga-style compensations). The human regains control quickly without leaving devices half-configured.

- **B:** Killing mid-command can leave a router with a partial configuration and unknown state. That is often worse than finishing the step.
- **C:** Checking only at the end of the plan means seven more wrong steps run first. A chat message is also not a reliable control signal.
- **D:** Prior approval does not remove the need to stop an action once it is known to be wrong.

### Q38
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

An air-gapped NIM environment receives a cache built only for a different GPU profile. The image starts but cannot load the intended engine offline. Which recovery respects the deployment constraint?

A. Pass an NGC key and assume downloads work without connectivity
B. Reuse the incompatible profile ID with a new alias
C. Stage compatible artifacts for the target GPU offline
D. Disable readiness and send production requests immediately

#### Explanation
Air-gap preparation includes the exact supported image/profile/artifact combination for the target hardware, not merely any cached model.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/deploy-air-gap.html).

- **A:** Credentials do not create network access.
- **B:** Renaming does not make the engine compatible.
- **D:** Routing cannot repair missing or incompatible model artifacts.

### Q39
- domain: D1
- subtopic: D1.7
- objective: 1.6
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

Three Toolkit parallel branches require different subsets of one request object. The team assumes the executor maps fields to branches automatically. Which correction fits the built-in input contract?

A. Rely on tool_list position to slice the JSON fields
B. Per-branch input projection and validation wrappers
C. Add independent NIM profiles named after each field
D. Let the final synthesizer repair invalid requests after execution

#### Explanation
The parallel executor sends the same input to branches. Explicit adapters are needed for branch-specific schemas.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** Position controls branch listing, not arbitrary field projection.
- **C:** Profiles do not project application input objects.
- **D:** Post-hoc synthesis cannot repair wrongly executed tool inputs.

### Q40
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: single
- difficulty: very-hard
- focus: foundation
- answer: A

A streaming service runs an online A/B test of two recommendation-explanation agents with a configured 50/50 traffic split. After a week, variant A logged 52,000 sessions and variant B logged 48,000. Variant B shows a significantly higher click-through rate. What should the team do NEXT?

A. Suspect a sample-ratio mismatch (χ² ≈ 160 for 52k/48k under 50/50), and debug assignment and logging, such as dropped B sessions, before trusting any metric.
B. Ship variant B. With 100,000 sessions the click-through difference is highly significant, and a small traffic imbalance does not bias a difference in rates.
C. Reweight variant B's sessions by 52/48 so both arms count equally in the estimate, then report the adjusted click-through lift together with its confidence interval.
D. Extend the test by another week so the traffic split converges back to 50/50 by the law of large numbers.

#### Explanation
With 100k sessions, a 4-point imbalance is about 12.6 standard errors away from 50/50. The chi-square statistic is (2000²/50000)·2 ≈ 160, so p is essentially 0. A sample-ratio mismatch means the populations differ in a biased way. For example, B's failures may never be logged, leaving only successful sessions and inflating click-through. Every metric is suspect until the cause is fixed.

- **B:** Statistical significance means nothing if the assignment or logging is biased.
- **C:** Reweighting the sample sizes cannot restore sessions that are selectively missing.
- **D:** A systematic bias does not average out. More data only makes the mismatch more certain.

### Q41
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An agent's HTTP tool layer has a generic retry policy that resends the identical request with exponential backoff and jitter. Which failure should NOT be handled by that policy?

A. A `429 Too Many Requests` response with a `Retry-After` header, from a rate-limited court-records API.
B. A `503 Service Unavailable` response from a load balancer on a GET to a regulations lookup service.
C. A `422 Unprocessable Entity` response saying the `filing_date` argument is not in the required format.
D. A connection timeout on a PUT that sets a circuit's administrative state to an absolute value (`state: down`).

#### Explanation
A 422 is a deterministic client error. Resending the same malformed arguments fails the same way every time. The right handling is to return the structured error to the agent, or a validation layer, so the arguments can be corrected.

- **A:** A 429 is transient by definition. Retrying after the `Retry-After` interval is correct.
- **B:** A 503 on an idempotent GET is a classic transient failure that retries handle well.
- **D:** A PUT that sets an absolute state is idempotent, so repeating it after an ambiguous timeout is safe.

### Q42
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

Users of a model-backed compliance agent on Kubernetes report multi-second stalls every weekday around 10:00. The dashboard shows average GPU utilization of 60% and node CPU of 35%. Which TWO signals would BEST confirm whether the model server is saturating? (Choose two.)

A. The model server's KV-cache usage and its count of waiting (queued) requests, at high time resolution.
B. Node CPU utilization for the model server pods, broken down by container.
C. Hourly averages of GPU utilization for the model server pods over the past month.
D. p95 TTFT compared with p95 inter-token latency. Rising TTFT with flat ITL points to queueing or prefill contention.
E. The number of model server replicas the Deployment is configured to run.

#### Explanation
LLM servers saturate on KV-cache capacity and scheduling long before average GPU utilization looks high. KV-cache usage and queue depth (A) show admission pressure directly. TTFT rising while ITL stays flat (D) is the typical sign of requests waiting to be scheduled or prefilled, as opposed to slow decoding.

- **B:** CPU is not the bottleneck for GPU inference here, as 35% shows.
- **C:** Hourly averages hide short bursts, and GPU utilization is a poor saturation signal for LLM serving.
- **E:** The configured replica count is not a measurement of saturation.

### Q43
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

A NIM reranker is healthy and returns reordered candidates, but an integration test shows the generator receives the original top five. What is the likely repair?

A. Scale the reranker to more replicas
B. Increase the generator’s reasoning budget
C. Replace the embedding model immediately
D. Apply returned ranks to candidate identities

#### Explanation
Validate the whole retrieval integration contract. Service success is insufficient when the client discards the service’s output.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Capacity does not fix an ignored ranking.
- **B:** More reasoning still receives the wrong context selection.
- **C:** The demonstrated defect is downstream result wiring.

### Q44
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: very-hard
- focus: foundation
- answer: B

A newsroom assistant ranks memories by score = recency + importance + relevance, with equal weights. Recency is an exponential decay in [0, 1], importance is an LLM-assigned integer from 1 to 10, and relevance is cosine similarity in [0, 1]. Journalists complain that "The editor-in-chief requires AP style" (importance 10) appears in almost every answer, including questions about travel expenses. What is the MOST likely cause and fix?

A. The recency decay is too slow, so old memories keep high scores. Increase the decay rate so older memories fade faster and stop appearing in unrelated answers.
B. Importance (1 to 10) dominates terms bounded in [0, 1]. Normalize every component to a common range before weighting, and add a minimum relevance score.
C. The embedding model is too weak to separate topics. Switch to a larger embedding model with more dimensions.
D. The memory store holds too few memories. Store more memories so competing candidates push the style memory down.

#### Explanation
Because the components are summed on different scales, importance alone contributes up to 10 while relevance contributes at most 1. A high-importance memory therefore wins regardless of the query. Normalizing the components, which is standard in Generative-Agents-style scoring, and adding a relevance floor restore query sensitivity.

- **A:** Faster decay would just as easily hurt good recent memories and does not fix the scale imbalance. The dominant term is importance.
- **C:** Better embeddings would only change the relevance term, which can never add more than 1.
- **D:** More memories do not change the fact that importance 10 outweighs any relevance difference.

### Q45
- domain: D1
- subtopic: D1.9
- objective: 1.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

A Toolkit workflow must be callable as an A2A agent, while its read functions must also be usable by an MCP client. Which serving design exposes the requested contracts?

A. Use only the NIM chat-completions endpoint for both
B. Publish an MCP resource containing an Agent Card and assume that implements A2A tasks
C. Separate A2A workflow and scoped MCP function interfaces
D. Expose every function through A2A and omit tool schemas

#### Explanation
Toolkit supports separate interfaces for agent delegation and tool access. Scope and secure each exposed capability independently.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** Inference alone provides neither the agent task lifecycle nor the function server contract.
- **B:** Descriptive content is not an A2A task endpoint.
- **D:** Agent delegation is not a substitute for MCP tool definitions.

### Q46
- domain: D4
- subtopic: D4.8
- objective: 4.5
- type: single
- difficulty: very-hard
- focus: foundation
- answer: B

A media company is costing a two-tier cascade. Per request, the small model costs 1 unit, a verifier call costs 0.5 units, and the large model costs 10 units. Every request goes through the small model and the verifier, and escalated requests also go to the large model. The large-model-only baseline costs 10 units per request. At what escalation rate does the cascade stop saving money?

A. 80%
B. 85%
C. 90%
D. 95%

#### Explanation
Cascade cost = 1 + 0.5 + r·10. Setting this equal to 10 gives r = 8.5/10 = 0.85. At an escalation rate above 85%, the cascade costs more than always calling the large model, and escalated requests also pay extra latency.

- **A:** At 80% the cascade costs 9.5 units, which is still cheaper than 10.
- **C:** 90% ignores the verifier cost (1 + 0.9·10 = 10).
- **D:** At 95% the cascade costs 11 units, well past the break-even point.

### Q47
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, B, D

A legal e-discovery agent writes and runs Python against spreadsheets that clients upload. The spreadsheets are privileged and confidential, and several client firms share the platform. Which THREE sandbox controls are MOST important? (Choose three.)

A. Block all network egress from the execution sandbox by default.
B. Give each session or tenant its own ephemeral sandbox that is destroyed afterwards, with no filesystem shared across tenants.
C. Add a system-prompt rule telling the model never to import `os`, `socket` or `subprocess` in generated code.
D. Enforce CPU, memory, wall-clock and output-size limits on every execution.
E. Screen generated code with a regex blocklist for strings such as `requests` and `urllib` before running it.

#### Explanation
LLM-generated code must be treated as hostile. Blocking egress (A) stops exfiltration of privileged data. Per-tenant ephemeral sandboxes (B) prevent data from leaking between firms. Resource limits (D) contain runaway or malicious code (infinite loops, fork bombs, huge outputs).

- **C:** Prompt rules are not enforcement. Prompt injection hidden in a spreadsheet cell can override them.
- **E:** String blocklists are easy to bypass through obfuscation, `importlib` or `getattr` tricks. They are not a security boundary.

### Q48
- domain: D3
- subtopic: D3.8
- objective: 3.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A media company's 8B-model agent picks the wrong tool 15% of the time among 25 tools. A review shows several descriptions are one-liners that overlap, for example `search_assets`, `find_media` and `lookup_clip`, and none of them say when not to use the tool. The team has two weeks and an eval set of 300 labeled requests. What should they do FIRST?

A. LoRA fine-tune the 8B model on 500 synthetic tool-selection examples generated by a larger teacher model, then redeploy it with the same 25 tool definitions.
B. Switch the agent to a 70B model, which handles ambiguous tool sets better.
C. Run DPO on pairs of correct and incorrect tool choices taken from production traces.
D. Consolidate or rename overlapping tools, rewrite descriptions to say when and when not to use each, add a few selection examples, and re-measure on the eval set.

#### Explanation
The root cause is ambiguous tool interfaces, which is a prompt and interface problem. Rewriting descriptions and consolidating overlapping tools is the cheapest, fastest intervention, and the eval set measures the effect. Consider fine-tuning only if a gap remains.

- **A:** Fine-tuning on ambiguous tool definitions teaches the model to work around a bad interface, and it has to be redone whenever the tools change.
- **B:** A bigger model raises serving cost permanently and still faces the same ambiguous choices.
- **C:** Preference tuning costs even more and is premature before the interface is fixed.

### Q49
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A finance ministry starts from the NVIDIA RAG Blueprint to answer questions over scanned budget books. Text-only ingestion misses table headers, units, and chart legends. Which change should precede model-size upgrades?

A. Use a larger generator NIM on the same incomplete text index
B. Configure a compatible document/multimodal extraction and retrieval path, preserve page/table provenance and units, and evaluate numerical questions on the extracted evidence
C. Increase the reranker top_n until every chunk enters the prompt
D. Treat the Blueprint's successful startup as sufficient evidence of budget-answer correctness

#### Explanation
The extraction contract controls what the downstream NVIDIA services can know. Validate table structure, units, and citations against source pages before tuning answer generation. A multimodal path must be supported by the selected embedding, reranking, and generation components.

NVIDIA implementation reference: [NVIDIA RAG Blueprint](https://github.com/NVIDIA-AI-Blueprints/rag).

- **A:** Model size does not restore omitted source evidence reliably.
- **C:** More incomplete fragments create cost without repairing representation.
- **D:** Integration success does not validate the ministry's document modality or task.

### Q50
- domain: D9
- subtopic: D9.11
- objective: 9.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A client can choose another tenant’s Guardrails configuration ID on a shared service. The selected configuration loads successfully. What is the required fix?

A. Authorize configuration selection server-side
B. Accept any valid configuration ID because parsing succeeded
C. Rely on the generator to infer the correct tenant policy from the prompt
D. Only audit the chosen ID after responding

#### Explanation
Policy configuration selection is a protected operation. Enforce the binding server-side, alongside data and tool authorization.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **B:** Validity does not imply permission.
- **C:** Policy selection is an application authorization responsibility.
- **D:** Post-hoc auditing does not prevent the policy bypass.

### Q51
- domain: D6
- subtopic: D6.12
- objective: 6.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Retriever pipeline drops document-version metadata after reranking. The generator cites a title but cannot identify which policy edition was used. What should the client preserve?

A. Only the reranker score
B. Only the embedding vector
C. Preserve candidate source/version/location metadata
D. Only the NIM model version

#### Explanation
The model stages do not eliminate the need for explicit evidence identity. Carry the selected source metadata through each client-side transformation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Relevance does not identify the policy edition.
- **B:** Vectors are not an inspectable provenance record.
- **D:** Model provenance and source-document provenance are different.

### Q52
- domain: D1
- subtopic: D1.12
- objective: 1.8
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: B, C

A benefits agency runs a long-running eligibility workflow on a durable-execution engine that replays workflow history after a worker crash. The workflow includes LLM calls (assessing documents) and side effects (issuing determination letters, making payments). Which TWO properties are REQUIRED for correct recovery? (Choose two.)

A. Call the LLM directly inside the deterministic workflow function, so replay regenerates the same assessment each time.
B. Record the results of LLM calls as completed activities in the workflow history (or checkpoint), so replay reuses them instead of calling the model again.
C. Make side-effecting activities idempotent, or deduplicate them with stable business keys, because an activity may run more than once around a crash.
D. Keep workflow state in the worker's process memory for speed, and rebuild it from application logs after a crash.
E. After a crash, restart the whole workflow from the beginning, so every step runs again with fresh data.

#### Explanation
Durable execution relies on deterministic replay. Non-deterministic work such as LLM calls must run as recorded activities whose results replay without calling the model again (B). Because delivery is at-least-once, side effects must be idempotent so a retry does not send two letters or two payments (C).

- **A:** LLM output is non-deterministic. Calling it inside workflow code breaks replay determinism.
- **D:** Process memory is lost in the crash. Rebuilding from logs is unreliable and defeats the purpose of durable execution.
- **E:** A full restart repeats side effects and throws away completed work.

### Q53
- domain: D5
- subtopic: D5.12
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A telecom team's ReWOO agent plans 20 site-health checks up front, then a worker runs them one after another, so latency equals the sum of all tool latencies. They want to keep planning up front but cut wall-clock time, and to recover when a check reveals something the plan did not expect. What does moving to an LLMCompiler-style design add?

A. The planner emits a dependency DAG. Tasks are dispatched as soon as their dependencies resolve, so independent checks run in parallel, and a joiner decides to finish or replan.
B. It removes the up-front planner entirely. The LLM chooses each next check after seeing the previous result, and this tighter interleaving of reasoning and action shortens overall latency.
C. It guarantees fewer total tokens than ReWOO on every task, because the tool results are never shown to an LLM.
D. It runs the same sequential plan but caches tool results, so a repeated check returns instantly.

#### Explanation
LLMCompiler adds dependency-aware parallel dispatch to plan-up-front execution, which cuts latency to roughly the critical path. Its joiner (a replanning step) lets it react to unexpected results, which ReWOO's single fixed plan cannot do.

- **B:** This describes ReAct-style interleaving, which is sequential and usually slower for 20 independent checks.
- **C:** The joiner and any replanning do read tool results, so there is no guaranteed token saving over ReWOO.
- **D:** Caching does not create parallelism, and results for distinct sites are not repeats.

### Q54
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: single
- difficulty: very-hard
- focus: foundation
- answer: B

A team turns a court docket REST API into an agent tool. The `GET /filings` endpoint returns up to 5,000 filings per call with 40 fields each. In testing, one call fills most of the context window and the agent loses track of the task. What is the BEST way to design the tool?

A. Return the full response, and rely on the model's 128k context window to hold all 5,000 filings.
B. Add filter parameters (case, date range, filing type) and server-side pagination with a small default page size. Return only task-relevant fields, a total count and a cursor.
C. Silently truncate the JSON response to the first 4,000 characters before returning it to the agent.
D. Return the full response, then make a second LLM call to summarize it before the agent sees it, so the agent only ever reasons over a compact digest of all 5,000 filings.

#### Explanation
Tools wrapped from APIs should return compact, task-shaped results. Filters and pagination push selection to the server. A projected field set cuts tokens. The count and cursor tell the agent that more exists and how to get it.

- **A:** Even when it fits, a huge result wastes cost and latency and hurts attention and reasoning.
- **C:** Silent truncation hides the fact that data is missing and can produce invalid JSON, so the agent confidently reasons over partial results.
- **D:** A summarization pass adds cost and latency on every call, can drop the specific filing needed, and still fetches 5,000 records.

### Q55
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A telecom chatbot backend used static batching: requests were grouped, and each batch ran until its longest generation finished. Agent traffic mixes 20-token tool-call outputs with 800-token explanations, and p95 latency for the short calls was poor. After moving to a model server with in-flight (continuous) batching, p95 for short calls dropped sharply. What mainly explains the improvement?

A. In-flight batching reduces the arithmetic needed per generated token, so every request decodes faster.
B. In-flight batching caches shared prompt prefixes across requests, removing redundant prefill work.
C. In-flight batching processes one request at a time, so short requests never share the GPU with long ones.
D. Scheduling happens at each decoding iteration. Finished sequences leave the batch at once and new requests join, so short requests no longer wait for long ones in their batch.

#### Explanation
The penalty of static batching is head-of-line blocking: a 20-token request stays in the batch until the 800-token one finishes. Continuous batching admits and retires sequences at each iteration, which removes that wait and also raises GPU utilization.

- **A:** The compute per token is unchanged. The gain comes from scheduling.
- **B:** That describes prefix caching (KV-cache reuse), a separate feature.
- **C:** Processing one request at a time is the opposite of batching and would destroy throughput.

### Q56
- domain: D10
- subtopic: D10.12
- objective: 10.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A city's citizen-services agent can answer questions about benefits eligibility and office hours, but it cannot submit applications or appeals. Support logs show many citizens believe they have "filed an appeal with the assistant" and miss real deadlines. What is the BEST fix?

A. Add a clause to the terms of service stating that the assistant cannot file appeals or applications.
B. Train the agent to refuse any message that mentions appeals, so it never takes part in appeal conversations and therefore cannot give anyone the impression that it has filed one for them.
C. State capabilities and limits up front. When a request goes beyond them, say explicitly that nothing was filed, and give the correct channel, the deadline and a handoff option.
D. Increase the agent's warmth and empathy so citizens feel supported while they wait on their appeals.

#### Explanation
Expectations must be set where the misunderstanding happens: at the start and at the moment a request goes out of scope. Saying clearly "I have not filed anything", plus the right channel and deadline, prevents the harm.

- **A:** Citizens do not read terms of service at the point of need, so it does not change the misunderstanding.
- **B:** Blanket refusal withholds useful appeal information and still does not correct the belief that something was filed.
- **D:** More empathy without clarity makes the false belief worse.

### Q57
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A legal-tech team is choosing offline metrics for its case-law retriever. Which statement about retrieval metrics is NOT correct?

A. nDCG@k supports graded relevance labels and discounts gains logarithmically by rank position.
B. Recall@k needs the full set of relevant documents for each query to be known or estimated, which is costly for large legal corpora.
C. Increasing k can never lower recall@k, but it can lower precision@k.
D. MRR rewards a retriever for placing several relevant documents near the top, which makes it well suited to multi-document research queries.

#### Explanation
MRR only looks at the rank of the first relevant document. Everything after the first hit is ignored, so it does not reward multiple relevant results and is a poor fit for multi-document research. That makes D the incorrect statement.

- **A:** Correct. nDCG uses graded gains with a logarithmic position discount.
- **B:** Correct. Recall's denominator is the full relevant set, which is expensive to label exhaustively.
- **C:** Correct. Recall@k never decreases as k grows, while precision@k can fall as less relevant items are added.

### Q58
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

The monitoring team scrapes /v1/models from a NIM version whose metrics endpoint is /v1/metrics. It wants queue and active cache information. Which fix is appropriate?

A. Convert the number of listed models into queue length
B. Use readiness as a numeric cache-utilization estimate
C. Increase only the scrape frequency on the inventory endpoint
D. The documented metrics endpoint and release-specific units

#### Explanation
Serving APIs are distinct contracts. Version-aware endpoint and unit checks are necessary for usable dashboards and autoscaling.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **A:** Model inventory is not request demand.
- **B:** Readiness is not occupancy.
- **C:** More frequent wrong data remains wrong data.

### Q59
- domain: D6
- subtopic: D6.8
- objective: 6.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, E

A broadcaster's archive-search agent gets queries like "that interview where the transport minister walked out, sometime last spring". Documents carry metadata such as air date, programme and people who appear. Plain embedding search on the raw query returns scattered results. Which TWO agentic retrieval techniques would help MOST? (Choose two.)

A. Increase chunk overlap in the transcript index, so each walk-out moment appears in more chunks.
B. Drop all metadata filters, so the dense retriever searches the whole archive for maximum recall.
C. Rewrite the query using the current date: resolve "last spring" into an explicit air-date range, extract entities (the role → the minister's name), and apply these as metadata filters along with a focused keyword/semantic query.
D. Use only the user's raw query embedding, so the agent does not change what the user meant.
E. After retrieving, have the agent check whether the results match the described event. If they don't, reformulate the query (for example, with alternate phrasings such as "storms out" or "ends interview") and search again.

#### Explanation
Resolving relative times and roles into concrete filters and entities (C) turns a vague request into a precise, filterable query. A self-check-and-reformulate loop (E) recovers when the first formulation misses, which is the core of agentic, corrective retrieval.

- **A:** Chunk overlap does not address the vague time reference or the missing entity names.
- **B:** Throwing away metadata discards the most precise signal available, the air date.
- **D:** The raw query is exactly what is failing. Rewriting preserves intent while making it retrievable.

### Q60
- domain: D1
- subtopic: D1.11
- objective: 1.8
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

A Toolkit deployment integrates existing agents from different frameworks. A team proposes giving all functions the same raw provider configuration object as their model client. Which change is needed?

A. Assume all frameworks accept the configuration object because the endpoint is OpenAI-compatible
B. Supported framework-specific clients from the builder
C. Use a single framework name as the NIM served-model alias
D. Serialize the client object into the prompt

#### Explanation
Toolkit’s integration layer mediates provider definitions and framework clients. Use the declared supported wrappers rather than relying on object interchangeability.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** Wire protocol compatibility does not make Python client objects interchangeable.
- **C:** Model naming does not adapt client types.
- **D:** Prompt content cannot provide a runtime client interface.

### Q61
- domain: D7
- subtopic: D7.8
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A telecom IVR voice agent is built with Riva ASR → a NIM-hosted LLM → Riva TTS. Callers complain about long silences before the agent answers and say they cannot interrupt it. Each stage is individually within budget. Which pipeline change BEST addresses both complaints?

A. Switch ASR to offline (batch) recognition of the whole utterance for higher accuracy, then send the transcript to the LLM.
B. Wait for the complete LLM response, then synthesize it as a single TTS request, so intonation and prosody sound natural and consistent across the whole paragraph instead of choppy sentence by sentence.
C. Use streaming ASR with interim results and endpointing. Stream LLM tokens into TTS in sentence-sized chunks so audio starts early, and detect caller speech during playback to support barge-in.
D. Replace the LLM with a larger model, so fewer clarification turns are needed and total call time is shorter.

#### Explanation
Silence comes from running the stages one after another in full. Streaming at every stage overlaps them: endpointing detects when the caller finishes, sentence-level TTS starts on the first LLM sentence, and the agent starts talking within a fraction of total generation time. Listening while speaking enables barge-in.

NVIDIA implementation reference: [Riva speech services](https://docs.nvidia.com/deeplearning/riva/user-guide/docs/index.html).

- **A:** Offline recognition waits for the whole utterance and adds latency.
- **B:** Waiting for the full response puts all of the LLM's generation time into the silence.
- **D:** A bigger model generates more slowly per turn and does nothing for barge-in.

### Q62
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

Toolkit experiment files duplicate a long baseline and drift when a shared tool changes. Each experiment must remain a reviewed configuration file. Which config feature fits?

A. Derived configurations with a shared base
B. Independent full copies with the same comments
C. One shell script that mutates the baseline in place
D. A NIM alias for each YAML filename

#### Explanation
Toolkit supports base configuration composition. Keep overrides explicit and resolve/store the configuration used for each evaluation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/workflow-configuration.html).

- **B:** Copies continue to drift.
- **C:** That weakens the requested file-level provenance and repeatability.
- **D:** Serving aliases do not implement configuration inheritance.

### Q63
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: very-hard
- focus: foundation
- answer: D

A law firm's matter assistant retrieves two long-term memories about the same client. Memory 1 says "fiscal year ends June 30", taken from the signed engagement letter in 2025. Memory 2 says "fiscal year ends December 31", from a paralegal's chat remark in 2026. The agent is about to calculate a regulatory filing deadline from the fiscal year-end. What should the memory layer do?

A. Use Memory 2, because the most recently written memory always reflects the current state of the world, and older memories should be treated as stale by default whenever they conflict.
B. Use Memory 1, because the memory with the higher importance score should always win a conflict.
C. Use whichever memory gives the earlier filing deadline, since filing early is the conservative choice and can never cause a missed regulatory deadline.
D. Weigh the provenance and source authority of each memory. Because the deadline is high-stakes, show both memories and their sources to the user and ask for confirmation.

#### Explanation
Conflicting memories should be resolved with metadata about where each came from: a signed document versus an informal remark, and when each was recorded. When the result feeds a high-stakes calculation, the safe behaviour is to show the conflict with both sources and get confirmation rather than silently choosing one.

- **A:** Recency is only one signal. An informal chat remark may simply be wrong, and legal deadlines should not rest on it without checking.
- **B:** Importance scores measure salience, not truth or authority.
- **C:** "Choose the earlier" is a guess that can still be wrong, and it hides the underlying conflict.

### Q64
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, C

A government agency is deploying NIM microservices with the NIM Operator on an air-gapped Kubernetes cluster that has no route to NGC or the internet. Which TWO steps are REQUIRED? (Choose two.)

A. Mirror the NIM container images (and operator images) into an internal registry reachable from the cluster, and configure image pull secrets for that registry.
B. Create an NGC API key secret in the cluster, so the NIM Operator can download model weights when a NIMService starts.
C. Pre-stage the model artifacts for the target GPU profiles, downloaded on a connected system and transferred in, on persistent storage (for example, a PVC backing the model cache) that the NIM services mount.
D. Point the agents at build.nvidia.com hosted endpoints as a fallback for any model that fails to load locally.
E. Uninstall the NVIDIA GPU Operator, since its driver components need internet access to function.

#### Explanation
In an air gap, nothing can be pulled at runtime. Both the container images (A) and the model weights and engines (C) have to be brought in ahead of time and served from internal infrastructure.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** With no route to NGC, a key cannot download anything, and NVIDIA's air-gap guidance says not to rely on NGC credentials in the air-gapped phase.
- **D:** Hosted endpoints are unreachable from an air-gapped cluster.
- **E:** The GPU Operator is still needed to manage drivers and device plugins. Its images can be mirrored too.

### Q65
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: single
- difficulty: very-hard
- focus: foundation
- answer: B

A compliance-research team has a 60-case golden set. Over two weeks they try 15 prompt variants, evaluate each on the same 60 cases, and ship the best one, which scored 8 points above baseline. Two weeks after launch, online quality is no better than baseline. What is the MOST likely explanation, and how should the process change?

A. The online traffic distribution drifted after launch. Retrain the embedding model on recent queries.
B. Picking the best of 15 noisy scores on a small reused set inflates the gain through selection and multiple comparisons. Confirm on a held-out test set used once, and grow the development set.
C. The golden set is too hard. Replace the hardest cases with easier ones so offline scores better match online behaviour.
D. The LLM judge favoured longer answers. Switch the judge to pairwise comparison with position swapping, and re-score all 15 variants on the same 60 cases so the true winner can be identified reliably.

#### Explanation
Picking the best of many variants on a small, reused evaluation set overfits that set. The maximum of 15 noisy scores is biased upward even if no variant is truly better. A separate held-out test set used only for final confirmation, plus a larger development set, gives an unbiased estimate.

- **A:** Two weeks is short for drift, and the pattern (a large offline gain, then nothing online) is the classic signature of selection overfitting.
- **C:** Making the eval easier removes its ability to discriminate and does not remove the selection bias.
- **D:** Judge bias may exist, but re-scoring on the same 60 cases keeps the multiple-comparison problem.

