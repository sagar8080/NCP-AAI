---
id: mock-01
title: "Mock Exam 1"
theme: "Financial services, banking operations, enterprise IT helpdesk and insurance claims agents"
---

### Q1
- domain: D1
- subtopic: D1.5
- objective: 1.5
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A retail bank is building a customer-servicing assistant from three existing specialist agents: KYC verification, card operations, and fraud review. Compliance requires that (1) every customer request passes through a single policy-enforcement and audit point, (2) specialist agents never call each other directly, and (3) the customer always interacts with one consistent "voice". Which architecture BEST satisfies these constraints?

A. A peer-to-peer swarm in which each specialist can hand the conversation off to whichever peer it judges best suited
B. A hierarchical supervisor agent that routes sub-tasks to the specialists, collects their results, and composes the reply
C. A shared blackboard to which all three specialists read and write, with the first agent to claim a task answering the customer
D. A single generalist agent that is given the union of all three specialists' tools and system prompts

#### Explanation
A supervisor (hierarchical) topology gives exactly one control point: every request enters the supervisor, which enforces policy, logs the delegation, invokes workers, and synthesizes a single response. Workers only talk to the supervisor, satisfying the "no direct calls" and "one voice" constraints.

- **A:** Swarm handoffs let peers transfer control to each other directly, violating constraint (2) and distributing control rather than centralizing it.
- **C:** A blackboard decouples agents but has no single enforcement point, and "first to claim answers" means different agents speak to the customer.
- **D:** A generalist removes the specialists altogether and bloats context with every tool and prompt; it does not reuse the existing agents and makes per-domain audit harder.

### Q2
- domain: D2
- subtopic: D2.1
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A tool-capable NIM streams two tool calls. Arguments arrive in fragments, interleaved between call indices. One function has a financial side effect. Which client contract is correct?

A. Execute each fragment as soon as it parses as any JSON
B. Concatenate both calls’ fragments into one argument string
C. Assemble and validate complete calls per index/ID
D. Treat finish_reason as proof both business functions committed

#### Explanation
The NIM streaming tool-call interface requires client-side assembly and attribution. Execute only complete validated proposals and return matching tool results.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html).

- **A:** A partial object may omit later constraints or values.
- **B:** This destroys call/result association.
- **D:** Inference completion is not business execution.

### Q3
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

An LLM NIM deployment is explicitly configured to store downloaded model artifacts at `/opt/nim/.cache`. Pods lose that directory on rescheduling and re-download the same assets for 20 minutes. The image and selected profile are unchanged. Which deployment change targets the observed cold-start cost?

A. Provide a persistent compatible model cache at the configured path with correct access permissions, while retaining model readiness gating
B. Increase only the application HTTP timeout and keep the ephemeral cache
C. Use NIM prefix caching as a replacement for the model-artifact volume
D. Configure the Kubernetes Service to route traffic immediately after process startup

#### Explanation
The path is an explicit deployment setting in this scenario, not a universal default for all NIM versions. Persistent model assets reduce repeated download work; they do not remove model loading/warm-up time or the need for readiness checks.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** Requests may wait longer, but every restart still repeats the download.
- **C:** Prefix caching concerns inference attention state, not downloaded model assets.
- **D:** Routing early does not make the model ready and can expose startup failures.

### Q4
- domain: D6
- subtopic: D6.2
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Retriever asymmetric embedding model yields poor recall after a client refactor. Stored chunks still use passage mode, but searches now use passage mode too. Which request contract should be restored?

A. Re-embed both sides in an arbitrary common mode without evaluation
B. Raise only the generator NIM output budget
C. Tune reranking only over the unchanged weak candidate set
D. Restore the documented query/passage roles

#### Explanation
Correct the embedding role mismatch at its source. Then evaluate retrieval and downstream results to confirm the change.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** The model’s trained asymmetric contract matters.
- **B:** Generation cannot retrieve omitted candidates.
- **C:** Reranking cannot recover relevant documents never retrieved.

### Q5
- domain: D3
- subtopic: D3.2
- objective: 3.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit judge evaluator references an LLM config that points to the candidate model. A separate calibrated judge NIM is now available. Which change isolates grading from the candidate deployment?

A. Change only the candidate workflow’s model and leave the judge reference shared
B. A separately versioned judge LLM reference
C. Run the NIM readiness endpoint twice
D. Use the candidate’s self-reported confidence as the only judge

#### Explanation
Toolkit’s named model dependencies allow candidate and judge configurations to be separated. Freeze the rubric and judge while comparing candidates.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Candidate upgrades would still change the grader.
- **C:** Repeated health checks are not independent grading.
- **D:** Self-confidence is not independent calibrated evidence.

### Q6
- domain: D5
- subtopic: D5.1
- objective: 5.2
- type: single
- difficulty: very-hard
- focus: foundation
- answer: C

A treasury team wants an offline agent that proposes a loan-restructuring schedule for distressed commercial borrowers. Early choices (for example, extending tenor first) constrain which later options are feasible, many partial plans hit dead ends only several steps in, and each partial plan can be scored by a deterministic covenant checker. Latency of several minutes per case is acceptable. Which reasoning strategy is MOST appropriate?

A. Single-pass Chain-of-Thought with a detailed step-by-step prompt
B. Self-consistency: sample ten complete chains of thought at a high temperature and adopt the schedule that appears most often across the samples
C. Tree-of-Thoughts: expand multiple partial plans, score them with the covenant checker, prune poor branches and backtrack from dead ends
D. A ReAct loop that executes each restructuring step against the core banking system and observes the result

#### Explanation
The discriminators are dead ends that appear mid-plan, an available evaluator for partial states, and a generous latency budget. Tree-of-Thoughts explicitly explores branches, evaluates intermediate states, prunes, and backtracks, which is exactly what this search problem needs.

- **A:** One linear chain cannot recover once an early choice leads to a dead end.
- **B:** Self-consistency votes over complete independent chains; it never evaluates or prunes partial plans, and majority voting over schedules (not a single discrete answer) is poorly defined.
- **D:** Executing steps against a live system to "observe" the outcome causes real side effects for what is a planning/search task.

### Q7
- domain: D1
- subtopic: D1.9
- objective: 1.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A bank wants to (1) expose its internal `get_fx_rates` and `lookup_account` APIs so that agents built in several frameworks can call them as tools, and (2) let its onboarding agent delegate long-running "commercial insurance quote" requests to a partner insurer's agent, which runs its own LLM and tools that the bank cannot see. Which combination of protocols BEST fits?

A. MCP servers for the internal APIs; A2A for delegating to the partner's agent
B. A2A for the internal APIs; MCP for delegating to the partner's agent
C. MCP for both, exposing the partner's agent as a single MCP tool with a synchronous response
D. A2A for both, publishing an Agent Card for each internal API

#### Explanation
MCP standardizes how an agent (host/client) discovers and calls tools, resources, and prompts exposed by servers, which fits framework-agnostic access to internal APIs. A2A standardizes communication between independent, opaque agents, including capability discovery via Agent Cards and a task lifecycle for long-running work, which fits delegating to the partner's agent.

- **B:** This inverts the roles; plain APIs are tools, not autonomous agents, and MCP is not designed for peer-agent task delegation.
- **C:** Wrapping a long-running, opaque partner agent as a synchronous tool loses task state tracking, multi-turn input requests, and streaming updates.
- **D:** Agent Cards describe agents and their skills; modelling each simple API as an agent adds overhead without benefit.

### Q8
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit NIM LLM config inherits a small output-token limit. Long ReAct responses truncate even when input context is short. Which evidence and correction fit?

A. Raise only max_tool_calls
B. Add more conversation memory
C. Switch the MCP server transport
D. Check truncation and configure the LLM’s max_tokens

#### Explanation
Toolkit LLM output budgets and agent loop budgets are separate. Diagnose truncation at the provider boundary before changing orchestration.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/llms/index.html).

- **A:** This changes allowed invocations, not tokens in a completion.
- **B:** The stated failure is output truncation rather than missing input context.
- **C:** Tool transport does not determine generation allowance.

### Q9
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

Guardrails must mask identifiers before calling a remote safety NIM. Someone enables parallel input rails to lower latency. Which review finding is decisive?

A. Parallel execution always produces better safety scores
B. Only output rails need ordering
C. The safety check depends on sanitized input
D. A final-answer mask removes any earlier disclosure

