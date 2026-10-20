---
id: bank-D04
title: "D4 Question Bank"
theme: "Deployment and Scaling — intermediate to hard"
---

### Q1
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

An engineer logs in to `nvcr.io` with an NGC API key and pulls an LLM NIM image without errors. She then starts it with `docker run --gpus all -p 8000:8000 -v ~/.cache/nim:/opt/nim/.cache <image>`. The container exits during startup with an authentication error while fetching the model manifest. What is the BEST fix?

A. Repeat `docker login nvcr.io` with the `$oauthtoken` username, because the registry session has expired
B. Pass the key to the container with `-e NGC_API_KEY`
C. Add an `Authorization: Bearer <NGC key>` header to the agent's inference requests to the NIM
D. Set `NIM_MODEL_PROFILE` to a profile ID so the NIM skips the manifest lookup and starts directly

#### Explanation
Two credentials are involved. The image pull used the key through `docker login`, and that step worked. The model artifacts are downloaded by the running container, which needs `NGC_API_KEY` in its own environment. The `docker run` command above does not pass it.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** The image already pulled successfully. The registry login is not what fails, because the failure happens inside the running container.
- **C:** Inference requests to a local NIM do not carry the NGC key. The failure also happens at startup, before any request arrives.
- **D:** A profile ID picks which artifacts to use. The NIM still has to download them when they are not already in the cache.

### Q2
- domain: D4
- subtopic: D4.3
- objective: 4.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

NIM GPU memory allocation is high even at idle, while gpu_cache_usage_perc rises and falls with active requests. Which interpretation is appropriate?

A. High allocated memory alone proves a leak
B. Cache occupancy is the percentage of CPU used
C. Reserved memory and active cache occupancy differ
D. Model weights are unloaded whenever no requests run

#### Explanation
Distinguish allocated device memory from use of the reserved cache by active sequences. Combine NIM cache/queue metrics with latency before diagnosing capacity.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **A:** Inference engines can intentionally preallocate memory.
- **B:** It describes the serving cache rather than CPU demand.
- **D:** Many serving configurations retain loaded weights and reserved buffers.

### Q3
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A company's GPU fleet has three node pools: A10G (Ampere), L4 (Ada Lovelace) and H100 (Hopper). The team wants to run an FP8-quantized NIM profile to cut weight memory roughly in half. On which pools can the FP8 profile use native FP8 Tensor Core support?

A. Only the H100 pool, because native FP8 Tensor Core support first arrived with the Hopper generation
B. All three pools, because Ampere emulates FP8 in software at the same speed
C. None of them, because FP8 inference needs Blackwell-generation GPUs
D. The L4 and H100 pools; the A10G pool needs a BF16/FP16 or integer-quantized profile

#### Explanation
Ada Lovelace (L4, L40S) and Hopper (H100, H200) both have FP8 Tensor Cores, and Blackwell has them too. Ampere (A10G, A100) does not. NIM auto-selects profiles per GPU, so the A10G pool gets a different precision.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Ada-generation GPUs such as the L4 also support FP8, so leaving them out is wrong.
- **B:** Ampere has no native FP8 path, so no emulation delivers the same speed-up.
- **C:** Blackwell adds FP4 formats such as NVFP4. FP8 support predates it.

### Q4
- domain: D4
- subtopic: D4.7
- objective: 4.1
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: A, C

A team is making its agent service stateless so any replica can serve any turn. Which TWO placements of state are appropriate? (Choose two.)

A. Per-session conversation state in Redis, keyed by session ID, with a TTL that matches the session inactivity timeout
B. Checkpoints for multi-hour agent jobs in a Redis instance that has persistence disabled, since Redis is fast
C. Large tool artifacts (generated PDFs, repository snapshots) in object storage, with only references kept in the session state
D. Conversation state on the pod's local filesystem, because it survives container restarts
E. Conversation history kept only in the inference server's prefix/KV cache, which removes the need for an external store

#### Explanation
Fast, expiring session state belongs in a shared cache such as Redis with TTLs. Large binary artifacts belong in object storage, referenced by key, so session records stay small and cheap to load on every turn.

- **B:** Long-running checkpoints must be durable. A volatile Redis instance loses them on a restart or failover.
- **D:** Pod-local storage disappears when the pod is rescheduled or scaled in, and other replicas cannot read it.
- **E:** The KV cache is a best-effort accelerator. It is evicted under memory pressure and is not a system of record.

### Q5
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A NIM image pulls successfully from nvcr.io, but its container cannot authenticate when downloading model assets. Which credential boundary was missed?

A. An appropriate NGC_API_KEY inside the container
B. The GPU device plugin must store the registry password in GPU memory
C. Every prompt needs the NGC key as system text
D. The vector database must log in to nvcr.io

#### Explanation
Registry authentication and in-container model download authentication are separate steps. Pass credentials through the supported secret mechanism.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/getting-started.html).

- **B:** Device allocation does not authenticate artifact downloads.
- **C:** This leaks a secret and does not configure artifact retrieval.
- **D:** The database is not the component fetching model assets.

### Q6
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A NIM cache volume survives pod restarts, but startup still reports permission denied writing artifacts. What deployment contract should be checked?

A. The model’s top_p value
B. The agent’s max_tool_calls
C. The mounted cache path’s runtime-UID permissions
D. The reranker’s relevance cutoff

#### Explanation
Persistence alone does not make a cache usable. The configured path must resolve to a writable mount under the image’s runtime identity.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/getting-started.html).

- **A:** Sampling parameters do not grant filesystem access.
- **B:** Agent limits do not repair a container mount.
- **D:** Retrieval thresholds are unrelated to artifact writes.

### Q7
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

In Triton, a stateless model supports batching and requests arrive independently. The team wants the server to combine requests into inference batches. Which scheduler is appropriate?

A. The sequence batcher solely to combine unrelated stateless requests
B. Triton dynamic batching
C. The model repository poller
D. A Toolkit router agent

#### Explanation
Triton dynamic batching combines compatible stateless requests. Tune queue delay and batch sizes against latency requirements.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **A:** Sequence batching serves stateful request sequences.
- **C:** Repository polling manages model versions, not request batching.
- **D:** An agent router is not Triton’s inference scheduler.

