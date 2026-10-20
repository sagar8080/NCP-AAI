---
id: mock-03
title: "Mock Exam 3"
theme: "E-commerce, supply chain & manufacturing, coding agents and data-analytics agents; focus on self-critique loops, parallel execution, reranking, inference metrics, stateless scaling and cost modeling"
---

### Q1
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

A NVIDIA RAG system must answer questions about charts whose meaning depends on axes and legends. Its current ingestion stores only isolated OCR numbers. Which change is needed?

A. A compatible multimodal evidence path retaining chart context
B. Only more dimensions for the isolated numbers
C. Only a longer generated response
D. Only an exact vector index over the same content

#### Explanation
Use the supported extraction/model path for the evidence type, then inspect what survives into retrieval and generation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** Larger embeddings do not restore omitted relationships.
- **C:** More output does not recover missing input evidence.
- **D:** Exact retrieval of incomplete content remains incomplete.

### Q2
- domain: D4
- subtopic: D4.2
- objective: 4.4
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

A NIM Operator deployment scales replicas across nodes using a shared NIMCache PVC. The volume supports only an incompatible access pattern for the proposed mounts. What must be checked before increasing replicas?

A. Only the generator’s temperature
B. Only the HPA target lowered further
C. Only the model alias changed
D. PVC access semantics and the NIMService cache reference

#### Explanation
NIMCache availability depends on storage semantics as well as artifact contents. Validate the intended multi-node sharing pattern against the storage driver.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim-operator/latest/).

- **A:** Sampling does not change volume access constraints.
- **B:** More Pending pods do not resolve unusable storage.
- **C:** Aliases do not change the PVC contract.

### Q3
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: D

In a NeMo Agent Toolkit workflow, a LangChain-based tool and a CrewAI-based tool both need the same Nemotron model, served by a self-hosted NIM. The team wants one place to change the model endpoint or parameters. How should the LLM be configured?

A. Define the model separately inside each tool's own configuration block, so that each framework gets a native client
B. Hard-code an OpenAI client in each tool that points at the NIM URL, because framework clients can't share configuration
C. Create two separate workflows, one per framework, and connect them through an MCP server
D. Define the model once under `llms` in the workflow YAML and have each tool request that named LLM from the builder with the framework wrapper it needs

#### Explanation
The toolkit keeps LLM definitions in the `llms` section and hands each component a client wrapped for its framework (for example LangChain or CrewAI) through the builder. There is then one source of truth for the endpoint, model name and parameters, and every framework still gets a native object.

NVIDIA implementation reference: [Toolkit providers and framework clients](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/adding-an-llm-provider.html).

- **A:** Separate definitions for each tool duplicate the configuration and invite the endpoints to drift apart.
- **B:** Hard-coded clients bypass the toolkit's configuration and profiling hooks.
- **C:** Splitting into two workflows adds needless architectural complexity just to share a model.

### Q4
- domain: D4
- subtopic: D4.7
- objective: 4.1
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: A, B

A coding agent runs 15–25-minute jobs as Kubernetes pods on preemptible GPU-backed nodes. Each job clones a repo, edits files, runs tests and finally opens a pull request. When a node is preempted, the job restarts from scratch, and occasionally two duplicate PRs get opened. Which TWO changes BEST address this? (Choose two.)

A. Make side-effecting steps such as "open PR" idempotent, for example by using a deterministic idempotency key or checking for an existing PR, so a replayed step doesn't duplicate work
B. Persist a checkpoint of the agent state (plan, completed steps, workspace reference) to a durable store after each step, and resume from the last checkpoint on restart
C. Enable session affinity so the restarted job is scheduled back onto the same node
D. Increase the job's memory request to reduce the chance of preemption
E. Write checkpoints to the pod's local `emptyDir` volume so they're fast to read on resume

#### Explanation
Long-running agents need durable execution. Checkpointing to storage that outlives the pod lets the job resume where it left off instead of restarting. Replay after resume is inevitable, so external side effects have to be idempotent to avoid duplicates.

- **C:** A preempted node may not come back, and affinity doesn't preserve the progress that was lost with the pod.
- **D:** Preemption depends on node and capacity policy, not on the pod's memory request.
- **E:** `emptyDir` is deleted together with the pod, so checkpoints are lost on preemption.

### Q5
- domain: D1
- subtopic: D1.3
- objective: 1.6
- type: single
- difficulty: very-hard
- focus: foundation
- answer: C

An architect is presenting the Reflexion pattern to a supply-chain analytics team that wants its planning agent to improve over repeated attempts at the same kind of task. Which statement about Reflexion is NOT accurate?

A. It turns a feedback signal, which can be binary, scalar or free-form text, into a natural-language self-reflection
B. Reflections are kept in an episodic memory buffer and added to the context of later trials
C. It improves the agent by using the reflection text as a reward to update the policy model's weights between trials
D. The feedback can come from external sources such as unit tests or environment rewards, or from an LLM evaluator

#### Explanation
Reflexion is "verbal reinforcement learning". The agent improves by storing linguistic reflections in memory and conditioning later attempts on them. The model weights are never updated. That is what separates it from RL fine-tuning.

- **A:** This is accurate. Reflexion accepts several feedback forms and converts them into a verbal reflection.
- **B:** This is accurate. An episodic buffer of reflections is carried into later trials, usually bounded in size.
- **D:** This is accurate. Reflexion uses heuristics, tests, environment signals or an LLM evaluator as the source of feedback.

### Q6
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

Evaluation of a returns agent in NeMo Agent Toolkit gives a high answer-accuracy score. Traces show the agent calls the order-lookup tool 5–7 times per request with identical arguments before answering, and token cost is 4× the budget. Which evaluator is BEST suited to flag this behaviour in the regular eval suite?

A. A RAGAS answer-accuracy evaluator with a stricter threshold
B. A RAGAS context-relevance evaluator on the order-lookup results
C. A trajectory evaluator that judges the sequence of tool calls and intermediate steps against the task
D. An exact-match evaluator comparing final answers with the expected answers

#### Explanation
The final answers are right, so every evaluator of the final answer passes. The flaw is in how the agent gets there. A trajectory evaluator looks at the intermediate steps, including tool choice and redundancy, which is where repeated identical calls show up. Pairing it with profiler token metrics also puts a number on the cost.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** A stricter accuracy threshold still grades only the final answer, which is already correct.
- **B:** Context relevance grades whether retrieved content is relevant, and the repeated lookups return relevant data.
- **D:** Exact match on correct answers passes.

### Q7
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: B, E

A shopping agent uses NeMo Guardrails around a NIM-backed Toolkit workflow. It must screen offensive user requests and check retrieved vendor passages for sensitive content before those passages reach generation. Which TWO placements fit? (Choose two.)

A. Only an output rail after the final answer has streamed to the user
B. An input rail for the incoming user request
C. Only a topic-control model applied to the system prompt
D. Only a JSON schema on the final response
E. A retrieval rail for the passages before they are incorporated into the generation context

#### Explanation
Place controls where the data enters the relevant trust boundary. Input and retrieval rails address distinct channels. Output checks and tool authorization may still be required, but they do not replace the two specified controls.

NVIDIA implementation reference: [NVIDIA RAG Blueprint](https://github.com/NVIDIA-AI-Blueprints/rag).

- **A:** This is too late for the specified pre-generation checks.
- **C:** That is not either specified untrusted data boundary.
- **D:** Output structure does not perform content screening on user input or retrieved passages.

### Q8
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team uses NeMo Guardrails with a NemoGuard content-safety NIM, defined in the `models` section of `config.yml` as the `content_safety` model. They must screen user messages before they reach the agent, and screen the agent's final responses before they reach the user. Which configuration meets both requirements?

A. Add `content safety check input $model=content_safety` under dialog rails only, because dialog rails see both sides of the conversation
B. Add `content safety check output $model=content_safety` under retrieval rails, so retrieved chunks and responses are both checked
C. Add `content safety check input $model=content_safety` under input rails and `content safety check output $model=content_safety` under output rails
D. Add `content safety check input $model=content_safety` under input rails only, because a safe input cannot produce an unsafe output

#### Explanation
Input rails run on the user message before it reaches the LLM or agent, and output rails run on the generated response before it is returned. The content-safety flows for input and output reference the same configured model.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Dialog rails govern conversation flow. They don't replace dedicated input and output checks.
- **B:** Retrieval rails process retrieved chunks, not the final response. Using them alone leaves user input unscreened.
- **D:** Benign-looking inputs, multi-turn manipulation and tool outputs can all lead to unsafe responses, so output screening is still needed.

### Q9
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A wrapped LangGraph still creates ChatOpenAI directly in its source. Adding a Toolkit llms entry does not redirect traffic to NIM. Which change actually connects the configuration?

A. Only rename the YAML entry to match the graph file
B. Only install a newer NIM container
C. Bind the graph’s model through the Toolkit builder
D. Only add the NIM URL to the agent’s user prompt

#### Explanation
A wrapper does not automatically replace every object created inside an external graph. Bind the model-use site to the intended Toolkit configuration.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/existing-agents/langgraph.html).