#### Explanation
Preserve ordering where one rail transforms input consumed by another. Test the actual payload reaching the remote checker.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Speed does not establish ordering or policy coverage.
- **B:** Input transformations can also depend on earlier results.
- **D:** Later masking cannot undo a remote service call.

### Q10
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A bank must serve a 70B model through a compatible NIM profile on one A100 80 GB per replica. BF16 weights alone require roughly 140 GB. A supported quantized profile is available. What is the next defensible decision?

A. Deploy immediately because four-bit weight storage alone is below 80 GB
B. Validate that profile's hardware compatibility, total memory including KV cache/workspaces, and task/tool-call quality at target sequence lengths and concurrency
C. Use a BF16 profile and lower max_tokens until the 140 GB weights fit
D. Set tensor parallel size to two while allocating only one GPU

#### Explanation
Quantization can make weight storage feasible, but NIM profile support and runtime capacity still constrain deployment. Benchmark the actual agent workload, including long prompts and structured tool outputs, rather than relying on parameter-count arithmetic alone.

NVIDIA implementation reference: [NIM deployment](https://docs.nvidia.com/nim/large-language-models/latest/deployment/kubernetes-deployment/helm-k8s.html).

- **A:** Weight fit does not prove sufficient runtime memory or acceptable task quality.
- **C:** Reducing generated length does not shrink the BF16 model weights to 80 GB.
- **D:** The topology must match available devices; a configuration value does not create a second GPU.

### Q11
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A team validated an LLM NIM on an H100 cluster and hard-coded `NIM_MODEL_PROFILE` to the profile ID that was auto-selected there. They reuse the same manifest on a new L40S node pool, and the containers fail to start with a profile/hardware compatibility error. What is the BEST corrective action?

A. Run `list-model-profiles` on the L40S nodes, then set a compatible profile or unset `NIM_MODEL_PROFILE` for auto-selection
B. Keep the H100 profile ID and add `--shm-size` to give the container more shared memory
C. Rebuild the image with a newer NGC API key so the H100 TensorRT-LLM engine can be recompiled for the L40S when the container starts
D. Switch the Deployment to CPU-only nodes temporarily, because NIM profiles are only enforced on GPU nodes

#### Explanation
NIM profiles are validated combinations of backend, precision, and parallelism for particular GPU configurations. An optimized profile built for the H100 is not valid on the L40S. `list-model-profiles` shows which profiles are compatible with the detected hardware; leaving `NIM_MODEL_PROFILE` unset lets NIM rank and choose the best compatible one.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** Shared memory matters for multi-GPU communication; it does not make an incompatible engine run.
- **C:** The API key only authorizes downloads; it has nothing to do with engine compatibility.
- **D:** Running an LLM NIM on CPU is not the fix, and profiles still apply to GPU hardware.

### Q12
- domain: D1
- subtopic: D1.1
- objective: 1.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

An IT helpdesk ReAct agent uses a `search_kb` tool. When a query has no match, the tool returns an empty string. Traces show the agent then emits a nearly identical thought and calls `search_kb` with the same query again until it hits its tool-call limit, costing about 16 LLM calls per failed request. Which change BEST addresses the root cause while keeping the agent's ability to adapt to observations?

A. Replace the ReAct loop with a plan-and-execute agent that plans every search query up front and then executes the plan without re-planning
B. Set temperature to 0 so the agent's reasoning is more deterministic
C. Raise the tool-call limit so the agent has more chances to find an answer
D. Return an explicit observation (for example, "0 results for 'X'; try an error code") and detect repeated identical actions

#### Explanation
The loop happens because the observation carries no information. The model cannot distinguish "no results" from a glitch, so it retries. An explicit observation gives the next Thought something to reason about, and repeated-action detection is a cheap guard against degenerate loops. Both keep the ReAct loop's observation-conditioned behaviour.

- **A:** Plan-and-execute removes the ability to change course based on what each search returns, which is the property the stem says to keep.
- **B:** Temperature 0 makes the same empty observation produce the same action even more reliably, so it reinforces the loop.
- **C:** A higher limit raises the cost of every failed request without changing the behaviour.

### Q13
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

A NeMo Evaluator experiment must distinguish missed relevant documents from unsupported generation. Which pairing best isolates the stages?

A. Two generation-only evaluations with different temperatures
B. Retriever relevance evaluation plus RAG grounding evaluation
C. NIM readiness plus GPU utilization
D. A toxicity score plus model latency

#### Explanation
The NeMo evaluation interfaces distinguish retriever and RAG pipelines. Use stage-appropriate data so a downstream symptom is not attributed to the wrong component.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **A:** Both omit direct measurement of candidate retrieval.
- **C:** These measure availability and resources rather than the two quality stages.
- **D:** Neither establishes retrieval relevance or evidence support.

### Q14
- domain: D2
- subtopic: D2.5
- objective: 2.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Toolkit react_agent must preserve its default tool-format instructions while adopting a domain persona. The engineer wants a configuration-only change. Which field is designed for the added instructions?

A. A replacement system_prompt containing only the persona
B. The NIM served-model alias
C. additional_instructions
D. The MCP transport field

#### Explanation
Augmenting the built-in prompt is different from replacing it. Use the provided extension field and verify tool selection/parsing on representative cases.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** This can remove the required action-format instructions.
- **B:** Model identity is not agent prompt content.
- **D:** Transport selects a protocol path, not the persona.

### Q15
- domain: D3
- subtopic: D3.1
- objective: 3.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit workflow answers correctly after calling the wrong tools and leaking data into a later step. The current evaluator grades only the final response. Which Toolkit evaluation addition addresses the missing evidence?

A. A second final-answer similarity metric on the same response
B. Only a NIM throughput benchmark
C. Only a lower model temperature
D. Trajectory grading plus deterministic permission checks

#### Explanation
Toolkit can evaluate intermediate execution as well as outputs. Use a judge for qualitative trajectory assessment and deterministic checks for invariant violations.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** It still does not observe the bad tool path.
- **B:** Serving speed does not assess authorization.
- **C:** This is a behavior change, not a measurement of the missing failure class.

### Q16
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

A cuVS CAGRA deployment meets latency but misses rare-neighbor queries. The team claims GPU graph search must be exact. Which validation is appropriate?

A. Measure recall against exact ground truth
B. Accept the result because GPU execution implies exactness
C. Validate only the generator’s writing quality
D. Compare only index file checksums

#### Explanation
CAGRA trades search work and index structure against recall/latency. Test the relevant query slices rather than assuming algorithmic exactness.

NVIDIA implementation reference: [Official component documentation](https://docs.rapids.ai/api/cuvs/stable/).

- **B:** Approximate search remains approximate on GPUs.
- **C:** Fluent answers can hide retrieval misses.
- **D:** Artifact identity does not measure recall.

### Q17
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An enterprise IT helpdesk agent should remember, across sessions several weeks apart, each employee's laptop model, preferred contact channel, and previously resolved tickets. Within a session, it must track the current troubleshooting steps. Which memory design BEST fits?

A. Keep every past conversation in the context window by prepending the full history at each session start
B. Rely on the inference server's prefix/KV cache, keyed by user, so each employee's earlier sessions are already loaded when they return
C. Short-term context for in-session steps; a per-user long-term store for durable facts and ticket outcomes, retrieved when needed
D. Fine-tune the model weekly on all conversation transcripts so user facts are stored in the weights

#### Explanation
Short-term memory (the context window and working state) suits the current troubleshooting flow; durable facts that must survive weeks belong in an external long-term store scoped to the user and retrieved when relevant. This keeps context small and memories persistent and correctable.

- **A:** Prepending full histories grows without bound, costs tokens on every call, and eventually overflows the context.
- **B:** A prefix/KV cache is a performance optimization for repeated prompt prefixes; it is evicted under memory pressure and is not a semantic, queryable memory.
- **D:** Weights are the wrong place for per-user facts: training is slow and expensive, the facts are hard to update or delete, and users' data can leak across users.

### Q18
- domain: D1
- subtopic: D1.1
- objective: 1.2
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A bank's ReAct-style operations agent occasionally enters long Thought/Action/Observation cycles on ambiguous requests, and one run consumed more than 200k tokens. The team wants to bound runaway cost WITHOUT removing the agent's ability to choose its next action based on each observation. Which TWO controls should they add? (Choose two.)

A. A hard cap on iterations/tool calls that, when reached, ends with a best-effort answer or escalation instead of an error
B. Replace the loop with a ReWOO-style planner that emits every tool call before seeing any results
C. Double the model's context window so long runs are no longer truncated
D. A per-request token/cost budget guard that stops the loop and escalates to a human once the budget is exceeded
E. Raise the temperature to 1.0 so the agent is less likely to repeat the same action

#### Explanation
Iteration caps and token/cost budgets are the standard guards for ReAct loops. They bound the worst case while leaving the per-step, observation-conditioned decision-making intact. Ending gracefully (a best-effort answer or escalation) keeps the user experience acceptable.

- **B:** ReWOO plans all calls up front, which explicitly removes observation-conditioned action selection.
- **C:** A larger window lets runaway runs grow even larger; it raises the ceiling on cost instead of bounding it.
- **E:** Higher temperature adds randomness and can create new failures; it is not a cost bound.

### Q19
- domain: D2
- subtopic: D2.2
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A supported NIM backend accepts guided_json. The application passes it as an unsupported top-level OpenAI client argument and receives a client-side error before any request. What is the intended extension path?

A. Place the schema in the API key field
B. nvext via the OpenAI client’s extra_body
C. Rename the model to the JSON Schema’s title
D. Set response_format to json_object and assume it enforces every schema field

#### Explanation
NIM-specific request extensions use the documented transport envelope. Verify the deployed model/backend’s structured-generation support as well as the client call.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html).

- **A:** Authentication is not an output constraint interface.
- **C:** Model selection does not serialize generation constraints.
- **D:** JSON syntax mode is not equivalent to the requested schema constraint.

### Q20
- domain: D4
- subtopic: D4.9
- objective: 4.5
- type: single
- difficulty: hard
- focus: foundation
- answer: A

At month-end, traffic to a bank's reconciliation agent spikes 8×. Each agent task makes about eight LLM calls to a self-hosted model server pool. Under the spike, latency rises, client timeouts fire, and clients immediately retry, which makes the model server queue even longer until most requests fail. Which design BEST stabilizes the system?

A. Admission control at the entry point (per-tenant limits, a bounded queue, 429 with Retry-After) plus jittered exponential backoff
B. Increase client timeouts to 10 minutes so fewer requests time out and retry
C. Remove the retry limit so every task eventually completes
D. Configure the HPA for the model server pods to scale on CPU utilization, so that more replicas are added automatically as the burst arrives

#### Explanation
This is a retry storm caused by unbounded admission. Limiting work at the entry point, where one task fans out into about eight LLM calls, protects the model tier. Explicit 429/Retry-After backpressure with jittered exponential backoff prevents synchronized retries from amplifying the overload.

- **B:** Longer timeouts hold connections and queue slots longer; the queue still grows unbounded.
- **C:** Unlimited retries are the amplification mechanism.
- **D:** LLM serving is GPU-bound; CPU utilization is a poor scaling signal. Queue depth, KV-cache usage, or TTFT are better, and GPU scale-out is also too slow to absorb an instant burst.

### Q21
- domain: D10
- subtopic: D10.1
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A corporate-banking agent prepares outbound wire transfers. Transfers above USD 50,000 must be approved by a treasury officer, which can take several hours. The agent service runs as stateless pods that are regularly rescheduled. Which approval design is MOST appropriate?

A. Keep the agent's request thread blocked and poll an approvals table every 30 seconds, resuming the tool call as soon as approval is recorded
B. Have a second LLM review the transfer and proceed automatically if it agrees with the first
C. Execute the transfer immediately and route it to the treasury officer for review within 24 hours
D. Interrupt before `send_wire`, persist state in a durable checkpointer, notify the approver, and resume on the decision

#### Explanation
The action is irreversible and high-impact (it needs a pre-execution gate), and approval can take hours on infrastructure that restarts (the state must be durable). An interrupt-before-tool pattern with a persistent checkpoint, as in LangGraph interrupts, lets the run pause indefinitely and resume on any pod.

- **A:** A blocked thread in a stateless pod is lost when the pod is rescheduled, and it wastes resources for hours.
- **B:** An LLM reviewer is not the human approval that policy requires.
- **C:** Post-hoc review cannot undo a completed wire transfer.

### Q22
- domain: D3
- subtopic: D3.9
- objective: 3.4
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

A shared NIM base must evaluate eight compatible LoRA adapters. The team wants per-adapter results without eight complete base deployments. Which design fits?

A. Merge all adapters into one untracked checkpoint
B. Choose adapters by changing only the API authentication key
C. Multi-LoRA with explicit adapter selection and segmented results
D. Share a single response cache without adapter identity

#### Explanation
Supported multi-LoRA paths share base weights while preserving adapter selection. Record that selection in requests, caches, and evaluation provenance.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **A:** This no longer evaluates each adapter independently.
- **B:** Authentication does not by itself select the served adapter.
- **D:** Results can be mixed across different model behaviors.

### Q23
- domain: D6
- subtopic: D6.9
- objective: 6.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit research workflow needs both vector similarity and graph traversal. Which NVIDIA component can supply embeddings while leaving relationship traversal to its proper service?

A. Only the generator’s KV cache as the graph database
B. Retriever embeddings plus a separate graph-query tool
C. Only a reranking NIM without candidates
D. The NIM profile selector as a graph query language

#### Explanation
Use Retriever for embedding-related inference and a graph store/tool for explicit relationships. Orchestration can combine the resulting evidence.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Attention-state caching does not provide durable graph queries.
- **C:** Reranking is neither embedding generation nor graph traversal.
- **D:** Profile configuration does not query domain relationships.

### Q24
- domain: D1
- subtopic: D1.5
- objective: 1.5
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An insurer is replacing a single claims agent with a supervisor that coordinates four specialist sub-agents (coverage, fraud signals, repair estimate, payment). Which outcome is the LEAST likely benefit of this change?

A. Lower end-to-end latency per claim
B. Smaller, more focused context and prompts for each specialist
C. The ability to evaluate, version, and roll back each specialist independently
D. Narrower tool permissions per specialist, following least privilege

#### Explanation
A supervisor adds orchestration LLM calls (routing, delegation, aggregation) on top of the specialists' own calls, so end-to-end latency usually rises unless independent specialists are run in parallel, and even then the supervisor hops remain. The real benefits are modularity, context isolation, and scoped permissions.

- **B:** Context isolation per specialist is a primary benefit of hierarchical multi-agent designs.
- **C:** Independent specialists can be tested and versioned in isolation.
- **D:** Each specialist can be given only the tools it needs (for example, only the payment agent can pay).

### Q25
- domain: D2
- subtopic: D2.2
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NIM extractor needs one of four literal status strings. A JSON object would break an unchanged downstream parser. Which supported constraint is the closest fit?

A. guided_json with an object containing a status property
B. guided_regex matching any alphabetic word
C. tool_choice required with four tools
D. The supported guided_choice constraint

#### Explanation
Use the least broad supported constraint matching the required wire format. guided_choice restricts output membership without introducing an object wrapper.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html).