### Q8
- domain: D4
- subtopic: D4.8
- objective: 4.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A NIM deployment supports multi-LoRA and has compatible adapters in NIM_PEFT_SOURCE. A Toolkit router must select a tenant adapter. Which request field identifies the intended served adapter?

A. The supported adapter identifier in the model field
B. The request’s max_tokens field
C. The /v1/health/ready path suffix
D. The MCP tool description

#### Explanation
Supported multi-LoRA configurations expose adapter selection through the model interface. Bind adapter identity from trusted routing policy and verify deployment-specific names.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **B:** This controls generation budget, not adapter identity.
- **C:** Readiness paths do not select inference adapters.
- **D:** Tool metadata is not the NIM model selector.

### Q9
- domain: D4
- subtopic: D4.10
- objective: 4.2
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: B, E

A team is running a canary of a new agent release (new prompt and tool descriptions, same model). Which TWO signals should gate promotion of the canary? (Choose two.)

A. Average GPU utilization of the model server pods serving the canary
B. Task success rate (or rubric-graded outcome) of the canary compared with the baseline on comparable traffic
C. Number of lines changed in the prompt diff, as a measure of release risk
D. Average response length, since longer answers suggest more thorough reasoning
E. Tool-call error rate and tokens (cost) per task compared with the baseline

#### Explanation
Agent releases often fail silently: HTTP 200 responses with worse outcomes, more failed tool calls, or runaway steps. Promotion gates therefore compare outcome quality and behavioural/cost signals against the baseline.

- **A:** GPU utilization reflects shared infrastructure load, not whether the new prompt behaves better.
- **C:** Diff size is a planning heuristic, not an observed outcome.
- **D:** Length is not quality, and longer outputs usually cost more.

### Q10
- domain: D4
- subtopic: D4.11
- objective: 4.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A support team compares two models for a refund agent. Model A costs $0.020 per task in tokens and resolves 90% of tasks. Model B costs $0.008 per task and resolves 70%. Every unresolved task goes to a human agent at a cost of $1.50. Which model is cheaper in expected cost per task, and by how much?

A. Model B, at $0.008 versus $0.020 per task
B. Model A, at about $0.17 versus about $0.46 per task
C. Model B, at about $0.011 versus about $0.022 per successful task
D. They cost the same once failures are retried on the same model

#### Explanation
Expected cost = token cost + failure rate × escalation cost. A: 0.020 + 0.10 × 1.50 = $0.17. B: 0.008 + 0.30 × 1.50 = $0.458. The cost of failure dominates the token cost, which is common for agents.

- **A:** This compares token cost only and ignores the cost of unresolved tasks.
- **C:** Dividing token cost by success rate still leaves out the $1.50 human cost of each failure.
- **D:** The stem says failures go to humans. Retries would also add token cost, not equalize it.

### Q11
- domain: D4
- subtopic: D4.6
- objective: 4.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A TensorRT-LLM deployment uses tensor parallelism across GPUs connected by a slow inter-node network, despite fitting within one NVLink-connected node. Which placement should be benchmarked first for latency?

A. Spread every adjacent rank across the slowest links
B. Set each rank to a different unrelated model
C. A local fast-interconnect tensor-parallel group
D. Replace tensor parallel communication with MCP tool calls

#### Explanation
Tensor parallelism requires frequent communication. Hardware topology affects the latency benefit and should guide rank placement.