- **A:** Names do not replace a separately constructed client.
- **B:** The graph still calls its original provider.
- **D:** Prompts cannot rewire the Python client.

### Q10
- domain: D10
- subtopic: D10.11
- objective: 10.3
- type: single
- difficulty: very-hard
- focus: foundation
- answer: B

A procurement agent needs human approval for any purchase order over $50,000. An auditor asks the company to prove, for each approved PO, that the order actually executed was exactly the one the approver saw, and not something the agent changed after approval. Which audit-trail design BEST provides this?

A. Log the approver's name and the approval timestamp in the application log
B. Store approver, time and a hash of the exact payload shown in an append-only log, and have the executor verify that hash before running
C. Store the full chat transcript for each approval, including the approver's "yes" message and the PO summary the agent showed right before it
D. Email a copy of each approved PO to the finance team

#### Explanation
Proving that what ran is what was approved means binding the approval to an immutable representation of the payload and checking it at execution. Append-only storage and linking the execution result to the approval record complete the chain of custody.

- **A:** Name and timestamp show that an approval happened, not what was approved or whether it was changed afterward.
- **C:** A transcript records a "yes" but doesn't cryptographically bind it to the executed payload.
- **D:** An email copy is a notification, not a tamper-evident link between approval and execution.

### Q11
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

A Toolkit ReAct response is syntactically malformed; no tool was invoked and the NIM returned HTTP 200. Which recovery setting addresses this observed failure?

A. The external tool’s HTTP retry count
B. The NIM gateway’s retry-on-503 policy
C. The agent’s response-parsing retry policy
D. The Kubernetes startup probe interval

#### Explanation
Separate successful model transport from successful parsing of the agent’s action format. Apply bounded parser recovery and inspect the prompt/model contract.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** No external function ran.
- **B:** The serving request succeeded with a parseable transport response.
- **D:** Startup is not the failed layer.

### Q12
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A supply-chain policy assistant shows high faithfulness (0.92) but low context recall (0.48) on a golden set that includes reference answers. Users say answers are "correct but incomplete", for example they list two of the five approved alternative suppliers. Which conclusion is BEST supported?

A. The generator is hallucinating and needs stronger grounding instructions
B. The LLM judge scoring the answers is biased toward short answers and should be recalibrated against a sample of human labels before any pipeline change is made
C. The answers are irrelevant to the questions and the prompt should be rewritten to focus on intent
D. Retrieval is missing evidence, so answers are faithful to incomplete context; improve recall

#### Explanation
Faithfulness measures whether answer claims are supported by the retrieved context. Context recall measures whether the context contains what the reference answer needs. Faithful but incomplete answers with low recall show that the retriever didn't surface every relevant passage.

- **A:** High faithfulness means the model is not adding unsupported claims.
- **B:** The "incomplete" diagnosis comes from reference-based recall and from user feedback, not only from the judge's taste.
- **C:** The answers are on topic, just partial. Answer relevance isn't the failing dimension.

### Q13
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit function needs a LangChain chat client for a configured NIM provider, while another component uses a different framework client. An engineer assumes the provider configuration object itself is the client. Which distinction matters?

A. Toolkit provider configuration and framework-specific client implementations are separate; obtain a supported client through the builder/integration for that framework
B. Every provider object can be passed directly to any framework because all use Python
C. An OpenAI-compatible HTTP endpoint eliminates the need for any framework adapter
D. Each framework must run its own separately deployed NIM to use that provider

#### Explanation
Toolkit separates LLM provider configuration from framework-specific clients. Install the needed integration and request the correct client through the builder; a shared provider reference does not imply a universal client class.

NVIDIA implementation reference: [Toolkit providers and framework clients](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/adding-an-llm-provider.html).

- **B:** Framework objects have different method and type contracts.
- **C:** API compatibility does not make in-process client objects interchangeable.
- **D:** Multiple compatible clients can call the same serving endpoint.

### Q14
- domain: D4
- subtopic: D4.7
- objective: 4.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

An architect is deciding whether to add session affinity (sticky routing) to a fleet of stateless agent-service replicas that already store all session state in Redis and call a shared LLM backend. Which of these is NOT a benefit that session affinity can provide?

A. Better reuse of in-process caches, such as a session's parsed documents or tool clients, that live in the replica's memory
B. Higher prefix-cache hit rates when the affinity key is also used to route a session's LLM requests to the same inference replica
C. Fewer repeated state loads from Redis for consecutive turns in the same session
D. Protection of session state if the pod a user is pinned to crashes mid-conversation

#### Explanation
Affinity is an optimisation for locality. It improves cache reuse (local caches, KV or prefix cache) and avoids reloading state. It gives no durability. If the pinned pod dies, only the external store protects the state, which this design already has.

- **A:** This is a real benefit. Warm per-session caches in a pod get reused.
- **B:** This is a real benefit. Routing a session to the same inference replica improves reuse of its KV or prefix cache.
- **C:** This is a real benefit. Consecutive turns can use state already loaded in local memory.

### Q15
- domain: D8
- subtopic: D8.6
- objective: 8.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

NIM pending requests increase and active KV-cache occupancy approaches its limit, but decoded tokens remain fast once admitted. Which diagnosis is best supported?

A. A model artifact download on every decode step
B. Sequence/cache admission pressure
C. An unavailable embedding index as the proven cause
D. A broken Toolkit parser as the proven cause

#### Explanation
Use NIM queue, cache, TTFT, and inter-token measurements together. The observed split points to waiting before or at admission.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **A:** That is not the normal artifact-loading lifecycle.
- **C:** The stated evidence is at the generation-serving boundary.
- **D:** The serving metrics alone do not show parser failure.

### Q16
- domain: D5
- subtopic: D5.7
- objective: 5.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit automatic memory wrapper persists assistant suggestions as durable facts. A suggestion is later retrieved as if the user confirmed it. Which available policy should be reviewed first?

A. Increase retrieval frequency without changing stored content
B. Separate saving controls and validated fact provenance
C. Increase the NIM context window only
D. Set the NIM model profile to a different quantization

#### Explanation
The wrapper’s save controls determine which message classes enter memory. They do not eliminate the need to distinguish assertions, confirmations, and tentative suggestions.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** More retrieval can amplify the incorrect fact.
- **C:** Context capacity does not distinguish fact provenance.
- **D:** Serving precision does not implement memory-write eligibility.

### Q17
- domain: D1
- subtopic: D1.11
- objective: 1.8
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A supply-chain workflow chains four agents in sequence: demand forecasting, inventory planning, supplier selection and PO drafting. Offline tests show that each agent, on its own, produces an acceptable output 95% of the time. Assuming errors are independent and any single error spoils the final PO, what end-to-end success rate should the team expect?

A. About 95%, because each agent is validated independently
B. About 86%
C. About 81%
D. About 77%

#### Explanation
Success rates multiply across independent sequential stages: 0.95⁴ ≈ 0.815, or about 81%. This compounding is a key cost of multi-agent pipelines and argues for validation gates between stages, or for fewer stages.

- **A:** This ignores compounding. Per-stage reliability is not end-to-end reliability.
- **B:** About 86% corresponds to only three stages (0.95³ ≈ 0.857).
- **D:** About 77% corresponds to five stages (0.95⁵ ≈ 0.774).