- **A:** That changes the output shape the parser requires.
- **B:** It permits values outside the four-state vocabulary.
- **C:** Tool invocation is a different response contract from a literal status.

### Q26
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: single
- difficulty: very-hard
- focus: foundation
- answer: A

A bank stores long-term agent memories for all customers in one vector collection. Each memory has a `user_id` metadata field, and the retrieval tool accepts a `user_id` argument that the LLM fills in. During a pen test, a crafted prompt caused the agent to retrieve another customer's memories. Which fix is MOST robust?

A. Derive the user scope from the authenticated session and enforce it as a mandatory server-side filter or per-user namespace
B. Add a system-prompt rule telling the agent never to query memories for a user other than the current one
C. Encrypt the embedding vectors at rest with a single service key
D. Add an output rail that blocks any response containing another customer's name, account number, or other identifiers from the memory store

#### Explanation
The vulnerability is that the tenant boundary depends on an LLM-controlled argument. The scope must come from the authenticated identity and be enforced by the retrieval layer (mandatory filter or a separate namespace), so no prompt can widen it.

- **B:** Prompt rules are advisory; the injection already shows they can be overridden.
- **C:** Encryption at rest protects against storage theft, not against authorized queries with the wrong scope.
- **D:** Output filtering on names is incomplete (account numbers, balances, and so on still leak), and the data was still accessed.