NVIDIA implementation reference: [Official component documentation](https://nvidia.github.io/TensorRT-LLM/).

- **A:** Tensor parallel collectives can make communication dominate.
- **B:** Ranks must participate in the same model computation.
- **D:** MCP is not the inference collective transport.

### Q12
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A hospital prototyped a discharge-summary agent against hosted endpoints on build.nvidia.com. Policy says patient data may not leave the hospital's data centers. What is the MOST appropriate production deployment?

A. Keep the hosted endpoints but remove identifiers with regular expressions before each call
B. Keep the hosted endpoints and reach them over a dedicated site-to-site VPN, so all traffic between the hospital and the provider is encrypted end to end
C. Fine-tune a smaller model and keep calling the hosted endpoint for the harder cases
D. Self-host the same models as NIM containers on the hospital's GPU servers and repoint the agent's client

#### Explanation
Data residency is the binding constraint. NIM containers run the same model families on premises and expose the same OpenAI-compatible API, so the agent keeps its client code and changes only configuration, while data stays in the hospital.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Regex de-identification misses free-text identifiers, and clinical content still leaves the premises.
- **B:** A VPN encrypts traffic in transit, but the data is still processed off-site.
- **C:** Hard cases would still send patient data to an external service.

### Q13
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

An LLM NIM container runs with `-u $(id -u)` and a host directory mounted at `/opt/nim/.cache`. An administrator created the directory as root. The container fails at startup with "permission denied" when it tries to write model files to the cache. What is the BEST fix?

A. Make the host cache directory writable by the container's UID (create it as that user, or `chown` it)
B. Run the container with `--privileged` so it can write to any mounted path
C. Set `NIM_CACHE_PATH` to `/tmp/nim` inside the container so the model files are written to container-local storage that the NIM user always owns
D. Remove the volume mount and let the NIM use its image-internal cache directory

#### Explanation
The NIM process runs as the UID passed with `-u`. It needs write access to the mounted cache, which NVIDIA's examples ensure by creating the host cache directory as the invoking user. Fixing ownership keeps the cache persistent and the container unprivileged.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** `--privileged` grants device and kernel capabilities far beyond what is needed. It is a security regression for a file-permission problem.
- **C:** This starts the container, but the cache becomes ephemeral, so every restart downloads the model again.
- **D:** Same problem as C: without a persistent mount, the cache is lost with the container.

### Q14
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A NIM deployment pins a profile identifier copied from another GPU type and fails before serving. Which discovery step should precede repinning?

A. Copy the old identifier into model_name as well
B. Increase the application retry budget
C. Set the agent temperature to zero
D. Profile discovery on the target hardware

#### Explanation
Profile selection depends on actual hardware and model/backend support. Use the NIM profile-discovery workflow on the target environment.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** Duplicating an incompatible ID does not fix compatibility.
- **B:** Repeated requests cannot start an incompatible engine.
- **C:** Sampling has no effect on profile loading.

### Q15
- domain: D4
- subtopic: D4.9
- objective: 4.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A nightly enrichment job runs 20 agent workers against a hosted model API that allows 40 requests per minute per key. The workers send requests as fast as they can, get many HTTP 429 responses, and retry immediately. The job takes hours longer than planned. What is the BEST change?

A. Rotate requests across several API keys from different team accounts so the effective limit is multiplied by the number of keys
B. A shared client-side token bucket at ~40 RPM across all workers, plus `Retry-After` handling with jittered backoff
C. Increase the number of workers so more requests are in flight when the limit resets
D. Raise the client timeout so fewer requests are abandoned and retried

#### Explanation
Once the limit is known, pacing on the client side keeps the job at the maximum allowed rate without wasting calls on rejections. A shared limiter is needed because each worker alone cannot see the aggregate rate. `Retry-After` and jitter handle any remaining 429s without synchronized retry waves.

- **A:** Getting around provider limits with extra keys typically violates the terms of service, and it does not fix the retry storm.
- **C:** More workers produce more 429s. The bottleneck is the provider limit, not local parallelism.
- **D:** 429s return immediately. Timeouts are not the problem.

### Q16
- domain: D4
- subtopic: D4.6
- objective: 4.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

Speculative decoding is proposed for a supported TensorRT-LLM stack. A draft model is fast but rarely agrees with the target on domain terminology. What determines whether it helps?

A. The draft model’s training loss alone
B. The number of Toolkit registered tools alone
C. Draft acceptance relative to draft/verification overhead
D. Whether the draft and target have identical GPU memory footprints

#### Explanation
Speculative methods verify draft proposals with the target. Low acceptance can erase the expected gain; benchmark the supported implementation and actual workload.

NVIDIA implementation reference: [Official component documentation](https://nvidia.github.io/TensorRT-LLM/).

- **A:** Training loss does not measure serving acceptance or overhead.
- **B:** Tool count does not establish decoding speedup.
- **D:** Identical memory size is not the performance criterion.

### Q17
- domain: D4
- subtopic: D4.8
- objective: 4.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

To save cost, a team added a router in front of its models: a call to a 70B LLM classifies each request as "simple" or "complex" before dispatching it to a small or a large model. The router adds about 900 ms to every request, and simple requests are now slower end to end than before routing. What is the BEST fix?

A. Replace the LLM router with a lightweight classifier (small fine-tuned or embedding-based) validated on labeled intents
B. Cache router decisions by exact request text so repeated requests skip classification
C. Send every request to both the router and the large model in parallel, and cancel the large model if the router says "simple"
D. Remove routing and send everything to the small model, escalating when users complain

#### Explanation
A router must be much cheaper and faster than what it saves. Classifying intent is a narrow task where a small classifier is accurate at a few milliseconds of latency, which keeps the routing benefit.

- **B:** Natural-language requests rarely repeat exactly, so the hit rate is low.
- **C:** Starting the large model on every request gives up most of the cost savings and adds load.
- **D:** User complaints are a late, costly and biased escalation signal, and quality drops for complex requests.

### Q18
- domain: D4
- subtopic: D4.11
- objective: 4.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A team switched its agent's planner to a reasoning model. The cost estimate assumed the same number of output tokens per call as before (about 300), but the first monthly bill for the planner is about 5× the estimate. Input tokens match the estimate. What is the MOST likely cause?

A. Reasoning models use a different tokenizer that splits the same text into five times as many input tokens
B. Streaming responses are billed per chunk rather than per token
C. The system prompt is re-sent more often with reasoning models
D. The model generates thinking tokens before its final answer, and they are produced (and billed) as output tokens

#### Explanation
Reasoning models spend test-time compute as generated tokens. Those tokens count as output even when the client hides them. Estimates must include a reasoning budget per call, or cap it with the model's reasoning controls.

- **A:** The stem says input tokens match the estimate, which rules out a tokenizer effect on inputs.
- **B:** Billing is per token, not per network chunk.
- **C:** Re-sent prompts would show up as extra input tokens, which the stem rules out.

### Q19
- domain: D4
- subtopic: D4.2
- objective: 4.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A cluster runs NIM Operator but has no usable NVIDIA device plugin/GPU infrastructure. NIMService pods request GPUs and remain Pending. Which distinction matters?

A. NIM Operator converts CPU resources into CUDA devices
B. Compatible GPU drivers and device resources in the cluster
C. A ready NIMCache allocates GPU drivers to nodes
D. Setting model_name allocates a GPU node

#### Explanation
Model service orchestration depends on the underlying Kubernetes GPU stack. Inspect node/device readiness and scheduling capacity before changing serving settings.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim-operator/latest/).

- **A:** It cannot create missing physical GPU resources.
- **C:** Artifact caching does not install the full GPU runtime stack.
- **D:** Model identity is not node provisioning.

### Q20
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: C, D

An agent was moved to an air-gapped on-prem cluster. The model server serves normally from a pre-staged cache. However, the code-execution tool fails on `pip install pandas`, and the `web_search` tool times out on every call. Which TWO actions are appropriate? (Choose two.)

A. Give the sandbox a NAT gateway limited to the Python package index
B. Increase the tool timeout to five minutes so slow searches can complete
C. Pre-build the sandbox image with the required packages, or point pip at an internal package mirror
D. Replace `web_search` with a search tool over an approved on-prem corpus, and update the tool list and prompts so the agent does not plan around unreachable tools
E. Set `NGC_API_KEY` in the sandbox so pip can authenticate through NGC

#### Explanation
In an air gap, every runtime dependency has to be satisfied inside the boundary. Packages are baked into images or served from internal mirrors, and tools that need the internet are removed or replaced. The agent's tool manifest has to reflect what is actually reachable.

- **A:** Any egress path breaks the air-gap requirement.
- **B:** No timeout can reach an unreachable network.
- **E:** The NGC key authorizes NGC downloads. It has nothing to do with pip, and there is no route out anyway.

### Q21
- domain: D4
- subtopic: D4.2
- objective: 4.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team autoscales an LLM NIM with an HPA on `gpu_cache_usage_perc`, exposed through Prometheus Adapter, with an `AverageValue` target of `75`. During a peak the KV cache is nearly full and requests queue, but the HPA never scales. `kubectl describe hpa` shows the current value as `970m` against the target of `75`. What is the root cause?

A. Prometheus Adapter can expose counters but not gauges, so the HPA sees a stale value
B. The HPA also needs a CPU metric, because custom metrics are only evaluated together with a resource metric
C. The metric is a 0–1 fraction (1 = 100%), so 0.97 can never reach 75; the target should be about 0.75
D. The NIM Operator ignores custom metrics unless `spec.replicas` is also set on the NIMService

#### Explanation
NIM reports KV-cache usage as a 0–1 fraction ("1 means 100 percent usage"). `970m` is Kubernetes notation for 0.97. A target of 75 can never be reached, so the HPA sees no pressure. Setting the target in the metric's own units (such as `750m`) fixes scaling.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Gauges are exposed normally, and the HPA is clearly reading a live value (970m).
- **B:** An HPA can scale on a custom metric alone.
- **D:** The NIM Operator docs say `spec.replicas` cannot be set when HPA scaling is enabled, and it does not gate custom metrics.

### Q22
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Triton stateful model receives multi-request sessions whose hidden state must remain associated with the correct sequence. Which serving mechanism fits?

A. Dynamic batching without sequence metadata
B. A shared model repository folder named after the user
C. Only a larger max_batch_size
D. Sequence batching with sequence lifecycle metadata

#### Explanation
Triton’s sequence scheduler coordinates stateful sequences. Sequence identity and lifecycle metadata are essential to correct scheduling.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **A:** It does not preserve the requested stateful sequence contract.
- **B:** File names do not associate live requests with state.
- **C:** Batch capacity does not identify sessions.

### Q23
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

Fourteen agent microservices hard-code the model name that an LLM NIM returns from `/v1/models`. When the platform team swaps in a different model, every agent gets "model not found" errors until its configuration is edited and redeployed. The team wants future model swaps to need no agent changes, while each release still records exactly which model it serves. What is the BEST approach?

A. Set `NIM_SERVED_MODEL_NAME` to a stable alias that agents use, and record the real model and image version in the release manifest
B. Have each agent call `/v1/models` at startup and use the first model in the list
C. Set `NIM_MODEL_PROFILE` to the same profile ID across model versions so the name stays constant
D. Put a reverse proxy in front of the NIM that rewrites any unrecognized model name in the request body to whichever model is currently loaded

#### Explanation
`NIM_SERVED_MODEL_NAME` overrides the model name the API exposes. A stable alias decouples agent configuration from the model underneath, and the release manifest keeps traceability and rollback explicit.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** `/v1/models` can list LoRA adapters alongside the base model, so "first entry" is ambiguous, and the chosen model changes silently.
- **C:** Profile IDs identify model-specific engine/precision combinations. They are not portable across models, and they do not set the API name.
- **D:** Silently rewriting unknown names hides real configuration mistakes and destroys traceability.

### Q24
- domain: D4
- subtopic: D4.3
- objective: 4.3
- type: single
- difficulty: hard
- focus: foundation
- answer: B

An agent task makes 10 sequential LLM calls. Latencies are roughly independent, and each call has a 1% chance of exceeding that call type's p99 latency. About what fraction of tasks include at least one call slower than its p99?

A. About 1%
B. About 10%
C. About 0.01%
D. About 50%

#### Explanation
P(at least one tail call) = 1 − 0.99¹⁰ ≈ 9.6%. Tails compound across chained calls. This is why agent SLOs are set on per-call p99/p99.9 and on the end-to-end task latency, not on per-call medians.

- **A:** This assumes the per-call tail probability carries over unchanged to the whole task.
- **C:** 0.01 × 0.01 is roughly the chance that two specific calls are both slow. The question asks about any one of ten.
- **D:** Half of tasks would need a per-call tail probability of about 7%.

### Q25
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

An LLM NIM offers an FP8 profile. The deployment is moving between GPU generations. What must be established before using that profile?

A. Only that FP8 weights use fewer bits than BF16
B. GPU architecture and backend/profile compatibility
C. Only that both nodes run Linux
D. That the Toolkit YAML parses

#### Explanation
NIM profiles encode serving compatibility. Choose supported hardware/profile combinations and validate task behavior rather than selecting by precision name alone.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** Smaller numeric representation does not establish executable support.
- **C:** OS compatibility is insufficient for GPU kernel/profile support.
- **D:** YAML validity does not validate the inference engine against hardware.

### Q26
- domain: D4
- subtopic: D4.7
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A team moves all chat generation to NIM and removes its conversation database, assuming the NIM model cache retains each user’s history. What must be restored?

A. Only a larger downloaded model cache
B. Only additional tensor-parallel ranks
C. Only a longer NIM readiness timeout
D. An authorized application conversation/state store

#### Explanation
NIM provides model inference and implementation-specific caching. The application must load, authorize, and persist conversational state explicitly.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/).