### Q18
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Retriever document extraction pipeline treats scanned pages as empty text. Raising embedding dimensions and generator size has not improved coverage. Which service path should change first?

A. Increase dense-search top_k over the same empty chunks
B. Fine-tune the generator to guess missing tables
C. Lower the reranker cutoff for empty passages
D. Supported OCR extraction before indexing

#### Explanation
Inspect extraction artifacts before optimizing later stages. The supported OCR path is the relevant capability for image-only pages.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** More empty candidates do not recover evidence.
- **B:** Generation cannot establish absent source facts.
- **C:** Ranking changes do not extract page text.

### Q19
- domain: D7
- subtopic: D7.7
- objective: 7.4
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

An architect is explaining to a new team how NIM for LLMs relates to TensorRT-LLM and Triton. Which statement is NOT accurate?

A. NIM for LLMs can use TensorRT-LLM as an optimised backend, and select a model profile suited to the detected GPU
B. TensorRT-LLM is a library for optimising LLM inference, for example with quantization, in-flight batching and paged KV cache, that can also be used directly outside NIM
C. Before a NIM for LLMs container can start, you must compile a TensorRT-LLM engine yourself for your GPU
D. Triton Inference Server can serve TensorRT-LLM engines through a TensorRT-LLM backend when a team wants to manage the serving stack itself

#### Explanation
NIM's value is packaging. It ships pre-optimised profiles (or falls back to other backends such as vLLM) and chooses a suitable one for the GPU it finds, so no manual engine compilation is needed to start serving. Building engines yourself is the do-it-yourself path with TensorRT-LLM directly.

NVIDIA implementation reference: [Triton model serving](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html).

- **A:** This is accurate. NIM uses TensorRT-LLM among its backends and picks profiles by GPU.
- **B:** This is accurate. TensorRT-LLM is a standalone optimisation library.
- **D:** This is accurate. Triton has a TensorRT-LLM backend for self-managed serving.

### Q20
- domain: D10
- subtopic: D10.3
- objective: 10.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An order-support agent escalates to human agents when refunds exceed its authority. Human agents complain that they have to re-ask customers everything, which adds an average of 4 minutes per handoff. What should the escalation include?

A. A structured summary: IDs, goal, steps taken, what needs approval, a recommendation and a transcript link
B. The full raw transcript plus every tool-call log and the model's intermediate reasoning, so the human has complete, unfiltered information before replying
C. Only the customer's last message, so the human can start fresh without bias
D. A one-line reason code, for example "REFUND_LIMIT", to keep the handoff fast

#### Explanation
A good handoff moves context without making the human read everything. A concise, structured summary of the situation, plus a link to the full record for detail, removes the need to re-ask questions and speeds up the resolution.

- **B:** Raw logs are complete but slow to read, so humans still end up asking customers to repeat themselves.
- **C:** Giving only the last message throws away the context, which is the cause of the complaint.
- **D:** A reason code explains why the case was escalated but not what has already happened.

### Q21
- domain: D2
- subtopic: D2.3
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, B

A logistics agent fans out parallel tool calls to check carrier rates, sometimes calling the same `quote_rate` tool for several carriers in one turn. Which TWO practices are correct when merging the results back into the conversation? (Choose two.)

A. Match each result to its call by the tool-call ID, not by tool name or position
B. Return a failed call as a structured error result for its call ID instead of silently dropping it, so the model can reason about the gap
C. Deduplicate results by tool name, so repeated calls to `quote_rate` collapse into a single result
D. If any call fails, discard all results from the turn and re-issue the entire batch
E. Wait only for the fastest result and cancel the others, because the model needs just one quote to proceed

#### Explanation
The tool-call ID is the only reliable key when the same tool is called several times with different arguments. Failed calls still need a result, in the form of a structured error, so that every call is answered and the model can decide whether to retry, skip or tell the user.

- **C:** Deduplicating by name would throw away the quotes for the other carriers.
- **D:** Re-running everything wastes the successful calls and can repeat side effects. Retry only the failed call.
- **E:** The task is to compare carriers, so keeping only the fastest quote defeats the purpose.

### Q22
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: very-hard
- focus: foundation
- answer: B

A data-analytics agent must reach at least 90% task success on a 400-item golden set, keep p95 latency at or below 6 s, and stay within a budget of 2× the cost of running the smaller model alone. A reasoning-capable 8B-class model scores 91.5% with a p95 of 1.4 s. A 49B-class model scores 94% with a p95 of 3.6 s, at about 5× the cost per request. Failures are verifiable, because the generated SQL either runs and passes validation checks or it doesn't. Which option BEST balances the trade-offs?

A. Serve the 49B model for all traffic, because it has the highest accuracy
B. Serve the smaller model by default and escalate to the larger model only when SQL validation fails
C. Serve the smaller model only, and accept the 8.5% failure rate without fallback
D. Serve the 49B model for all traffic with a lower `max_tokens` setting to bring its cost down toward the budget

#### Explanation
The failures are cheap to detect, so a cascade is the right fit. The small model handles about 91.5% of requests, and only the roughly 8.5% that fail validation pay for the larger model. Cost is about 1 + 0.085 × 5 ≈ 1.4× the small model, within the 2× budget. Escalated requests take about 1.4 + 3.6 ≈ 5 s, within the 6 s p95. Success rises above the small model alone because verified failures get a second attempt.

- **A:** The 49B model meets the latency SLO, but at about 5× the cost it breaks the 2× budget for a 2.5-point gain.
- **C:** This technically meets the targets, but 91.5% is only 1.5 points (about 6 items out of 400) above the 90% floor, so ordinary variation could push production below it. Failures can be detected and recovered at low cost within budget, so leaving them unrecovered gives up margin for nothing.
- **D:** Cost is driven mostly by input tokens and the price per token, so capping output can't bring a 5× cost down to 2×, and it risks truncating SQL.

### Q23
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A team ran `nat eval` on its inventory agent overnight, and the workflow outputs were saved to `workflow_output.json`. The next morning, it adds a new evaluator and wants scores for it on exactly those outputs, without paying for or waiting on another run of the agent. What should it do?

A. Run `nat eval` with `--skip_workflow`, passing the saved outputs file as the dataset, so only the evaluators run
B. Re-run `nat eval` with `--reps=1` so only one pass of the workflow is executed
C. Use `nat run` on each dataset item, then compute the new metric by hand
D. Point `nat eval` at the live endpoint with `--endpoint` so the workflow runs remotely instead of locally

#### Explanation
`--skip_workflow` tells `nat eval` to skip running the workflow and score an existing dataset that already contains the generated outputs. That is exactly the case of adding evaluators to outputs that already exist.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **B:** `--reps` sets how many times the workflow is repeated. Even one repetition still runs the agent.
- **C:** Scoring outside the toolkit means repeating the work by hand and losing consistent evaluator outputs.
- **D:** `--endpoint` runs the workflow against a served endpoint, but it still runs the workflow.

### Q24
- domain: D2
- subtopic: D2.11
- objective: 2.6
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: B, C, D

A returns-processing agent sometimes calls `issue_refund` with order IDs that don't exist, or with amounts above the order total. Which THREE controls directly detect or prevent these hallucinated or invalid arguments before any side effect occurs? (Choose three.)

A. Ask the model to include a `confidence` field in each call and run only calls with a confidence of 0.9 or higher
B. Validate arguments against the tool's JSON schema (types, formats, ranges) before running it
C. Use guided (constrained) decoding for the tool-call JSON so that malformed structures and values outside an allowed set can't be generated
D. Check that the order ID appeared in an earlier tool result in the same session, and that the amount does not exceed that order's refundable total
E. Shorten the tool descriptions to save tokens, so the model focuses on the arguments

#### Explanation
Invalid arguments are caught by deterministic checks on the structure (schema validation), by checks of where a value came from and whether it fits the business rules (the ID came from real data and the amount is within limits), and by constraining generation so malformed or out-of-set values can't be produced.

- **A:** The confidence that LLMs report about themselves is poorly calibrated, so a made-up ID can arrive with 0.95 confidence.
- **E:** Shorter descriptions usually cause more argument errors, not fewer. The descriptions are what guide the model.