### Q27
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

An LLM NIM on Kubernetes needs about eight minutes to load the model after the container starts. Right after rollout, users see bursts of 503 errors, and some pods enter restart loops before they ever finish loading. Which probe configuration BEST fixes both symptoms?

A. A liveness probe on `/v1/health/ready` with a 10-second timeout, so pods that cannot serve are restarted quickly, and no startup probe
B. A readiness probe on `/v1/health/live` and no liveness probe
C. A startup probe covering load time, readiness on `/v1/health/ready`, and liveness on `/v1/health/live`
D. No probes; rely on the HPA to add pods when errors increase

#### Explanation
Readiness gates traffic until the model can actually serve (fixing the 503s). A startup probe gives the long model load time before liveness checks begin (fixing restart loops), and liveness then detects a hung server.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Using readiness semantics for liveness kills pods that are still loading, which causes the restart loops.
- **B:** The live endpoint reports that the process is up, not that the model is loaded, so traffic arrives too early.
- **D:** Without probes, traffic reaches pods that are not ready, and the HPA does not handle health.

### Q28
- domain: D7
- subtopic: D7.5
- objective: 7.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

An investment research team needs an extensible starting implementation that decomposes questions, gathers evidence, and produces a cited research report using NVIDIA services. It is considering the NVIDIA AI-Q research blueprint. Which adoption plan is appropriate?

A. Deploy its sample configuration unchanged because the blueprint guarantees correct investment conclusions
B. Use the blueprint as a reference workflow, connect approved data/tools, and validate citations, permissions, task quality, and serving capacity on the team's workload
C. Use only an LLM NIM endpoint and assume it supplies the blueprint's orchestration and data connectors
D. Treat the blueprint's example corpus as a licensed replacement for all internal research data

#### Explanation
A reference blueprint accelerates integration, but evidence collection, citations, permissions, and operational acceptance must be validated in the target environment. Distinguish NIM inference services from the orchestration and retrieval components that use them.