- **A:** Cached model files are not conversation records.
- **B:** Parallelism does not provide durable session ownership.
- **C:** Readiness does not persist conversation state.

### Q27
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A TensorRT-LLM serving workload mixes very long prefills with short active decodes. The supported backend can interleave smaller prefill chunks with decode work. Which optimization is this?

A. Chunked prefill
B. LoRA adapter merging
C. Inverse text normalization
D. MCP resource pagination

#### Explanation
Chunked prefill reduces scheduling monopolization by a long prompt. Evaluate TTFT and inter-token latency together because the trade-off depends on load.

NVIDIA implementation reference: [Official component documentation](https://nvidia.github.io/TensorRT-LLM/).

- **B:** Adapter merging changes weights, not prefill scheduling.
- **C:** ITN formats recognized speech.
- **D:** Resource pagination is unrelated to GPU inference scheduling.

### Q28
- domain: D4
- subtopic: D4.6
- objective: 4.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A team must serve a 405B-parameter model in BF16 (about 810 GB of weights) on two nodes. Each node has 8×H100 80 GB GPUs linked by NVLink, and the nodes are linked by InfiniBand. Which parallelism layout is MOST appropriate?

A. Tensor parallelism of 16 across both nodes, so every layer is split across all GPUs
B. Pipeline parallelism of 16, one stage per GPU across both nodes
C. Tensor parallelism of 8 within each node, and pipeline parallelism of 2 across the nodes
D. Tensor parallelism of 8 on a single node, with the remaining weights offloaded to CPU memory

#### Explanation
The weights (about 810 GB) exceed one node's 640 GB, so the model must span two nodes. TP needs an all-reduce per layer and belongs on NVLink inside a node. PP only passes activations between stages, which tolerates the slower inter-node link. model server exposes this multi-node topology as pipeline and tensor parallelism settings.

- **A:** TP across nodes puts per-layer collectives on InfiniBand, which hurts latency and throughput.
- **B:** Sixteen pipeline stages add many sequential hops and pipeline bubbles, and they leave NVLink's bandwidth unused.
- **D:** CPU offload of hundreds of GB makes every forward pass PCIe-bound, which is far too slow for serving.

### Q29
- domain: D4
- subtopic: D4.10
- objective: 4.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A team canaries a new agent version that renames two tools and restructures the system prompt. The load balancer sends 10% of requests to the canary, chosen per request. Users in multi-turn conversations report contradictory answers, and logs show state-schema errors when a turn lands on a different version than the previous one. What is the BEST fix?

A. Reduce the canary to 1% so fewer conversations are affected
B. Switch to blue/green so all traffic moves at once
C. Run the new version as a shadow instead, mirroring every request and comparing its outputs with production offline
D. Assign the canary per session (hash the session ID) and keep each session on one version

#### Explanation
Agent versions carry state and tool contracts across turns. Per-request splitting mixes versions within one conversation. Sticky assignment by session keeps each conversation consistent and still gives a clean comparison between cohorts.

- **A:** A smaller share still mixes versions within the affected conversations. It only reduces how often it happens.
- **B:** This drops incremental risk control altogether instead of fixing the assignment unit.
- **C:** Shadowing is useful before a canary, but it does not answer how to run a live canary correctly.

### Q30
- domain: D4
- subtopic: D4.11
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

Two NIM profiles serve the same model: one uses more GPUs per replica for lower latency; another uses fewer GPUs for throughput-oriented replication. An offline job has no interactive SLO. Which comparison is appropriate?

A. Always choose the profile with the lowest single-request latency
B. Completed workload per GPU-hour at equal quality
C. Always maximize tensor parallelism across the cluster
D. Use only image download time as cost

#### Explanation
NIM profiles target different serving trade-offs. Measure the workload objective at the full deployment level instead of assuming latency optimization minimizes batch cost.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** That may use more GPUs and finish fewer total tasks per cost.
- **C:** More ranks do not guarantee throughput efficiency.
- **D:** Startup is only one component of the job’s resource cost.

### Q31
- domain: D4
- subtopic: D4.8
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A company has six LoRA adapters (legal, HR, IT, finance, procurement, travel) fine-tuned from the same 8B base model. Today each runs as its own NIM deployment on its own GPU, and most of those GPUs sit idle. An intent router picks the domain for each request. What is the BEST way to consolidate?

A. Serve the base model once with adapters from `NIM_PEFT_SOURCE`; the router sets `model` to the adapter name
B. Merge all six adapters into the base weights to create a single all-domain model
C. Partition one GPU into six MIG instances, each running a full NIM with a single adapter, so each domain keeps an isolated slice
D. Route every request to a single 70B general model and retire the adapters

#### Explanation
NIM for LLMs serves multiple LoRA adapters on one base model, with the adapters listed in `/v1/models`. A request selects its adapter through the `model` field, and requests for different adapters can share a batch. One deployment replaces six mostly idle GPUs, and routing stays a simple name choice.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** Merging independently trained adapters causes interference between domains and loses per-domain control.
- **C:** Each MIG slice would still hold a full copy of the base model, and small slices may not fit it with a useful KV cache.
- **D:** This drops the domain specialization and raises per-token cost, which works against the goal.

### Q32
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A disconnected site receives the correct NIM image but no model artifacts. The container tries to reach NGC. What is missing from the transfer plan?

A. An external API key embedded in every prompt
B. A larger output token allowance
C. Compatible model/profile artifacts staged in the local cache
D. A renamed Kubernetes namespace

#### Explanation
Air-gapped NIM deployment must stage both executable images and compatible model artifacts, including dependencies needed by the selected profile.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/deploy-air-gap.html).