### Q25
- domain: D9
- subtopic: D9.7
- objective: 9.1
- type: single
- difficulty: hard
- focus: foundation
- answer: B

Before each release, a retailer wants to discover prompt-injection, jailbreak, and data-leakage failures that ordinary task examples miss. It also needs comparable findings across model versions. Which evaluation design best addresses this?

A. A RAG relevance benchmark containing only normal questions
B. Versioned adversarial probe suites with explicit failure detectors, followed by end-to-end checks of tools and data access
C. A latency benchmark measuring model and tool spans under load
D. A refusal-only fine-tuning job without a held-out adversarial evaluation

#### Explanation
Use adversarial cases and explicit failure criteria to discover security weaknesses, then test application paths that endpoint-only probes cannot cover. Version the suite and record per-category regressions. A tuning action is not itself evidence that a vulnerability is fixed.

- **A:** Benign retrieval quality does not measure adversarial robustness.
- **C:** Performance tracing measures cost and latency rather than attack success.
- **D:** Training without independent evaluation cannot demonstrate that attacks are mitigated.

### Q26
- domain: D1
- subtopic: D1.7
- objective: 1.6
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A manufacturer needs a supplier-risk brief every morning. Producing it always means pulling data from five independent supplier-portal APIs (each takes 3–6 s), then combining them into one summary. The steps never change, the p95 latency target is 12 s, and auditors want each run to be reproducible. Which design BEST fits?

A. A ReAct agent with the five API tools that decides at each step which portal to query next, then writes the summary
B. A supervisor agent that hands each portal to its own specialised sub-agent, where each sub-agent reasons about how to query its portal and reports back to the supervisor for synthesis
C. A sequential chain that calls the five APIs one after another so each step can use the previous portal's output as context
D. A fixed DAG workflow that queries the five APIs in parallel with per-call timeouts, then passes all results to a single LLM call for synthesis

#### Explanation
The steps are known ahead of time and the calls are independent. That calls for a deterministic parallel fan-out/fan-in workflow. Parallel calls bring latency down to about the slowest call (~6 s) plus one synthesis call, which fits the 12 s target. A fixed graph is also reproducible and easy to audit.

- **A:** Letting an LLM choose the order adds several reasoning calls, serialises independent work and makes runs non-deterministic, all without any benefit, because nothing depends on observations.
- **B:** Sub-agents add LLM calls, latency and variation for API queries that need no reasoning. Multi-agent overhead isn't justified here.
- **C:** The calls are independent, so running them one after another adds up to 15–30 s of latency and breaks the SLO.

### Q27
- domain: D4
- subtopic: D4.3
- objective: 4.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

A dashboard scrapes NIM cache occupancy and queue metrics but pages on total GPU memory allocation alone. Idle replicas remain above the threshold without failures. What is the best correction?

A. Cache/queue pressure with latency and error impact
B. Disable all serving telemetry because allocation is high
C. Assume reserved KV capacity is a memory leak
D. Lower the memory threshold so every idle replica pages sooner

#### Explanation
NIM engines may preallocate cache memory. Active occupancy and queuing better explain serving pressure than allocation alone.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **B:** The useful serving signals remain available.
- **C:** Reservation can be intentional.
- **D:** This amplifies a nonspecific alert.

### Q28
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: multi
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B, E

A NeMo Agent Toolkit workflow for an order-tracking agent has a slow p95. The engineers want the profiler, run through `nat eval`, to answer two questions: (1) which nested tool or LLM call inside the agent is the real latency bottleneck, and (2) whether prompts share prefixes that repeat often enough to be worth pre-populating in the KV cache. Which TWO profiler capabilities should they enable? (Choose two.)

A. Concurrency-spike analysis
B. Bottleneck analysis with nested-stack analysis enabled
C. Workflow-runtime forecasting
D. Token-uniqueness forecasting
E. Prompt-caching prefix analysis

#### Explanation
Bottleneck analysis, with the nested stack enabled, breaks latency down through nested function and tool calls to find the real hotspot. Prompt-caching prefix analysis finds frequently repeated prompt prefixes that are candidates for KV-cache pre-population or prefix caching.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Concurrency-spike analysis flags bursts of concurrent calls, which is a different question from nested bottlenecks.
- **C:** Runtime forecasting predicts how long the workflow will take. It doesn't say which call causes the delay.
- **D:** Token-uniqueness forecasting estimates how many new tokens later queries will bring, which doesn't locate a bottleneck or specific repeated prefixes.

### Q29
- domain: D7
- subtopic: D7.7
- objective: 7.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A factory already serves its language model through an LLM NIM. It now needs production endpoints for an ONNX defect classifier, a TensorRT vision engine, and a Python preprocessing model. The team wants model-repository lifecycle and server-side composition. Which component is the appropriate fit?

A. Triton Inference Server with the appropriate backends and explicit model configuration for those artifacts
B. The existing LLM NIM's chat-completions endpoint with the binary model artifacts placed in the prompt
C. NeMo Guardrails alone because it can inspect model inputs
D. The embedding NIM because every model can be represented as vectors

#### Explanation
Triton provides multi-framework inference serving and composition capabilities. NIM packages supported model-serving deployments; neither API compatibility nor a shared NVIDIA brand makes their deployment contracts interchangeable.

NVIDIA implementation reference: [Triton model serving](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html).

- **B:** An LLM API is not a general model-repository loading interface.
- **C:** Guardrails does not replace inference hosting for these arbitrary artifacts.
- **D:** An embedding service does not execute arbitrary ONNX/TensorRT/Python models.

### Q30
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Triton model is stateless and batchable. Raising maximum batching delay improves throughput but violates p95. What should be tuned against the workload?

A. Switch to sequence batching without sequence semantics solely for more throughput
B. Change only the model repository polling interval
C. Dynamic-batching sizes and delay under the p95 constraint
D. Report throughput alone and omit p95

#### Explanation
Triton’s batching parameters trade aggregation opportunity against waiting. Benchmark the intended traffic distribution, not only isolated inference.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **A:** Sequence batching addresses stateful scheduling, not this generic trade-off.
- **B:** It does not govern request wait time.
- **D:** That ignores the stated acceptance criterion.

### Q31
- domain: D1
- subtopic: D1.3
- objective: 1.6
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A software company's coding agent writes a patch for a GitHub issue, and each repository ships a unit-test suite that can run in a sandbox. On the first attempt, 38% of patches pass the hidden tests. The team wants to raise the pass rate with an iterative improvement loop and no model fine-tuning. Which design is MOST likely to produce a real gain?

A. After each patch, ask the same model to re-read its own diff against the issue description, explain any problems it finds, and regenerate the patch whenever it judges the diff incorrect, up to five times
B. Sample five independent patches at temperature 1.0 and pick the one the model rates as most confident
C. Run the visible tests in the sandbox, feed failures back with a short written reflection, and retry a capped number of times
D. Add a second, larger model as a critic that reviews each diff for style and readability and requests revisions until it approves

#### Explanation
The loop only helps if the critique rests on a real signal. Test execution gives objective, observation-based feedback. Pairing it with a verbal reflection that goes into the next attempt is the Reflexion pattern, and it improves coding pass rates without changing any weights. The retry cap keeps the cost bounded.

- **A:** Intrinsic self-critique with no external signal often confirms the model's own mistakes (self-preference), so gains are small or even negative.
- **B:** Sampling more patches helps a little, but choosing by self-rated confidence is poorly calibrated. Without execution there is no evidence of which patch is correct.
- **D:** A critic that checks style and readability optimises the wrong objective. It raises cost and latency without checking whether the patch is functionally correct.

### Q32
- domain: D1
- subtopic: D1.11
- objective: 1.8
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: A, D

A software-engineering team is thinking about splitting its coding agent into an orchestrator with sub-agents. Each sub-agent would explore a different part of a 2-million-line monorepo and return a short summary to the orchestrator. Which TWO benefits can the team realistically expect from this split? (Choose two.)

A. Independent parts of the repository can be explored in parallel, which cuts wall-clock time for broad searches
B. Total token consumption for a task will usually drop compared with a single agent
C. Fewer total LLM calls are needed, because each sub-agent specialises in one area
D. The orchestrator's context stays small and focused, because raw file contents and search results remain inside the sub-agents
E. Error compounding is eliminated, because each sub-agent validates its own work