NVIDIA implementation reference: [AI-Q research blueprint](https://github.com/NVIDIA-AI-Blueprints/aiq).

- **A:** A blueprint is not a domain-specific correctness guarantee.
- **C:** A serving endpoint does not by itself implement the complete research workflow.
- **D:** Example assets do not establish rights or coverage for the team's data needs.

### Q29
- domain: D2
- subtopic: D2.1
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A team is reviewing how function calling works in its OpenAI-compatible agent stack for insurance-claims processing. Which TWO statements are correct? (Choose two.)

A. When the model emits a tool call, the inference server executes the function and injects the result automatically
B. The application executes the call and returns the result in a tool-role message that references the matching tool-call ID
C. `description` fields inside the JSON schema are ignored by the model; only property names and types influence its choices
D. With a strict JSON schema, authorization checks on the arguments are no longer needed, because the schema guarantees valid values
E. Generated arguments can still be semantically wrong (for example, a real-looking but wrong claim ID), so they must be validated before any side-effecting call

#### Explanation
In function calling, the model only *proposes* a call (name + JSON arguments). The application runs it and returns the result as a tool message tied to the call's ID. Schemas constrain form, not truth or permission, so semantic validation and authorization are still required.

- **A:** The model and inference server do not execute your functions; your application or framework does.
- **C:** Descriptions are part of what the model sees and strongly influence tool and argument selection.
- **D:** A schema guarantees shape, not that the caller is allowed to act on that claim or account.

### Q30
- domain: D3
- subtopic: D3.6
- objective: 3.1
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

A Toolkit staging workflow has private dependencies. The evaluation runner can reach only the workflow API. Which deployment allows evaluation without rebuilding its private dependency graph on the runner?

A. Local nat eval that imports the whole workflow and directly connects to the private database
B. A local NIM benchmark with synthetic prompts only
C. Offline scoring without any workflow outputs
D. Endpoint-based nat eval

#### Explanation
Toolkit endpoint evaluation separates the runner from workflow execution. Confirm that recorded outputs/intermediate data meet the chosen evaluator’s requirements.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** That violates the network constraint.
- **B:** It omits retrieval/tools and is not the staged workflow.
- **C:** There is nothing to score for the new cases.

### Q31
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

Toolkit spans arrive in one observability backend, while the company requires an OpenTelemetry Collector. Which integration should be changed?

A. The Toolkit tracing exporter and collector settings
B. The NIM served-model alias
C. The agent’s prompt template
D. The reranker’s candidate count

#### Explanation
Toolkit’s exporter configuration governs workflow trace delivery. Confirm reachability and content-minimization policy at the collector boundary.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **B:** Model naming does not select a workflow telemetry destination.
- **C:** Prompt text does not configure span export.
- **D:** Retrieval breadth does not route telemetry.

### Q32
- domain: D1
- subtopic: D1.9
- objective: 1.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An insurer is building an MCP server for its claims platform. It exposes (1) read-only policy documents that the host application should be able to list and attach as context when the adjuster opens a claim, (2) a `create_reserve` operation that the model may decide to invoke, and (3) a reusable "summarize claim for underwriting" template that adjusters pick from a menu. Which MCP primitive is the BEST fit for item (1)?

A. Tools, because the policy documents must be fetched through a function call
B. Prompts, because the documents are inserted into the model's context
C. Resources, because they are read-only data exposed by URI that the application controls attaching as context
D. Sampling, because the server needs the client's model to read the documents

#### Explanation
MCP defines three server primitives: tools (model-controlled actions, item 2), prompts (user-selected templates, item 3), and resources (application-controlled, URI-addressed data such as documents, item 1). Read-only documents that the host attaches as context are resources.

- **A:** Tools are for model-invoked operations, usually with side effects or computation; modelling static documents as tools puts the retrieval decision on the model.
- **B:** Prompts are templated messages or workflows chosen by the user, not a data-exposure mechanism.
- **D:** Sampling lets a server request an LLM completion through the client; it is not how data is exposed.

### Q33
- domain: D6
- subtopic: D6.2
- objective: 6.1
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

A new embedding NIM returns vectors of the same dimension as the old one. The team wants to switch only queries immediately. Which compatibility evidence is necessary?

A. Only identical vector length
B. A compatible learned query–passage embedding space
C. Only identical HTTP status codes
D. Only the model family’s brand name

#### Explanation
Treat embedding model changes as representation migrations unless compatibility is documented and validated. Rebuild the index when necessary.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Shape equality does not establish semantic-space alignment.
- **C:** Transport success is unrelated to representation compatibility.
- **D:** Family membership does not guarantee interchangeable embeddings.

### Q34
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: very-hard
- focus: foundation
- answer: D

A platform team is comparing quantization options for model-serving models behind a claims agent. Which statement is NOT correct?

A. FP8 on Hopper-class GPUs roughly halves weight memory versus BF16, usually with small accuracy loss
B. INT4 weight-only quantization mainly speeds up memory-bandwidth-bound decoding at small batch sizes
C. Quantizing the KV cache (for example, to FP8) lowers per-token cache memory and so allows more concurrent sequences
D. INT4 weight-only quantization also cuts the KV cache for each sequence to about a quarter of its BF16 size

#### Explanation
Weight-only quantization compresses the model's weights; the KV cache consists of activations (keys and values) stored at their own precision. To shrink the KV cache, you quantize the KV cache itself.

- **A:** Correct: 8-bit versus 16-bit weights is about 2× smaller, and FP8 generally preserves accuracy well.
- **B:** Correct: decode at low batch is dominated by reading weights from memory, so smaller weights speed it up.
- **C:** Correct: KV-cache quantization is the lever for fitting more tokens or sequences into memory.

### Q35
- domain: D5
- subtopic: D5.1
- objective: 5.2
- type: single
- difficulty: very-hard
- focus: foundation
- answer: A

An audit team's agent reviews 12 branch audit reports. The intended process is to analyse each report independently, then MERGE overlapping findings from different branches into combined themes, refine the merged themes, and loop back to improve weak ones before writing a single conclusion. Which reasoning framework models this process MOST naturally?

A. Graph-of-Thoughts, because thoughts can be aggregated from several branches and refined in loops
B. Tree-of-Thoughts, because each report is a branch explored with backtracking
C. Self-consistency, because the final conclusion is the majority vote of 12 independent analyses
D. Chain-of-Thought over the concatenation of all 12 reports

#### Explanation
The distinguishing operation is aggregation: combining partial results from different branches into one thought, and refining it. Graph-of-Thoughts generalizes trees to arbitrary graphs, so it supports merges and feedback loops.

- **B:** A tree branches and backtracks, but branches do not merge; it lacks the aggregation step.
- **C:** Majority voting picks the most common answer; it does not synthesize distinct findings into themes.
- **D:** One linear chain over a very long concatenated context loses per-report structure and has no explicit merge or refine steps.

### Q36
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An IT helpdesk agent handles 60-turn troubleshooting sessions. To stay within the context window, it replaces older turns with a rolling LLM summary. Engineers find that exact identifiers mentioned early on (asset tag, ticket number, error code `0x80070005`) are sometimes paraphrased or lost, which leads to wrong tool calls. Which change BEST fixes this?

A. Keep only the last 10 messages verbatim and drop everything older
B. Summarize more often, after every turn instead of every ten turns
C. Keep a verbatim structured state object (asset tag, ticket ID, error codes) always in context, alongside the summary
D. Embed all past turns and retrieve the three most similar turns at each step instead of summarizing, so exact wording is always preserved

#### Explanation
Summaries are lossy for exact tokens. Pinning critical facts in a structured working-state object, outside the summarization path, preserves them verbatim while the rest of the history is compressed.

- **A:** Dropping older turns loses the early identifiers entirely.
- **B:** More frequent summarization gives more chances to paraphrase or drop identifiers.
- **D:** Similarity retrieval may not surface the turn containing the asset tag when the current step does not mention it, and it adds latency.

### Q37
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: C, D

A bank configures NeMo Guardrails for a mortgage-servicing agent. It wants to (1) inspect knowledge-base chunks for injected instructions or sensitive data before they reach the LLM prompt, and (2) validate the inputs and outputs of the agent's actions (tool calls) such as `update_escrow`. Which TWO rail types address these needs? (Choose two.)

A. Input rails, applied to the chunks returned by the retriever
B. Dialog rails, to validate tool arguments and results
C. Retrieval rails, applied to retrieved chunks before they are used in the prompt
D. Execution rails, applied to the inputs and outputs of actions/tools
E. Output rails, applied to the chunks before generation begins

#### Explanation
NeMo Guardrails separates rails by where they act: input rails (user input), dialog rails (conversation flow and canonical forms), retrieval rails (retrieved chunks in RAG), execution rails (inputs/outputs of custom actions and tools), and output rails (the LLM's response). Need (1) maps to retrieval rails; need (2) maps to execution rails.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Input rails process the user's message, not retrieved content.
- **B:** Dialog rails steer conversation flow; they are not the mechanism for validating action I/O.
- **E:** Output rails act on the bot's generated response, after generation.

### Q38
- domain: D1
- subtopic: D1.5
- objective: 1.5
- type: single
- difficulty: hard
- focus: foundation
- answer: B

In a bank's supervisor/worker agent system, the supervisor forwards the complete conversation (including account numbers, prior tool outputs, and other workers' results) to every worker. The FX-quote worker's latency has tripled, its answers are sometimes distracted by irrelevant earlier content, and the security team objects that it can see data it does not need. Which change BEST addresses all three issues?

A. Move all workers to a model with a 1M-token context window
B. Send each worker a scoped brief with only the inputs it needs, and have it return a condensed structured result
C. Replace the supervisor with a shared global scratchpad that every worker reads in full, so no worker ever lacks context it might need
D. Add a second supervisor layer between the top supervisor and the workers

#### Explanation
Context isolation is a core reason to use hierarchical multi-agent systems. Scoped briefs cut tokens (latency), remove distractors (quality), and enforce data minimization (security); condensed results keep the supervisor's context small too.

- **A:** A larger window addresses none of the three issues; latency and exposure get worse.
- **C:** A shared scratchpad read in full recreates the same over-sharing problem.
- **D:** Another layer adds hops and latency without scoping what each worker sees.

### Q39
- domain: D3
- subtopic: D3.5
- objective: 3.2
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: A, C, D

A bank's AI governance board is comparing public agent-benchmark results for candidate models. Which THREE statements are accurate? (Choose three.)

A. GAIA consists of real-world assistant questions that need multi-step reasoning and tool use (such as web browsing), with short, unambiguous reference answers
B. A high SWE-bench score shows that a model will follow banking policy documents in customer-facing conversations
C. SWE-bench Verified measures whether an agent's code patch resolves real GitHub issues, checked by running the repository's tests
D. In τ-bench, pass^k typically decreases as k increases for an agent that is not perfectly reliable
E. For a fixed agent, pass@k decreases as k increases, because more trials create more chances to fail

#### Explanation
GAIA targets general assistant tasks with tools and verifiable answers. SWE-bench (Verified) checks issue resolution with repository tests. τ-bench's pass^k requires success on all k trials, so it falls as k grows unless reliability is perfect.

- **B:** SWE-bench measures software engineering, which does not transfer as evidence of policy adherence in a customer-service domain.
- **E:** pass@k (at least one success in k tries) can only rise or stay the same as k grows.

### Q40
- domain: D7
- subtopic: D7.9
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

An insurer's claims agent uses a Llama Nemotron model that supports switching reasoning on and off through the system prompt. The intent-routing step has a 400 ms budget and only needs to classify requests, while the coverage-adjudication step benefits from extended reasoning. The team wants to minimize operational complexity. Which approach is BEST?

A. Deploy two separate models: a small non-reasoning model for routing and a dedicated reasoning model for adjudication
B. Keep reasoning on for all calls, because it always improves accuracy
C. Keep reasoning off for all calls, and fine-tune the model for adjudication instead
D. Serve one model and set reasoning off in the system prompt for routing calls and on for adjudication calls

#### Explanation
Nemotron models with a reasoning toggle let one deployment serve both modes, selected per request by the system prompt. This meets the routing latency budget and gives deeper reasoning where it pays off, without a second deployment.

NVIDIA implementation reference: [NVIDIA model cards](https://huggingface.co/nvidia).

- **A:** Two models can work but double the serving and operations surface, which is what the team wants to avoid.
- **B:** Reasoning tokens add latency and would break the 400 ms routing budget; they do not help simple classification much.
- **C:** Fine-tuning is costly and unnecessary when the model already offers reasoning on demand.

### Q41
- domain: D2
- subtopic: D2.5
- objective: 2.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C, E

A team is writing the system prompt for an insurance first-notice-of-loss agent that uses six tools. Which THREE elements are MOST valuable to include? (Choose three.)

A. The full text of all 300 policy wordings, so the agent never needs to retrieve them
B. The agent's role and scope, including what is explicitly out of scope and should be escalated
C. Decision rules for when to call each tool, when to ask a clarifying question, and when to hand off to a human adjuster
D. An instruction never to say that it does not know something, to keep customer confidence high
E. The required structure of the final response (for example, the fields in the claim summary and the citation format)

#### Explanation
Effective agent system prompts define role and boundaries, give explicit policies for tool use, clarification, and escalation, and specify output format. These directly shape trajectory quality and downstream parsing.

- **A:** Pasting a huge corpus bloats every call, degrades attention, and is what retrieval exists for.
- **D:** Forbidding uncertainty encourages hallucination and over-confident answers, which is dangerous in claims handling.

### Q42
- domain: D4
- subtopic: D4.9
- objective: 4.5
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: A, E

An IT helpdesk chat agent (interactive, p95 target of 3 s to first token) and a nightly insurance-claims re-scoring batch job (throughput-oriented) share one self-hosted model server pool. When the batch job starts early, chat latency breaches its SLO. Which TWO measures BEST protect the interactive traffic while still finishing the batch? (Choose two.)

A. Put the two workloads in separate priority classes/queues, and defer or throttle batch work when the interactive queue or TTFT rises
B. Use a single FIFO queue for both workloads so that requests are processed fairly in arrival order
C. Randomly drop 20% of all requests during overload
D. Raise `max_tokens` for chat requests so responses finish in fewer round trips
E. Limit concurrency by agent task (in-flight tasks per workload), not only by request, because each task fans out into several LLM calls

#### Explanation
Workload isolation by priority protects latency-sensitive traffic. Because agents amplify load (one task means many calls), admission control must meter whole tasks, or the batch can still flood the pool with sub-calls.

- **B:** FIFO lets the batch's large backlog sit ahead of chat requests.
- **C:** Random shedding hurts both workloads equally and ignores priority.
- **D:** `max_tokens` caps output length; raising it lengthens generation and does not address contention.

### Q43
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A cuVS retrieval service must reduce vector memory substantially and can tolerate measured approximation before reranking. Which candidate is most aligned with that constraint?

A. Validated IVF-PQ compression
B. An unchanged full-precision brute-force index
C. An exact index with the same vectors duplicated across devices
D. Only a larger reranker deployment

#### Explanation
IVF-PQ reduces representation size through quantization. Validate approximation at the intended memory and search-effort budget.

NVIDIA implementation reference: [Official component documentation](https://docs.rapids.ai/api/cuvs/stable/).

- **B:** It does not address the storage constraint.
- **C:** Replication does not reduce aggregate vector storage.
- **D:** Reranking capacity does not compress first-stage storage.

### Q44
- domain: D10
- subtopic: D10.5
- objective: 10.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A claims agent recommends "approve" or "deny" with a draft rationale, and a human adjuster makes the final decision. Six months after launch, adjusters agree with the agent 99.4% of the time, the median review time has dropped to 11 seconds, and a QA sample shows adjusters approved several recommendations that cited the wrong policy clause. Which mitigation BEST addresses the underlying problem?

A. Remove the adjuster step, because agreement is already 99.4%
B. Display a fixed "High confidence" badge on every recommendation to speed up review
C. Show calibrated confidence and the cited clause, route low-confidence cases for deeper review, and blind-review a sample
D. Require every adjuster to approve each recommendation twice, on separate screens, before the decision is recorded in the claims system

#### Explanation
These are signs of automation bias: rubber-stamping driven by the agent's recommendation. Calibrated confidence, visible evidence to check, risk-based routing, and "blind" independent assessments on samples restore meaningful oversight and measure true agreement.

- **A:** High agreement is partly caused by the bias, and the QA sample shows real errors are slipping through.
- **B:** An uncalibrated, always-high badge makes over-trust worse.
- **D:** Double approval adds friction (and approval fatigue) without making reviewers engage with the evidence.

### Q45
- domain: D1
- subtopic: D1.1
- objective: 1.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

An insurer's claims-intake agent reads an uploaded loss document, and what it must do next depends on what it finds. A police report triggers a liability lookup, a medical invoice triggers a provider verification, and missing pages trigger a request to the customer. The number and type of steps vary widely per claim. Which agent pattern BEST fits?

A. ReWOO, with a planner that writes all tool calls up front and a solver that combines their results
B. ReAct, interleaving reasoning with tool actions and choosing each next step based on the latest observation
C. A fixed DAG workflow with one branch per document type, defined at design time
D. A single LLM call with all tools listed and parallel tool calling enabled

#### Explanation
The next action depends on what the previous observation revealed, and the path length is unknown. This is the case ReAct is built for: think, act, observe, and decide again.

- **A:** ReWOO saves LLM calls by planning without observations, so it cannot adapt when the document's contents determine the next steps.
- **C:** A fixed DAG covers anticipated branches but breaks on combinations and variable-length paths (for example, a police report plus missing pages).
- **D:** One call with parallel tool use cannot sequence dependent steps whose need is only known after earlier results.

### Q46
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A home-insurance claims agent is being redesigned with an explicit memory architecture. Which TWO items belong in short-term (working) memory for the current claim session rather than in long-term memory? (Choose two.)

A. The policyholder's preferred language and contact channel, used across future claims
B. Intermediate tool results for the current claim, such as the latest repair-estimate response
C. Summaries of the policyholder's previously closed claims
D. The agent's current plan and scratchpad of remaining steps for this claim
E. The company-wide claims-handling manual, used by every session

#### Explanation
Short-term memory holds what matters only for the task in progress: the current plan and step state, plus fresh observations. Once the session ends, it is discarded or distilled into durable memories.

- **A:** Cross-session user preferences are long-term (semantic/profile) memory.
- **C:** Past claim outcomes are long-term episodic memory, retrieved when relevant.
- **E:** Shared organizational knowledge belongs in a knowledge base/RAG store, not in per-session working memory.

### Q47
- domain: D3
- subtopic: D3.6
- objective: 3.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit regression run completed some rows before interruption. The team adds a new rubric but also changes the agent model. Can it reuse all completed rows as evidence for the new model?

A. Rerun rows affected by the changed model
B. Yes, --skip_completed_entries automatically regenerates old results under the new model
C. Yes, --skip_workflow updates the saved outputs to the new model
D. Yes, changing the public NIM alias rewrites saved records

#### Explanation
Toolkit reuse/resume mechanisms save work only when the reused outputs match the experiment being claimed. Keep output provenance explicit.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **B:** Skipping completed work does not regenerate it.
- **C:** That mode deliberately avoids workflow execution.
- **D:** Aliases do not alter historical data.

### Q48
- domain: D8
- subtopic: D8.2
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NIM deployment reports successful inference while Toolkit tasks fail after a business tool times out. Which monitoring view distinguishes the two layers?

A. Only NIM HTTP success rate
B. Only GPU memory usage
C. Only final response token count
D. Toolkit execution spans correlated with NIM metrics

#### Explanation
NVIDIA serving and workflow observability address different scopes. Monitor actual task outcomes in addition to inference.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** Model availability does not show the external function outcome.
- **B:** Resource allocation cannot classify business-tool failures.
- **C:** Token count does not establish committed task success.

### Q49
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: C, E

A helpdesk agent built on a chat-completions API trims its message history when it approaches the context limit. After a new trimming routine is added, some requests fail with API validation errors and others lose the agent's persona. Which TWO rules should the trimming routine follow? (Choose two.)

A. Drop the oldest tool-result messages first but keep the assistant tool-call messages that reference them
B. Cut a very long tool-result JSON at the token limit, even mid-object, to keep as much raw data as possible
C. Never remove the system prompt; trim or compact conversation turns instead
D. Remove the most recent user message first, since earlier messages contain more context
E. Treat an assistant tool-call message and its matching tool-result message(s) as one unit, removing or keeping them together

#### Explanation
Chat APIs require every tool call to be followed by its result (matched by ID), so orphaned calls or results cause validation errors; the call/result pair must be trimmed as a unit. The system prompt carries the persona and rules, and dropping it caused the persona loss.

- **A:** This produces orphaned tool-call messages, which is the cause of the validation errors.
- **B:** Mid-object truncation creates malformed, misleading observations; compact or summarize the result instead.
- **D:** The latest user message is the current request; removing it breaks the turn.

### Q50
- domain: D1
- subtopic: D1.9
- objective: 1.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A bank's platform team will run a shared MCP server that exposes core-banking read tools to dozens of agent applications on different hosts. The server sits behind the corporate API gateway, which requires HTTP-based OAuth and centralized logging. Which MCP transport is the BEST choice?

A. stdio, launching the server as a subprocess of each agent application
B. stdio tunnelled over SSH from each host to the server machine
C. Streamable HTTP
D. A custom WebSocket framing, because MCP does not define a remote transport

#### Explanation
MCP defines two standard transports: stdio for local subprocess servers, and Streamable HTTP for remote servers (it replaced the earlier HTTP+SSE transport). A shared, remote, gateway-fronted server that needs HTTP authentication calls for Streamable HTTP.

- **A:** stdio suits a local, per-client process; it would mean every app runs its own copy, not one shared server behind the gateway.
- **B:** SSH-tunnelled stdio bypasses the gateway's HTTP OAuth and logging.
- **D:** MCP does define a remote transport; a custom WebSocket framing would break interoperability with standard clients.

### Q51
- domain: D6
- subtopic: D6.9
- objective: 6.5
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A bank is deciding whether to add GraphRAG alongside its existing vector RAG for internal knowledge. Which requirement is the LEAST compelling reason to adopt GraphRAG?

A. Answering corpus-wide questions such as "What are the recurring themes across all 2,000 incident post-mortems?"
B. Answering single-fact FAQ questions, such as a branch's opening hours, that are fully contained in one paragraph, under a tight latency budget
C. Answering multi-hop questions that chain entities, such as a vendor → system → incident → control owner
D. Providing explicit, inspectable relationship paths as evidence for how an answer was derived

#### Explanation
GraphRAG pays off for relational, multi-hop, and global/thematic questions, and for relationship-level provenance. A single-fact lookup contained in one passage is well served by vector (or hybrid) retrieval; graph construction and traversal add cost and latency without benefit.

- **A:** Global sensemaking via community summaries is a headline GraphRAG use case.
- **C:** Multi-hop entity chains are exactly what graph traversal handles well.
- **D:** Explicit relationship paths give auditable evidence, which is a genuine advantage.

### Q52
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, D

A fintech prototyped its agent against a model hosted on build.nvidia.com using an OpenAI-compatible client. It now moves inference to a self-hosted LLM NIM inside its own VPC. Which TWO changes are typically required in the agent code or config? (Choose two.)

A. Point the client's base URL at the NIM service's OpenAI-compatible endpoint (for example, `http://<nim-service>:8000/v1`)
B. Rewrite the agent to use a NIM-specific SDK, because self-hosted NIMs do not expose OpenAI-compatible routes
C. Send the NGC API key in the Authorization header of every inference request to the local NIM
D. Use the model identifier returned by the NIM's `/v1/models` endpoint as the `model` value in requests
E. Convert the prompts to TensorRT-LLM engine format before sending them

#### Explanation
Self-hosted LLM NIMs expose the same OpenAI-compatible API, so migration is mostly configuration: change the base URL and make sure the `model` name matches what the NIM serves (as listed by `/v1/models`).

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** NIM for LLMs exposes OpenAI-compatible endpoints, so no SDK rewrite is needed.
- **C:** The NGC API key is used by the container to download model artifacts; it is not a per-request credential for the local endpoint.
- **E:** Prompts are sent as normal chat messages; TensorRT-LLM engines are internal to the serving backend.

### Q53
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

An insurer uses an 8-GPU H100 node for an overnight batch job that re-scores two million claims notes with an LLM NIM. Only total completion time and cost matter; per-request latency is irrelevant. The model offers both latency-optimized and throughput-optimized TensorRT-LLM profiles. Which deployment BEST fits?

A. Throughput-optimized profiles, which use the minimum number of GPUs per replica, running as several replicas across the 8 GPUs
B. The latency-optimized profile with the highest tensor-parallel degree, running as a single replica on all 8 GPUs
C. Leave automatic selection on, because NIM always chooses the throughput profile when several GPUs are present
D. A generic vLLM profile, because optimized TensorRT-LLM profiles are intended only for interactive workloads

#### Explanation
NIM's throughput profiles host the model on the fewest GPUs that fit it, which maximizes tokens per second per GPU; running several replicas across the node maximizes aggregate throughput for an offline batch. Latency profiles use extra GPUs per replica to cut TTFT and ITL at the expense of throughput per GPU.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** A high-TP latency profile lowers per-request latency, which this batch job does not care about, and gives less total throughput per GPU.
- **C:** Automatic selection prefers latency-optimized and higher-TP profiles among compatible optimized profiles, so it would not pick throughput by default.
- **D:** Optimized TensorRT-LLM profiles exist in both latency and throughput variants; generic profiles are the fallback, not the batch choice.

### Q54
- domain: D3
- subtopic: D3.1
- objective: 3.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A team built an IT-helpdesk `react_agent` workflow with the NeMo Agent Toolkit. Their `nat eval` config already has a `ragas` evaluator for answer accuracy. Reviewers now want an automated score for whether the agent's intermediate reasoning and tool usage were sensible, given the tools it had. What should they add?

A. The evaluation profiler, to measure tokens and latency for each step
B. `nat validate` on the workflow config, run before each evaluation
C. A second `ragas` evaluator that uses a different metric on the final answer
D. A `trajectory` evaluator with a judge LLM, which scores the workflow's intermediate steps

#### Explanation
The toolkit's `trajectory` evaluator uses a judge LLM on the intermediate steps (tool calls and their results), taking the available tools into account. It complements answer-level metrics such as RAGAS.

NVIDIA implementation reference: [Toolkit evaluation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** The profiler reports performance (latency, tokens, bottlenecks), not the quality of decisions.
- **B:** Validation checks that the configuration is well-formed; it does not score runs.
- **C:** Another final-answer metric still ignores the path the agent took.

### Q55
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A health-insurance claims agent writes a long-term memory entry at the end of each conversation. An audit shows that the memory store contains full member ID numbers, diagnosis details, and bank account numbers copied verbatim from chats, even though later sessions only use the member's communication preferences and open-claim status. Which write policy BEST addresses this?

A. Keep writing everything, but redact PII deterministically whenever memories are read back into the prompt for a later session
B. Ask the LLM, in the memory-summarization prompt, to leave out sensitive information
C. Redact PII deterministically before writing, store only the fields later sessions need, scope to the member, and set a TTL
D. Encrypt the memory store at rest and keep the current content

#### Explanation
Data minimization belongs at write time. Deterministic redaction plus storing only the necessary fields means sensitive data never lands in memory; user scoping and retention limit exposure further.

- **A:** Read-time redaction still stores the sensitive data, so the breach and compliance risk remains.
- **B:** LLM-only filtering is non-deterministic and will miss items; it can supplement, but not replace, deterministic controls.
- **D:** Encryption protects against storage theft but does not minimize what is stored or who can retrieve it.

### Q56
- domain: D2
- subtopic: D2.5
- objective: 2.1
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A bank's agent has 35 tools, and tool-selection errors are high. Which of the following is NOT an effective technique for improving tool-selection accuracy?

A. Documenting each parameter's format and units (for example, "ISO-8601 date", "amount in minor units") in the schema descriptions
B. Giving tools short generic names such as `process`, `handle`, and `run`, so the model infers intent from the argument names
C. Exposing only the relevant subset of tools on each turn, based on the routed intent
D. Adding "do not use this tool for…" guidance to descriptions of tools that are commonly confused

#### Explanation
Tool names and descriptions are prompts; generic, meaningless names remove the model's strongest signal and increase confusion among 35 tools.

- **A:** Effective: clear parameter semantics reduce argument errors and help the model tell tools apart.
- **C:** Effective: a smaller, relevant toolset per turn reduces the selection difficulty.
- **D:** Effective: negative guidance disambiguates tools that are easily confused.

### Q57
- domain: D9
- subtopic: D9.5
- objective: 9.2
- type: single
- difficulty: very-hard
- focus: foundation
- answer: A

An EU retail bank receives a valid GDPR erasure request from a former customer. Their data appears in the CRM, agent conversation logs, the agent's long-term memory store, a vector index of chat transcripts used for RAG, and a dataset that was used to fine-tune a LoRA adapter last quarter. Which response is MOST complete?

A. Erase by user ID across CRM, logs, memory, and vector index (embeddings included), trace derived artifacts, and exclude the data from training
B. Delete the CRM record only, because embeddings and memories are anonymous numeric vectors
C. Delete the CRM record and the conversation logs, but keep the vector index, because rebuilding it would be expensive and embeddings are not readable text
D. Mark the customer as inactive in all systems so that agents stop retrieving their data

#### Explanation
Erasure has to reach every copy and derivative of the personal data, including agent memory and vector stores. Embeddings of personal text are still personal data and can leak content. Keying stores by user ID and keeping lineage make this feasible; training artifacts need a documented approach.

- **B:** Embeddings and memories derived from personal data are not anonymous; text can be partially reconstructed or retrieved.
- **C:** Cost does not exempt the vector index; per-document deletes by ID avoid a full rebuild anyway.
- **D:** Deactivation is not erasure; the data is still stored.

### Q58
- domain: D1
- subtopic: D1.9
- objective: 1.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C

A bank's onboarding agent will delegate "commercial property insurance quote" tasks to an insurer's agent through the A2A protocol. Quotes can take hours and may need extra information from the client. Which TWO A2A capabilities are MOST relevant? (Choose two.)

A. Direct access to the insurer agent's internal memory and chain-of-thought, so the bank can audit its reasoning
B. An Agent Card that advertises the insurer agent's skills, endpoint, and authentication requirements
C. A stateful task lifecycle, including an input-required state and asynchronous updates (streaming or push notifications) for long-running work
D. Sharing the insurer's internal tool implementations with the bank's agent so it can run the quote itself
E. A requirement that both agents are built on the same agent framework and LLM

#### Explanation
A2A is built for opaque, independently built agents: discovery via Agent Cards (capabilities, endpoint, auth) and a task model with states such as input-required, plus streaming or push updates for long-running work.

- **A:** A2A deliberately treats remote agents as opaque; internal memory and reasoning are not exposed.
- **D:** Sharing tools is what MCP is for, and running the quote locally defeats delegation.
- **E:** A2A is framework- and vendor-agnostic by design.

### Q59
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A bank plans to quantize the model behind its statement-reconciliation agent, which extracts amounts, dates, and counterparties and then makes tool calls. The vendor reports "<1% MMLU drop" for INT4. Which approach BEST decides which precision to deploy?

A. Choose the lowest bit-width available, because the MMLU drop is negligible
B. Compare perplexity on a public text corpus across the candidate precisions and choose the lowest bit-width whose perplexity is within 1% of FP16
C. Choose FP16, since any quantization is unacceptable for financial workloads
D. Run the agent's golden-set evaluation (extraction and tool-call accuracy) per precision; pick the cheapest that meets the bar

#### Explanation
Quantization effects are task-dependent; numeric extraction and structured tool calls can degrade even when general benchmarks barely move. The deciding evidence is the agent's own task-level evaluation, weighed against cost and throughput.

- **A:** General-knowledge benchmarks may not reflect exact-value extraction and argument formatting.
- **B:** Perplexity on generic text is a weak proxy for task accuracy in structured extraction.
- **C:** Ruling out quantization without data ignores options such as FP8 that often preserve accuracy at much lower cost.

### Q60
- domain: D6
- subtopic: D6.1
- objective: 6.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, B

A bank's RAG agent answers from credit-policy manuals. Retrieved chunks often contain a clause such as "This does not apply to facilities under 12 months" with no indication of which section it belongs to, so the agent applies the clause to the wrong product. Which TWO chunking changes BEST fix this? (Choose two.)

A. Prepend each chunk's heading path (for example, "Credit Policy > Revolving Facilities > Exclusions") to its text before embedding and generation
B. Split on document-structure boundaries (headings and sections) first, and apply size limits only within a section
C. Reduce the chunk size to 64 tokens so that each chunk is a single sentence
D. Remove chunk overlap to reduce duplicated text in the index
E. Replace dense retrieval with BM25-only keyword retrieval

#### Explanation
The problem is missing structural context. Structure-aware splitting keeps chunks inside a single section, and prepending the heading hierarchy makes each chunk self-describing for both the embedding and the LLM.

- **C:** Single-sentence chunks strip even more context from each clause.
- **D:** Removing overlap does nothing to attach section context and can cut sentences at boundaries.
- **E:** Changing the retriever does not add the missing section context to the chunk text.

### Q61
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team runs an insurance-claims workflow with the NeMo Agent Toolkit and wants spans for every LLM call and tool call sent to the company's existing OpenTelemetry Collector (which forwards to their tracing backend), without changing workflow code. What is the BEST approach?

A. Set `verbose: true` on the `react_agent` workflow and ship the console logs to the backend
B. Run `nat eval` with the profiler enabled on production traffic
C. Add an OpenTelemetry Collector exporter under `general.telemetry.tracing` in the workflow YAML configuration
D. Wrap each registered function in custom decorators that write span JSON to a file

#### Explanation
The toolkit has built-in tracing that is configured in YAML under `general.telemetry.tracing`, with exporters for OTel collectors and other observability platforms. It instruments LLM and tool calls automatically, with no code changes.

NVIDIA implementation reference: [Toolkit observability](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** Verbose logs are unstructured console output, not distributed-trace spans.
- **B:** `nat eval` and its profiler are for offline evaluation and performance analysis on datasets, not production tracing.
- **D:** Custom decorators duplicate built-in functionality and need code changes the team wants to avoid.

### Q62
- domain: D10
- subtopic: D10.9
- objective: 10.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A bank is launching a phone-banking voice agent that uses speech recognition and synthesis. Customers can ask for recent transactions and make transfers between their own accounts. Which TWO design choices BEST support usability and safe operation over voice? (Choose two.)

A. Read out all transactions from the last 90 days verbatim, so the customer has complete information
B. Summarize by default (for example, "12 transactions; the largest was…"), let the caller drill down, and offer to send the full list to the app or by SMS
C. Require callers to use exact command phrases so recognition errors are minimized
D. Before executing a transfer, read back the recognized amount, source, and destination, and require an explicit spoken confirmation; also let callers interrupt (barge-in) at any time
E. Disable barge-in during the whole call so that compliance disclosures are always heard in full

#### Explanation
Voice is linear and ephemeral, so long lists overwhelm listeners; summarizing, drilling down, and handing off to a visual channel fit the modality. ASR errors on amounts or payees are high-impact, so read-back confirmation before irreversible actions and support for interruption are essential.

- **A:** Long verbatim lists are unusable by ear and hurt accessibility.
- **C:** Rigid command grammars undermine natural interaction and exclude many users; confirmation handles errors better.
- **E:** Blocking interruptions for the whole call frustrates users and prevents corrections; at most, a specific mandatory disclosure might be protected.

### Q63
- domain: D5
- subtopic: D5.1
- objective: 5.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

An IT helpdesk's front-door agent classifies each incoming message into one of eight intents (password reset, VPN, hardware, and so on) before routing. The classification must finish within 300 ms, and offline tests show a strong model already gets 97% accuracy with a direct answer. Which reasoning strategy is MOST appropriate for this step?

A. Tree-of-Thoughts with three branches, each scored by a judge model
B. Direct prompting with a constrained label output and no explicit reasoning trace (reasoning off)
C. Self-consistency with five sampled chains of thought and a majority vote
D. Chain-of-Thought with a detailed rationale before the label

#### Explanation
Test-time reasoning pays off on hard, multi-step problems. For a simple, already-accurate classification under a strict latency budget, extra reasoning tokens or samples add latency and cost with little accuracy to gain.

- **A:** Multiple branches plus judge calls cannot fit in 300 ms and are overkill for eight-way classification.
- **C:** Five sampled chains multiply cost and latency for a marginal gain over 97%.
- **D:** A rationale adds output tokens and latency; the task does not need it.

### Q64
- domain: D7
- subtopic: D7.9
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A bank is choosing from the Llama Nemotron family (Nano, Super, Ultra). It wants the highest-accuracy model it can run with each replica on a single H200 (141 GB) GPU, for an agent that does multi-step reasoning and tool calling. Edge deployment is not a requirement. Which tier is the BEST fit?

A. Super, which is sized to deliver strong accuracy while fitting on a single data-center GPU
B. Nano, because it is optimized for the lowest latency on any GPU
C. Ultra, because it is the most accurate tier and fits comfortably on one H200
D. Any tier, because the tiers differ only in license terms, not in model size

#### Explanation
The Llama Nemotron family is tiered by size: Nano for edge and PC or cost-sensitive deployments, Super for high accuracy on a single data-center GPU (NVIDIA positions Llama-3.3-Nemotron-Super-49B as fitting on one H200 in BF16), and Ultra for maximum accuracy on multi-GPU servers. The single-GPU constraint points to Super.

NVIDIA implementation reference: [NVIDIA model cards](https://huggingface.co/nvidia).

- **B:** Nano is efficient but trades accuracy for size; the requirement is the highest accuracy that fits.
- **C:** Ultra is the largest tier (about 253B parameters) and needs a multi-GPU node, not a single H200.
- **D:** The tiers differ mainly in parameter count, accuracy, and hardware footprint.

### Q65
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

The Toolkit profiler shows nested calls and prompt prefixes. Management asks whether enabling the profiler automatically chooses new prompts and deploys the best one. Which answer is correct?

A. The profiler updates model weights after each trace
B. The profiler always deploys the lowest-latency prompt automatically
C. The profiler replaces all external tool calls with cached outputs
D. Profiling measures; optimization and release are separate

#### Explanation
Use profiler evidence to choose interventions. Toolkit’s optimizer can search supported parameters, but representative evaluation and explicit release decisions remain necessary.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Instrumentation is not training.
- **B:** Measurement does not imply deployment authority or quality gates.
- **C:** Profiling does not generally change function semantics that way.