- **A:** Credentials do not provide network access or local files.
- **B:** Token budgets do not download weights.
- **D:** Namespaces do not supply model artifacts.

### Q33
- domain: D4
- subtopic: D4.2
- objective: 4.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

NIM Operator must prepare model artifacts before serving replicas scale out. Which custom resource represents the pre-populated cache?

A. NIMService used only as a data volume
B. An Agent Card
C. A NeMo Guardrails configuration ID
D. NIMCache

#### Explanation
NIMCache prepares supported profiles in persistent storage; NIMService can reference that cache for serving.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim-operator/latest/).

- **A:** NIMService represents the serving workload, not the cache preparation resource.
- **B:** Agent Cards describe agent capabilities, not model cache jobs.
- **C:** Safety configuration is not model storage provisioning.

### Q34
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A shared NIM serves both a chat agent and a coding agent. The coding agent occasionally sends 60,000-token prompts. Each time one arrives, streaming ITL for every in-flight chat request spikes for about two seconds, and the chat SLO is breached. The long prompts are unique each time. Which serving feature BEST addresses this?

A. Chunked prefill, which splits a long prompt's prefill into chunks interleaved with the decode steps of running requests
B. Prefix caching, so the 60,000-token prompts are served from the KV cache
C. A larger maximum batch size, so more chat requests run alongside the long prefill
D. Speculative decoding for the chat traffic