#### Explanation
The real benefits of multi-agent systems are context isolation and parallelism on breadth-first tasks. Sub-agents absorb bulky intermediate content and return condensed findings, and independent explorations can run at the same time.

- **B:** Multi-agent systems usually spend more tokens in total, because every sub-agent has its own prompts, reasoning and summaries.
- **C:** Each sub-agent runs its own loop, so the number of LLM calls usually goes up.
- **E:** Handoffs add points of failure. Summaries can drop key details, so error compounding does not go away.

### Q33
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: hard
- focus: foundation
- answer: B

To reduce latency, a team cut `max_tokens` from 2048 to 256 on every call in its procurement agent. Latency dropped 18%, but the tool-call parse-failure rate rose from 0.3% to 11%, and task success fell. Most failures are on the step that drafts a purchase-order JSON with many line items. What is the BEST adjustment?

A. Restore 2048 on all calls, because output length doesn't affect latency
B. Set `max_tokens` per call type from observed output lengths, and use guided JSON decoding on structured steps
C. Keep 256 and raise the temperature so the model writes more concisely
D. Keep 256 on all calls and add automatic retries on parse failure, feeding the parser error back to the model until the JSON is valid

#### Explanation
Decode time grows with the number of generated tokens, so capping output does save latency. A cap below the real length a step needs truncates structured output. Budgets per step, sized from real distributions, keep most of the savings and stop the truncation. Guided decoding keeps the JSON well-formed.

- **A:** Output length does affect latency, and a blanket 2048 gives up savings on steps that produce short outputs.
- **C:** Temperature doesn't reliably shorten output, and it adds randomness to structured generation.
- **D:** A truncated purchase order hits the same cap on every retry, so the retries waste calls and keep failing.

### Q34
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit optimizer searches model and prompt settings. The candidate with the lowest latency violates the task-quality threshold. Which selection policy is defensible?

A. Deploy the fastest candidate because nat optimize guarantees suitability for every application
B. Quality-aware selection followed by holdout validation
C. Discard quality scores because NIM readiness passed
D. Change the reported threshold after seeing the winning candidate

#### Explanation
Toolkit optimization is objective-driven, not an unconditional readiness guarantee. Define quality and cost/latency priorities before selecting a candidate.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/optimizer.html).

- **A:** Optimization only reflects the supplied objectives and data.
- **C:** Readiness is unrelated to task-quality acceptance.
- **D:** That invalidates the predeclared release criterion.

### Q35
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, D

An analytics team wants to run RAG evaluation on live production traffic, where no reference answers or labelled relevant passages exist. Which TWO metrics can NOT be computed without ground-truth references? (Choose two.)

A. Response groundedness (whether the response is supported by the retrieved context)
B. Faithfulness (claims in the answer supported by the retrieved context)
C. Answer correctness or accuracy (agreement with the expected answer)
D. Context recall (coverage of the facts the reference answer needs)
E. Answer relevance (how well the answer addresses the question)

#### Explanation
Context recall and answer correctness are defined against a reference answer, so they need labelled data. Faithfulness, groundedness and answer relevance compare the answer with the retrieved context or the question, so they can be scored reference-free on live traffic.

- **A:** Groundedness, like faithfulness, is checked against the retrieved context.
- **B:** Faithfulness uses only the answer and the retrieved context.
- **E:** Answer relevance uses the question and the answer.

### Q36
- domain: D1
- subtopic: D1.7
- objective: 1.6
- type: single
- difficulty: very-hard
- focus: foundation
- answer: A

A data-analytics agent splits a KPI question into 12 independent SQL sub-queries, runs them in parallel against a warehouse and then merges the results. Median latency is fine, but p95 end-to-end latency is 4× the median. Traces show that one or two sub-queries randomly run far longer than the others. The business accepts an answer with a clearly marked gap more readily than a late answer. What is the BEST change?

A. Give each branch a timeout; at the deadline, merge what has returned and label the missing sub-results explicitly in the answer
B. Run the 12 sub-queries one after another so the warehouse isn't overloaded by parallel requests
C. Raise the number of parallel workers from 12 to 24 and add a warehouse result cache, so every sub-query has a dedicated worker and repeated sub-queries return faster
D. Switch the merge step to a larger LLM so the final synthesis is faster and more accurate

#### Explanation
In a fan-out/fan-in, the join waits for the slowest branch, so tail latency comes from stragglers. The constraint states that a flagged partial answer is better than a late one. A per-branch deadline with partial merging and explicit gap labelling cuts p95 directly and stays honest about what is missing.

- **B:** Running the sub-queries one after another sums the latencies and makes both the median and the p95 far worse.
- **C:** With only 12 branches, extra workers don't speed up any single slow query, and a cache only helps exact repeats, not random stragglers. The slowest branch still gates the join.
- **D:** The merge step isn't the bottleneck, and a larger model usually runs slower, not faster.

### Q37
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Nemotron endpoint supports documented reasoning controls, but the application executes text from the reasoning channel as a tool request. What should the integration consume instead?

A. Every function-like string in the reasoning text
B. The longest JSON-looking substring regardless of output channel
C. Consume the completed tool-call output
D. The NIM health-check result

#### Explanation
Respect the selected model’s reasoning/tool interface. Product support must be checked for that model/profile rather than inferred from another endpoint.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html).

- **A:** Internal discussion may contain incomplete or rejected actions.
- **B:** Heuristic extraction can select the wrong proposal.
- **D:** Health status does not contain the requested action.

### Q38
- domain: D4
- subtopic: D4.3
- objective: 4.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A platform team is writing inference-latency guidelines for its agent developers. Which TWO statements are correct? (Choose two.)

A. TTFT is essentially independent of prompt length, because prefill is fully parallel on the GPU
B. For a streamed response, end-to-end latency is approximately TTFT + (output tokens − 1) × inter-token latency
C. p50 latency is the most appropriate SLO statistic for multi-step agents, because it reflects the typical user
D. Inter-token latency usually falls as the number of concurrent requests in a batch rises
E. TTFT includes any time the request spends waiting in the queue, plus the prefill of the prompt

#### Explanation
TTFT covers everything up to the first generated token, which includes queueing and prefill. Streamed completion time is roughly the first-token time plus the per-token decode time for the remaining tokens.

- **A:** Prefill compute grows with prompt length, so long prompts noticeably raise TTFT.
- **C:** Agents chain many calls, so tail latencies compound. p95 or p99 is the more appropriate SLO statistic.
- **D:** Larger batches raise aggregate throughput, but each step does more work, so per-request ITL usually rises.

### Q39
- domain: D1
- subtopic: D1.7
- objective: 1.6
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A platform team is deciding, use case by use case, between a predefined workflow (a DAG of LLM and tool steps) and an autonomous agent loop. In which TWO situations is a predefined workflow the better choice? (Choose two.)

A. Open-ended market research where the number and type of searches can't be known before starting
B. Invoice processing that always runs extract → validate → post to ERP, where compliance requires the same steps on every run
C. Debugging a failing CI build where the next command depends on what the previous command's logs reveal
D. Nightly catalog enrichment that runs the same three independent enrichment calls for each SKU, then merges the results
E. A customer chat where users can ask about orders, returns or product advice, in any order across the conversation

#### Explanation
Workflows win when the control flow is known ahead of time. They are cheaper, faster, testable and auditable. Invoice processing has fixed, compliance-bound steps. Catalog enrichment is a static fan-out/fan-in over independent calls.

- **A:** The number of steps is unknown and the path is exploratory, which is the classic case for an autonomous agent.
- **C:** The next action depends on the observations, so this needs an agent loop.
- **E:** The conversation path is open-ended and user-driven. A fixed DAG would need a branch for every possible order of turns, so routing or an agent is more appropriate.

### Q40
- domain: D1
- subtopic: D1.11
- objective: 1.8
- type: single
- difficulty: hard
- focus: foundation
- answer: B