#### Explanation
A monolithic 60k-token prefill takes over the GPU for whole iterations, and decode steps for other sequences stall behind it. Chunked prefill caps the prefill work per iteration, so decodes keep advancing and ITL stays smooth. The long request's own TTFT rises only slightly.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** The prompts are unique, so there is nothing to reuse.
- **C:** Adding more requests to the batch does not stop the long prefill from dominating each step.
- **D:** Speculative decoding speeds up normal decode steps, but it cannot run while those steps are blocked behind the prefill.

### Q35
- domain: D4
- subtopic: D4.3
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NIM exposes gpu_cache_usage_perc as a fraction. A dashboard reads 0.82 and an autoscaling threshold is configured as 80. Why does scaling never trigger?

A. The metric reports temperature in Celsius
B. The metric is a fraction; use a target near 0.80
C. The threshold must equal the model parameter count
D. Toolkit tracing must first convert requests to tokens

#### Explanation
Verify metric units in the deployed NIM version. A fraction cannot reach an 80-unit threshold.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **A:** It reports cache usage, not temperature.
- **C:** Model size is not the unit of this metric.
- **D:** The unit mismatch exists independently of tracing.

### Q36
- domain: D4
- subtopic: D4.1
- objective: 4.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

An 8B model with a 128k-token context window is deployed as a NIM on a single 24 GB GPU using a generic profile. Startup fails with an error that the KV cache cannot hold even one sequence of the maximum model length. The agent never sends more than 16k tokens per request, and no other GPU is available. What is the BEST fix?

A. Set `max_tokens` to 16,384 in every request the agent sends
B. Select a TP2 profile so the KV cache is split across two GPUs
C. Set `NIM_MAX_MODEL_LEN` to a value that covers the real workload (for example 16,384 or 32,768)
D. Set `NIM_SERVED_MODEL_NAME` to a smaller variant of the model name

#### Explanation
By default, the maximum sequence length comes from the model configuration (128k here). The server must be able to hold at least one maximum-length sequence. Lowering `NIM_MAX_MODEL_LEN` to what the workload needs makes the configuration fit, and it frees KV memory for concurrency.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** `max_tokens` limits generation per request. It does not change the maximum length the server allocates for at startup.
- **B:** TP2 needs two GPUs, which the stem rules out.
- **D:** The served name only changes the API label, not the model or its memory use.

### Q37
- domain: D4
- subtopic: D4.5
- objective: 4.5
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A team is considering INT4 weight-only quantization (for example AWQ) for several workloads. For which workload is INT4 weight-only quantization LEAST likely to raise throughput?

A. A single-user coding assistant on an L4 GPU that streams long answers at batch size 1
B. A 70B model that fits on one GPU only when its weights are compressed to 4 bits
C. A low-concurrency voice agent whose latency is dominated by inter-token decode time
D. A high-concurrency classification job on an H100 with long prompts and 5-token outputs, already compute-bound in prefill

#### Explanation
Weight-only quantization shrinks the bytes read per decode step, which helps when decode is memory-bandwidth bound (small batches). Compute still happens at higher precision after dequantization. In a compute-bound, prefill-heavy, high-batch workload, it saves little and dequantization adds overhead. There, W8A8 FP8 (native on H100) is the better lever.

- **A:** Batch-1 decode is memory-bound, which is the best case for weight-only quantization.
- **B:** Fitting the model at all (and freeing memory for KV) raises feasible throughput.
- **C:** Low-concurrency decode is bandwidth-bound, so smaller weights cut ITL.

### Q38
- domain: D4
- subtopic: D4.7
- objective: 4.1
- type: single
- difficulty: hard
- focus: foundation
- answer: B

Stateless agent replicas load session state from Redis, append the new turn and the agent's reply, and write the record back. When a user has the assistant open on phone and laptop and sends messages from both within a second, one of the two turns sometimes disappears from history. What is the BEST fix?

A. Enable session affinity keyed on the user ID so both devices always reach the same replica, which then applies the turns in order
B. Add optimistic concurrency on the session record (version check or compare-and-set), or serialize turns per session
C. Add Redis read replicas so each replica reads the latest state faster
D. Shorten the session TTL so stale records expire sooner

#### Explanation
This is a lost update: two read-modify-write cycles overlap and the last writer wins. Only concurrency control on the shared record prevents it, either by detecting conflicting writes or by processing one turn per session at a time.

- **A:** Even within one replica, two async handlers can interleave, and affinity breaks on scale-in.
- **C:** Read replicas can serve even staler data, and the write race is untouched.
- **D:** TTL controls expiry of idle sessions, not concurrent writes.

### Q39
- domain: D4
- subtopic: D4.9
- objective: 4.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Triton service has a strict request-delay budget. The team wants dynamic batching but cannot wait indefinitely for a preferred batch size. Which setting category matters?

A. Dynamic-batching queue delay and preferred sizes
B. The model repository polling interval alone
C. The Toolkit agent iteration limit
D. The NIM served-model alias

#### Explanation
Dynamic batching trades waiting time for batch formation. Queue-delay limits bound intentional waiting but do not guarantee an end-to-end SLO under overload.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **B:** Repository checks do not bound batching delay.
- **C:** This does not govern Triton scheduler waiting.
- **D:** An alias does not tune the batcher.

### Q40
- domain: D4
- subtopic: D4.10
- objective: 4.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A deployment keeps a stable NIM_SERVED_MODEL_NAME across upgrades. Which release artifact prevents that alias from obscuring what actually changed?

A. Only a screenshot of the unchanged alias
B. Only the agent’s latest answer
C. A manifest pinning image, model, and profile identities
D. Only the Kubernetes service name

#### Explanation
Client aliases can remain stable while actual model/profile artifacts change. Record both public identity and concrete release provenance.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/configuration.html).

- **A:** It contains no artifact identity.
- **B:** Output text cannot uniquely identify the deployment.
- **D:** A service can route to successive versions.