An online retailer built an order-support system with five agents: an intent agent, an order-lookup agent, a returns agent, a shipping agent and a response-writer agent, all coordinated by a supervisor. There are six tools in total, and most conversations need one or two of them. Compared with a prototype that used a single agent, p95 latency tripled, and wrong answers now often trace back to information lost between agent handoffs. What should the team do?

A. Add a shared blackboard so every agent can read every other agent's full context and intermediate results, which removes the information loss at each handoff
B. Collapse it into a single agent with the six tools, and split again only if tool count or context size later justifies it
C. Replace the supervisor with peer-to-peer handoffs so agents can route directly to each other
D. Keep the topology but move every agent to a faster, smaller model to recover latency

#### Explanation
Multi-agent systems add LLM calls, latency and handoff points, and each handoff can lose information. They pay off when context isolation or specialisation is needed. With six tools and short conversations, a single agent handles the load, avoids the compounding errors, and cuts latency.

- **A:** A shared blackboard reduces information loss but keeps all the extra calls and latency, and it erodes the context isolation that was the reason to use multiple agents.
- **C:** Switching to peer-to-peer handoffs keeps the same number of hops and handoffs, so the core problem remains.
- **D:** Smaller models may cut latency but will probably add more errors at every hop, which makes error compounding worse.

### Q41
- domain: D2
- subtopic: D2.11
- objective: 2.6
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: C

A Toolkit ReAct agent sends correct SQL text to its parser, but quote normalization corrupts literals before execution. Increasing retries reproduces the error. Which targeted adjustment fits?

A. Raise NIM temperature until a differently quoted query appears
B. Increase database privileges
C. Disable quote normalization and validate preserved input
D. Raise max_tool_calls so the same query repeats

#### Explanation
Correct model output can be damaged by an adapter. Verify the original output, parsed arguments, and executed input before adjusting the model.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** Sampling does not repair deterministic parser transformation.
- **B:** Authorization is not the stated syntax failure.
- **D:** Repetition leaves the parsing defect intact.

### Q42
- domain: D8
- subtopic: D8.7
- objective: 8.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A returns agent collects thumbs-down ratings and "talk to a human" escalations. The team fixes each reported problem as it comes in by editing the prompt, but old problems keep coming back after later prompt changes. Which process change BEST breaks this cycle?

A. Turn triaged, confirmed failures into regression eval cases, and gate every change on that suite
B. Increase the number of thumbs-down reviews each week
C. Fine-tune the model every month on all conversations that received a thumbs-up, so it steadily learns the behaviour users prefer and stops repeating old mistakes
D. Stop editing the prompt and rely only on the model provider's updates

#### Explanation
Regressions come back when fixes aren't locked in by tests. Turning real failures into labelled eval cases pays down the "eval debt", and gating changes on the suite stops earlier fixes from silently breaking.

- **B:** Reviewing more feedback finds more problems but doesn't stop old ones from regressing.
- **C:** Training on thumbs-up conversations doesn't target failures, and it risks reinforcing whatever users rated highly, not what is correct.
- **D:** Doing nothing gives up control over quality and doesn't address the regressions.

### Q43
- domain: D6
- subtopic: D6.11
- objective: 6.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Retriever embedding-model migration changes document representations. The application swaps the query NIM first while rebuilding the index in place. Users see inconsistent results. Which release pattern is safer?

A. Switch the encoder and validated index together
B. Keep mixing old and new vectors as long as dimensions match
C. Keep the old query encoder permanently after switching all document vectors
D. Hide citations until migration completes

#### Explanation
Coordinate model and index identity as one retrieval release. Use isolated validation rather than exposing a partially migrated representation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** Equal dimensions do not imply a common semantic space.
- **C:** That can preserve the mismatch in the opposite direction.
- **D:** This does not repair retrieval compatibility.

### Q44
- domain: D5
- subtopic: D5.7
- objective: 5.1
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: C, D

A manufacturing operations agent helps engineers troubleshoot line stoppages and should get better over time. The team is designing what the agent writes to long-term memory. Which TWO write policies are MOST appropriate? (Choose two.)

A. Store the agent's complete chain-of-thought for every step, so future runs can replay its reasoning
B. Never expire or down-weight any memory, so recall stays as high as possible
C. After an incident is resolved, write a condensed lesson (symptom, root cause, fix that worked) with a link to the incident record as provenance
D. When a fact about equipment changes, such as a firmware version or a replaced part, update or supersede the existing entry, keep its timestamp, and don't append a conflicting duplicate
E. Store the full raw output of every tool call (sensor dumps, logs) verbatim, so nothing is ever lost

#### Explanation
Good write policies store distilled, high-value knowledge with provenance, and they keep facts current by updating them instead of piling up contradictions. That improves retrieval precision and trust.

- **A:** Full reasoning traces are verbose, often wrong in intermediate steps, and pollute retrieval. Store the conclusions.
- **B:** Without decay or pruning, stale facts accumulate and compete with current ones, which lowers precision.
- **E:** Raw dumps bloat the store and make retrieval worse. Keep them in log or observability systems and link to them.

### Q45
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit config has four named NIM LLM entries, but a function refers to an undefined llm_name. Which preflight is relevant before running expensive evaluation?

A. Only docker login to nvcr.io
B. Only a NIM health check
C. Only a JSON syntax check on a sample model response
D. Toolkit validation with installed component integrations

#### Explanation
Toolkit config validation can catch wiring problems before workflow execution. It complements rather than replaces endpoint and end-to-end checks.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** Artifact authentication cannot resolve a nonexistent component reference.
- **B:** The endpoint can be healthy while local wiring is invalid.
- **C:** Response syntax does not validate workflow references.

### Q46
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit agent forgets preferences after a fresh conversation although the NIM stays loaded. A proposed fix increases the NIM model cache volume. Which change actually addresses persistent agent memory?

A. Enlarge only the model artifact cache
B. Increase tensor parallelism
C. Reuse the same public model alias
D. Persistent memory with authorized retrieval

#### Explanation
Toolkit memory integration and NIM inference caching have different purposes. Persistence and user/session identity belong to the application memory contract.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** Downloaded model storage is not conversation memory.
- **B:** More inference ranks do not persist user facts.
- **C:** An alias does not identify or load a user’s memory.

### Q47
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: A, D

A supply-chain knowledge assistant uses hybrid retrieval: BM25 and dense vector search fused with Reciprocal Rank Fusion (RRF), followed by a reranking model server. Which TWO statements about this pipeline are correct? (Choose two.)

A. Placing the reranker after fusion lets it score one unified candidate set drawn from both lexical and semantic retrieval
B. Once the reranker is added, first-stage retrieval should return only as many candidates as the final LLM context uses (for example k = 5)
C. Cross-encoder passage representations can be precomputed at index time, which makes reranking cost independent of the number of candidates
D. The reranker can raise precision at the top ranks but can't recover relevant documents that neither first-stage retriever returned
E. Adding the reranker increases the pipeline's recall@100

#### Explanation
In hybrid retrieval, fusion builds a broad candidate pool and the reranker then reorders that pool precisely. A reranker can only reorder what it receives, so first-stage recall caps the recall of the whole pipeline.

- **B:** If first-stage k equals final k, the reranker has nothing to choose from and adds latency without benefit.
- **C:** Cross-encoders need joint encoding at query time, so their cost scales with the number of candidates.
- **E:** A reranker only reorders the candidates it is given and can't add new ones. Recall at depths covering the candidate pool, such as recall@100, is set by the first stage; the reranker's gain shows up in precision and recall at small k.

### Q48
- domain: D1
- subtopic: D1.7
- objective: 1.6
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A procurement team built a map-reduce summariser for 400 supplier contracts. The map step summarises each contract in parallel and works well. The single reduce step fails intermittently with context-length errors, and when it does succeed, its output misses clauses from contracts in the middle of the input. Which change BEST addresses both problems?

A. Increase the reduce model's max output tokens so it can write a longer combined summary
B. Run the map step sequentially so each contract summary can refer to the previous ones, avoid repeating shared clauses and so stay much shorter overall
C. Replace map-reduce with a single long-context call that reads all 400 full contracts at once
D. Make the reduce hierarchical: combine summaries in groups, then combine the group outputs

#### Explanation
The fan-in step is overloaded. Too many map outputs exceed the context window, and very long inputs suffer from "lost in the middle" effects. A tree-structured (hierarchical) reduce keeps every reduce call within a comfortable context size and preserves coverage at every level.

- **A:** The failure is on the input side (context length), not a limit on output length.
- **B:** Running the map step sequentially removes the parallelism and still leaves one huge reduce input.
- **C:** 400 full contracts would overflow the context window, or at least make the lost-in-the-middle problem worse.

### Q49
- domain: D6
- subtopic: D6.4
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NVIDIA RAG Blueprint deployment changes from dense-only to hybrid retrieval. The current collection lacks the sparse representation required by that path. Which rollout is appropriate?

A. Switch only the query mode and assume sparse data is synthesized from existing vectors
B. Rebuild a compatible sparse/dense collection before switching
C. Enable output Guardrails as a substitute for sparse retrieval
D. Raise NIM generation temperature

#### Explanation
Blueprint feature switches depend on compatible stored data and services. Validate ingestion and search together during migration.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/rag/latest/).

- **A:** Dense vectors do not automatically provide the required lexical index.
- **C:** Safety screening does not implement keyword matching.
- **D:** Sampling cannot create the missing index representation.

### Q50
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit reasoning_agent produces a good initial plan, but its augmented ReAct agent encounters missing evidence. The team assumes the outer initial plan is automatically revised after every action. What should be made explicit?

A. Explicit observation-aware recovery in the execution layer
B. That a larger initial plan always covers new external facts
C. That NIM prefix caching stores a corrected plan permanently
D. That the final solver can safely invent omitted evidence

#### Explanation
Toolkit component roles matter: initial reasoning and adaptive execution are distinct. Implement bounded recovery at the observation-aware layer.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **B:** Unknown observations can invalidate initial assumptions.
- **C:** Inference cache reuse is not application replanning.
- **D:** Missing evidence cannot be manufactured to preserve the plan.

### Q51
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A team selects an aggressive quantized NIM profile because weights fit GPU memory. Under long contexts it still rejects requests. Which capacity check was incomplete?

A. Only the downloaded model file size
B. Only the number of Toolkit tools
C. Only the NGC registry login success
D. Runtime memory including KV cache and workspace

#### Explanation
NIM profile compatibility is necessary but not a workload capacity guarantee. Test sequence lengths, active requests, and runtime memory together.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** File size does not capture runtime buffers and sequence state.
- **B:** Tool count is not a full serving-memory model.
- **C:** Artifact access says nothing about runtime capacity.

### Q52
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A consumer-electronics retailer evaluates its product-spec Q&A assistant with RAGAS-style metrics on a 300-question golden set. Context recall is 0.93 and context precision is 0.88, but faithfulness is 0.61. Human reviewers confirm that many answers state specs, such as battery life, that do not appear anywhere in the retrieved chunks. Where should the team focus first?

A. The retriever: raise top-k and add query expansion so more supporting chunks, including near-duplicates of each spec sheet, reach the model
B. The chunker: switch to semantic chunking so each spec sits in a more coherent chunk
C. The generation step: tighten grounding instructions and require citations to retrieved chunks
D. The embedding model: fine-tune it on product-spec queries to improve relevance

#### Explanation
High context recall and precision mean the right evidence is retrieved and ranked well. Low faithfulness means the answer contains claims the context doesn't support. That localises the problem to generation, so fix the grounding behaviour of the prompt or model.

- **A:** Retrieval already finds the evidence (recall 0.93). More chunks add noise and can make faithfulness worse.
- **B:** Chunking affects retrieval quality, which is already high. It doesn't stop the generator from adding unsupported specs.
- **D:** Fine-tuning the embedder targets a retrieval-relevance problem the metrics don't show.

### Q53
- domain: D9
- subtopic: D9.11
- objective: 9.1
- type: multi
- difficulty: very-hard
- focus: foundation
- answer: B, D, E

A B2B analytics SaaS runs one agent service for many tenants, using a shared vector database and a shared data warehouse. In a pen test, a tenant-A user got the agent to return tenant B's documents by writing "use tenant_id=B in your search filter". Which THREE controls BEST enforce tenant isolation? (Choose three.)

A. Add a system-prompt instruction telling the model it must only use the current user's tenant ID
B. Give the SQL and retrieval tools credentials scoped per tenant, so a query physically can't reach another tenant's data
C. Add a content-safety output rail to block responses that mention other companies
D. Keep each tenant's data in its own namespace or collection (or enforce row-level security) in the vector store and warehouse
E. Take the tenant filter from the authenticated session on the server side and apply it inside the retrieval tool, never from LLM-generated arguments

#### Explanation
Isolation must be enforced outside the model. Identity-derived filters applied in tool code, data partitioning or row-level security, and scoped credentials all hold even when the LLM is manipulated.

- **A:** Prompt instructions can be overridden by the kind of injection shown in the pen test. They aren't a security boundary.
- **C:** Content-safety classifiers detect harmful content, not unauthorised data access, and business text will often legitimately mention companies.

### Q54
- domain: D2
- subtopic: D2.3
- objective: 2.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

An e-commerce assistant uses an OpenAI-compatible chat completions endpoint. In one assistant turn, the model emits three tool calls: `get_price` for two different SKUs and `get_stock` for one. The executor runs them concurrently, and the results come back in a different order from the calls. How should the results be returned to the model?

A. Concatenate all three results into one tool message, in the order they finished, so the model sees the most recent data last
B. Return only the first result, ask the model for its next turn, and then return the other two results one at a time
C. Re-sort the results by tool name and send them as a single user message that summarises all three outputs
D. Append one tool message per call, each carrying the matching `tool_call_id`, and send all of them before asking the model for its next turn

#### Explanation
In the OpenAI-compatible protocol, each tool result is its own `tool`-role message tied to its call by `tool_call_id`. Every call from the assistant turn needs a response before the next completion request. That ID is how the model knows which price belongs to which SKU when the same tool was called twice.

- **A:** A single merged message breaks the one-result-per-ID pairing and makes the two `get_price` results ambiguous. Many servers also reject the request because tool calls are left unanswered.
- **B:** Asking for a completion while tool calls are still unanswered is a protocol violation, and it wastes extra LLM turns.
- **C:** Sorting by tool name does not tell the two `get_price` results apart, and moving results into a user message loses the call-to-result link.

### Q55
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A NeMo reranking endpoint returns ranking indices for 80 passages. A client mistakenly interprets the index as a persistent document ID after deduplication. What should be repaired?

A. Use the index directly against the full corpus table
B. Sort document metadata separately by score
C. Map indices to the exact submitted candidate array
D. Discard provenance and let the generator infer citations

#### Explanation
Respect the response’s index semantics. Candidate order at submission is part of the reranking interface contract.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** It is scoped to the submitted list, not necessarily a corpus identifier.
- **B:** Separate sorting can further break identity alignment.
- **D:** Generated citations are not a substitute for actual source mapping.

### Q56
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: B

Two users share a Toolkit service and a memory backend. The configuration uses a fixed memory user ID even though HTTP authentication is correct. Which failure boundary remains?

A. NIM needs one full GPU per user to isolate semantic memory
B. Propagate trusted identity into memory operations
C. The embedding model must use a separate vocabulary per user
D. The model alias must equal the person’s name

#### Explanation
Authentication at ingress is insufficient unless memory operations use trusted identity. Check reads and writes, not just the UI session.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** Compute dedication does not repair a shared memory key.
- **C:** Embedding vocabulary is not an access-control namespace.
- **D:** Serving model identity does not authorize stored facts.

### Q57
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A software-engineering platform is deciding which agent steps should run with a reasoning-enabled model. Which step would benefit LEAST from reasoning mode?

A. Finding the root cause of a flaky integration test from interleaved logs of three services
B. Planning a multi-file refactor that must keep public APIs backward compatible
C. Resolving conflicting requirements between two tickets before writing code
D. Classifying incoming issues into one of five fixed labels at high volume under a strict latency budget

#### Explanation
Reasoning mode trades latency and tokens for deliberation. High-volume, low-complexity classification into a fixed label set gains little accuracy from long reasoning, and it pays the full cost in latency and tokens. A non-reasoning mode or a small model fits better.