### Q41
- domain: D4
- subtopic: D4.11
- objective: 4.5
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An agent platform processes 4 billion tokens per month through a hosted API at a blended $0.60 per million tokens. A self-hosted GPU node costs $6,000 per month including operations, and it sustains 5,000 tokens per second within the latency SLO. Volume is expected to reach 15 billion tokens per month next year. Treat a month as 30 days and ignore peak-to-average variation. What is the BEST conclusion?

A. Self-host now, because one node's monthly cost is covered by less than 10 billion tokens of API spend
B. Plan to self-host at 15 billion tokens, since that volume is past the 10-billion-token break-even for one node
C. Stay on the API: at 15 billion tokens the average load (~5,800 tok/s) needs two nodes ($12,000), which is more than the $9,000 API cost
D. Self-hosting is always cheaper at scale, because the marginal cost per token is zero once the GPUs are paid for

#### Explanation
Today: API cost is 4,000 M × $0.60/M = $2,400, well below $6,000. At 15 B: API cost is $9,000. The self-hosted break-even for one node is 10 B tokens per month, but 15 B tokens / 2.592 M seconds ≈ 5,787 tok/s is more than one node's 5,000 tok/s, so two nodes ($12,000) are needed, even before peak headroom. A break-even analysis has to include capacity steps.

- **A:** At 4 B tokens, the API costs $2,400, so self-hosting at $6,000 is more expensive.
- **B:** This ignores that 15 B tokens per month exceeds one node's capacity.
- **D:** Capacity comes in whole nodes, and utilization matters. Idle or extra nodes are real cost.

### Q42
- domain: D4
- subtopic: D4.8
- objective: 4.5
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A team is evaluating a small→large model cascade for a customer-service agent in which about 25% of requests escalate. Which statement about the cascade is NOT correct?

A. Mean cost per request falls when the escalation rate is low and the small model plus the escalation check are much cheaper than the large model
B. Escalated requests take longer than they would with the large model alone, because they pay for the small-model attempt first
C. Request types where the small model is known to fail can be routed straight to the large model, skipping the first tier
D. Compared with a large-model-only deployment, the cascade always lowers p95 latency, because most requests finish on the fast small model

#### Explanation
With 25% escalation, the slowest quarter of requests pays small-model latency plus large-model latency. The p95 therefore falls among escalated requests and can be higher than the large-only baseline. Cascades trade mean cost and mean latency against tail latency on hard requests.

- **A:** Correct. This is the reason to build a cascade.
- **B:** Correct. Escalation adds the first-tier time to hard requests.
- **C:** Correct. Known-hard slices should skip the tier that will fail anyway.

### Q43
- domain: D4
- subtopic: D4.6
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team enables a supported speculative-decoding path for a TensorRT-LLM target. The fastest available draft model uses an incompatible tokenizer/vocabulary and is not supported by that path. What should govern draft selection?

A. Choose the fastest standalone draft regardless of compatibility
B. Use a compatible supported draft/target combination and benchmark accepted-token rate, overhead, and end-to-end speed on the actual workload
C. Assume identical parameter count guarantees a compatible vocabulary
D. Use draft-generated tokens without target verification to guarantee acceleration

#### Explanation
Speculative decoding depends on the serving implementation and compatible model/token interfaces. A fast draft can still be a poor choice when its proposals are rejected frequently or verification overhead dominates.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Draft speed cannot compensate for an unsupported token/interface contract.
- **C:** Parameter count says nothing about token IDs and supported integration.
- **D:** That changes the generation correctness/distribution contract rather than performing the stated speculative method.

### Q44
- domain: D4
- subtopic: D4.2
- objective: 4.4
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: B, D

A cluster admin wants several NIMService pods, spread across different GPU nodes, to start from one shared, pre-downloaded set of model files managed by the NVIDIA NIM Operator. Which TWO statements about this setup are accurate? (Choose two.)

A. The NIMService `spec.authSecret` can be omitted once a NIMCache exists, because no credentials are needed at runtime
B. A NIMCache runs a Kubernetes Job that downloads the selected model profiles into a PVC, and its status lists the cached profiles
C. If both `spec.storage.nimCache` and `spec.storage.pvc` are set on a NIMService, the `pvc` field takes precedence
D. For pods on multiple nodes that share one NIMCache, a `ReadWriteMany` volume access mode is recommended
E. With a NIMCache, the NIMService no longer needs `nvidia.com/gpu` resource requests, because the engine is already built

#### Explanation
NIMCache is a CRD whose controller runs a caching job into a PVC and reports the cached profiles in `.status.profiles`. Several pods on different nodes can mount the cache concurrently only with RWX storage, which the Operator docs recommend for multi-pod deployments.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** The NIM Operator docs list `authSecret` as a required NIMService field.
- **C:** The docs say `spec.storage.nimCache` has precedence over `spec.storage.pvc`.
- **E:** Inference still runs on GPUs, and the pods must request them to be scheduled.

### Q45
- domain: D4
- subtopic: D4.3
- objective: 4.3
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, E

At peak, one NIM replica's `/v1/metrics` shows `gpu_cache_usage_perc` at 0.98, `num_requests_running` flat at 38, and `num_requests_waiting` climbing from 5 to 60. p95 of `time_to_first_token_seconds` rose from 0.4 s to 6 s, while p95 of `time_per_output_token_seconds` held at about 35 ms. Which TWO conclusions are BEST supported? (Choose two.)

A. The replica is bound by KV-cache capacity: new requests wait for cache space before prefill, which inflates TTFT
B. The GPU is idle most of the time, so the pods need higher CPU requests
C. Stable per-token latency shows the replica is healthy, so no scaling action is needed
D. Raising the maximum batch size well above the current running count will cut TTFT without other changes
E. Running requests still decode at normal speed, so the user-visible slowdown is mostly waiting before the first token, which argues for scaling out on queue depth or KV usage

#### Explanation
Full KV cache, a flat running count and a growing waiting queue together mean admission is blocked by KV memory. The TTFT histogram includes that queue time, while `time_per_output_token_seconds` shows admitted requests are fine. The remedy is more KV capacity (more replicas, or fewer tokens or bytes per sequence), and queue depth or KV usage is the right scaling signal.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** Nothing indicates an idle GPU, and CPU requests do not add KV capacity.
- **C:** TTFT rising from 0.4 s to 6 s is a severe user-visible degradation.
- **D:** The batch is limited by KV memory. Admitting more sequences than fit causes preemption, not faster service.