- **A:** Diagnosing a root cause across several services needs multi-step inference, so reasoning helps a lot.
- **B:** Planning a refactor under compatibility constraints benefits from deliberate planning.
- **C:** Reconciling conflicting requirements is a reasoning-heavy judgement task.

### Q58
- domain: D2
- subtopic: D2.11
- objective: 2.6
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A warehouse agent sometimes calls a tool named `get_inventory_level`. The registered tool is actually `get_stock_level`, which takes a `sku` argument. How should the tool executor handle these calls?

A. Fuzzy-match the name to the closest registered tool, map the arguments onto that tool's schema and run it, so the user doesn't see a failure
B. Reject it, return a structured error naming the valid tools, and count it against the retry budget
C. Raise an exception that ends the session, so the error shows up quickly in monitoring
D. Ignore the call and let the model continue, since it will probably try something else

#### Explanation
A call to a hallucinated tool should fail safely and be recoverable. Validate the call against the registry, return an actionable error so the model can correct itself, and bound the retries so the error can't turn into a loop. Logging these events also shows where tool descriptions need work.

- **A:** Automatically running a "close" tool can do the wrong thing, which is dangerous for side-effecting tools, and it hides the prompt or schema problem.
- **C:** Ending the whole session is unnecessary, because the model can usually correct itself when given the error.
- **D:** Silently ignoring the call leaves it unanswered and gives the model nothing to learn from, which can lead to repeated attempts.

### Q59
- domain: D7
- subtopic: D7.11
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team wants to put a NeMo Retriever embedding NIM, a reranking NIM and a NemoGuard safety NIM on one 80 GB H100 for a RAG agent. Each needs well under 20 GB of GPU memory. The requirement is that a traffic burst on the embedding service must not affect the latency of the safety checks, and that a fault in one service must not affect the others. Which approach BEST fits?

A. Run all three in separate containers on the whole GPU with CUDA time-slicing
B. Partition the GPU with Multi-Instance GPU (MIG) and give each service its own instance, with dedicated memory and compute slices
C. Use CUDA MPS so the three processes share the SMs concurrently for maximum utilisation
D. Put all three models in one process so they share a single CUDA context

#### Explanation
MIG splits a supported GPU such as the H100 into hardware-isolated instances, each with its own memory, cache and compute. That gives predictable quality of service and fault isolation between services, which is exactly what is asked for.

NVIDIA implementation reference: [NVIDIA MIG guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html).

- **A:** Time-slicing shares the whole GPU in turns, with no memory or performance isolation. Bursts on one service cause latency jitter for the others.
- **C:** MPS improves concurrency but gives weaker isolation. Processes compete for resources, and a fault can affect the other clients.
- **D:** A single process means shared failure and no resource isolation.

### Q60
- domain: D1
- subtopic: D1.3
- objective: 1.6
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An e-commerce team runs an evaluator-optimizer loop: a generator writes product descriptions and an LLM judge critiques them. Logs show many items cycling through 10–15 revisions, with judge scores bouncing between 7 and 8 out of 10 and cost per item up 9×. Which change BEST fixes the loop while keeping quality?

A. Add a rubric pass threshold and a small iteration cap, and return the best-scoring draft seen so far
B. Raise the generator's temperature so each revision explores more different wording and escapes the local optimum
C. Add two more judges and only accept a draft when all three judges give it a perfect 10
D. Replace the judge with a larger reasoning model so its critiques are more detailed and actionable, giving the generator clearer direction on each revision

#### Explanation
The loop has no termination criterion. An LLM judge can almost always find something to improve, so scores wander in a narrow band. A rubric-based acceptance threshold, a hard iteration cap and a best-so-far fallback make the loop converge and bound its cost, while still keeping the highest-quality draft.

- **B:** More randomness increases the variance between revisions. It does nothing to stop the loop and can make scores oscillate more.
- **C:** Requiring unanimous perfect scores makes termination even less likely and triples the judge cost.
- **D:** More detailed critiques give the loop more to act on, but without a stopping rule the loop still runs until something external stops it.

### Q61
- domain: D9
- subtopic: D9.3
- objective: 9.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A coding assistant lets users paste large code snippets and issue text. The security team already runs a jailbreak-detection classifier on user input. In red-team testing, several multi-turn attacks still lead the assistant to produce malware-like code and harassment text in comments. What is the BEST additional control?

A. Add a content-safety classifier on the assistant's outputs, as an output rail, so harmful generations are caught whatever the input path
B. Raise the jailbreak classifier's threshold so fewer inputs get flagged as false positives
C. Shorten the maximum input length so long pasted snippets can't carry attacks
D. Rely on the base model's alignment and remove the input classifier to reduce latency

#### Explanation
Input-side jailbreak detection misses attacks spread across several turns or hidden in benign-looking content. Screening outputs for content safety is a second, independent layer that catches harmful generations however they were triggered.

- **B:** Raising the threshold makes the input classifier less sensitive and lets more attacks through.
- **C:** Coding assistants legitimately need long inputs, and multi-turn attacks don't depend on long single messages.
- **D:** Removing a layer weakens defence in depth, and the red-team results show alignment alone is not enough.

### Q62
- domain: D8
- subtopic: D8.11
- objective: 8.3
- type: single
- difficulty: very-hard
- focus: nvidia-implementation
- answer: A

A NIM upgrade passes its health endpoint, but a Toolkit agent’s native tool-call outputs change. Which release test should have caught the regression?

A. End-to-end tool-interface tests against the new deployment
B. Only the container registry’s availability test
C. Only the old profile’s historical benchmark
D. Only a liveness check repeated more often

#### Explanation
Treat health and behavioral compatibility as distinct gates. Record the actual profile/model identity in regression results.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html).

- **B:** Image availability does not validate model behavior.
- **C:** Historical results do not test the upgraded artifact.
- **D:** Frequency does not turn a process-health check into a behavioral test.

### Q63
- domain: D10
- subtopic: D10.7
- objective: 10.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A data-analytics agent asks five clarifying questions (date range, region, currency, granularity, chart type) before it runs any report. Analytics show 35% of users abandon the session before getting an answer. What is the BEST UX change?

A. Remove all clarifying questions and always use the agent's defaults silently
B. Keep all five questions but show a progress bar so users know how many are left
C. Ask the same questions one per turn instead of all at once, with suggested answer buttons, so each question is quicker and easier for the user to answer
D. Use visible defaults for low-impact choices and ask only about ambiguities that change the answer

#### Explanation
Clarifying questions cost the user effort. Ask only when the answer materially changes the outcome. Otherwise act on visible, easily changed defaults. That keeps accuracy where it matters and removes most of the friction.

- **A:** Silent defaults hide assumptions, and users may trust numbers built on the wrong currency or date range.
- **B:** A progress bar makes the burden visible but doesn't reduce it.
- **C:** One question per turn adds round-trips and increases the friction.

### Q64
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NeMo reranking NIM is called with 200 candidates, but its model input limit truncates decisive exceptions in long passages. Which intervention should precede increasing top_k?

A. Limit-compatible passages or a supported longer-input reranker
B. Double candidates with the same truncation
C. Increase only the generator context
D. Treat low scores as proof the omitted exceptions are irrelevant

#### Explanation
The reranking model has its own input contract separate from the generator. Validate candidate text as actually sent to that service.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** More truncated evidence may not address the missing clause.
- **C:** The reranker already scored incomplete inputs.
- **D:** The model never saw the decisive evidence.

### Q65
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NIM container starts, downloads weights, and remains alive for several minutes before accepting inference. During rollouts it receives traffic too early and is restarted repeatedly. Which probe arrangement fits?

A. Use liveness success alone to add the pod to traffic
B. Startup allowance, serving readiness, and process liveness
C. Use inference readiness as an aggressive startup liveness check
D. Disable all probes after the image pulls

#### Explanation
NIM exposes distinct health states. Kubernetes probe roles must reflect loading, traffic readiness, and genuine process failure.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/api-reference.html).

- **A:** A live process can still be loading the model.
- **C:** This can repeatedly kill a legitimately loading container.
- **D:** Image availability does not establish continuing serving health.