### Q46
- domain: D4
- subtopic: D4.4
- objective: 4.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NIM deployment has 8 replicas behind a round-robin Kubernetes Service. Each of 40 tenants has its own stable 8,000-token system prompt and tool list, and KV-cache reuse is enabled. The measured prefix-cache hit rate is about 12%, and TTFT is dominated by prefill. What change will MOST improve the hit rate?

A. Route by prefix (consistent hashing on tenant ID, or a KV-aware router) so repeat prefixes reach the warm replica
B. Add more replicas so each replica handles fewer requests and keeps more free cache memory
C. Increase every replica's KV-cache memory fraction so that more tenants' prefixes stay resident on each replica between requests
D. Disable KV-cache reuse, since a 12% hit rate means the feature costs more than it saves

#### Explanation
A prefix cache is local to each replica. With round-robin across 8 replicas, a tenant's next request lands on the replica holding its prefix only about 1/8 of the time (about 12.5%), which matches the observed rate. Prefix-affine routing sends repeat prefixes to warm replicas.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** More replicas under round-robin lowers the hit rate further (1/N).
- **C:** More memory per replica keeps prefixes longer, but requests still usually land on a replica that does not hold them.
- **D:** The low rate comes from the routing, not the feature, and fixing the routing recovers the benefit.

### Q47
- domain: D4
- subtopic: D4.12
- objective: 4.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: C, E

A defence contractor runs NIM-based agents on an air-gapped cluster of L40S GPUs and upgrades the model each quarter. Which TWO practices BEST support safe upgrades? (Choose two.)

A. Open egress to NGC during a maintenance window so the NIMs can update themselves
B. Use the `latest` tag in the internal registry so nodes automatically pick up new images
C. On a connected staging system, select profiles that are compatible with L40S (with `list-model-profiles`), download them to a cache, pin the container image by digest, and move both through the approved transfer process
D. Delete the previous model cache before loading the new one so the NIM cannot select an outdated profile
E. Run the agent's regression and golden-set evaluation inside the air gap on the new version before switching traffic, and keep the previous image and cache available for rollback

#### Explanation
Air-gapped upgrades are staged imports. The connected side prepares exactly the artifacts the target hardware needs, pinned immutably. The air-gapped side validates them with the agent's own evaluations and keeps the last known-good bundle for rollback, since nothing can be re-fetched.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Any egress window breaks the air-gap model.
- **B:** Mutable tags make deployments non-reproducible and hide what is running.
- **D:** Deleting the previous version removes the only rollback path. Pin the profile explicitly instead.

### Q48
- domain: D4
- subtopic: D4.7
- objective: 4.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A streaming (SSE) agent service runs as a Deployment with state in Redis. During rolling updates and HPA scale-in, some users see responses cut off mid-stream and lose the step in progress. Which TWO changes BEST address this? (Choose two.)

A. On SIGTERM, fail readiness so no new requests arrive, let in-flight streams finish, and set `terminationGracePeriodSeconds` above the longest expected stream
B. Set the rolling update's `maxUnavailable: 0` so old pods are never terminated during rollout
C. Enable session affinity so users stay on old pods until the rollout completes
D. Persist progress after each agent step, and let clients reconnect with the session ID to resume from the last completed step on any replica
E. Set `terminationGracePeriodSeconds: 0` so pods stop instantly and clients retry sooner

#### Explanation
Graceful draining stops most interruptions. Resumable, step-level state covers the ones that happen anyway (crashes, streams longer than the grace period). Together they let replicas come and go without losing user work.

- **B:** `maxUnavailable: 0` keeps capacity up by surging new pods first, but old pods are still terminated. It does not drain their streams.
- **C:** Affinity does not keep a pod alive. Pinned users are cut off when that pod terminates.
- **E:** Instant termination guarantees cut-off streams.

### Q49
- domain: D4
- subtopic: D4.9
- objective: 4.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C, E

An agent platform gets sharp traffic bursts. Each agent task can fan out into many LLM and tool calls, and GPU capacity cannot grow within minutes. Which THREE mechanisms are appropriate for backpressure and overload protection? (Choose three.)

A. A bounded admission queue that rejects excess work explicitly (429 with `Retry-After`) when full
B. An unbounded in-memory queue so that no request is ever rejected
C. Per-task step and token budgets, so a single runaway agent loop cannot consume unbounded model capacity
D. Immediate client retries without backoff, to maximize each request's chance of being admitted
E. Shedding low-priority work based on how long requests have waited in the queue (queueing delay), not only on queue length

#### Explanation
Backpressure bounds the work in the system (A), stops individual tasks from growing their own load (C), and sheds according to the latency users actually experience (E). Queueing delay tracks SLO impact better than raw length when request sizes vary widely.

- **B:** An unbounded queue turns overload into unbounded latency and memory growth, followed by timeouts and wasted work.
- **D:** Retries without backoff amplify overload into a retry storm.

### Q50
- domain: D4
- subtopic: D4.11
- objective: 4.5
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A FinOps review lists candidate changes for a tool-heavy agent. Its average GPU utilization on a self-hosted model server pool is 15%, and it sends about 20,000 input tokens per task. Which change would NOT reduce cost per task?

A. Compact tool outputs before appending them to the context, so later steps re-send fewer tokens
B. Order prompts so the stable system prompt and tool schemas form a reusable prefix, and enable KV-cache reuse
C. Enforce a per-task step budget and stop loops that repeat the same tool call with identical arguments
D. Add model server replicas to lower queueing latency, keeping the current traffic level

#### Explanation
At 15% utilization the pool is already over-provisioned. More replicas add fixed GPU cost spread over the same number of tasks, which raises cost per task. The other options cut the tokens or compute each task consumes.

- **A:** Fewer re-sent tokens per step lowers prefill compute and billed tokens.
- **B:** Prefix reuse avoids recomputing the shared prefill, which raises the tasks served per GPU-hour.
- **C:** Budgets and loop detection remove wasted calls, which lowers tokens per task.

