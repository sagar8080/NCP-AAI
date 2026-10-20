---
id: cards-D04
domain: D4
title: "D4 Flashcards"
---

### C1
- subtopic: D4.1
- tags: nvidia

**Q:** Where does an LLM NIM cache downloaded model artifacts by default, and which variable changes it?

**A:** `/opt/nim/.cache`, set by `NIM_CACHE_PATH`. Mount a persistent host directory or PVC there so restarts and new pods reuse the artifacts instead of downloading them again.

### C2
- subtopic: D4.1
- tags: nvidia, trap

**Q:** The NIM image pulled fine after `docker login nvcr.io`, but the container fails to download the model. What is usually missing?

**A:** `NGC_API_KEY` inside the container's environment (`-e NGC_API_KEY`). The registry login authorizes the image pull. The running NIM needs the key separately to download model artifacts.

### C3
- subtopic: D4.1
- tags: nvidia

**Q:** Which NIM endpoints map to Kubernetes readiness and liveness probes?

**A:** Readiness: `/v1/health/ready` (the model is loaded and can serve). Liveness: `/v1/health/live` (the process is up). The NIM Operator also adds a startup probe on `/v1/health/ready` with a long failure budget to cover model loading.

### C4
- subtopic: D4.1
- tags: nvidia, definition

**Q:** What does `NIM_SERVED_MODEL_NAME` do, and why is it useful for agents?

**A:** It overrides the model name the OpenAI-compatible API exposes. A stable alias lets you swap the model underneath without editing every agent's `model` setting. The release manifest should still record the real model.

### C5
- subtopic: D4.1
- tags: nvidia, trap

**Q:** A NIM for a 128k-context model fails at startup on a small GPU because the KV cache can't hold one max-length sequence. Which knob fixes it?

**A:** `NIM_MAX_MODEL_LEN`, lowered to the context length the workload really needs. A request's `max_tokens` doesn't change the length the server allocates for at startup.

### C6
- subtopic: D4.2
- tags: trade-off, nvidia

**Q:** Why is CPU utilization a poor HPA signal for LLM inference pods, and what should be used instead?

**A:** Inference is bound by GPU memory and the KV cache, so CPU stays low while requests queue. Scale on queue depth (`num_requests_waiting`), KV-cache usage or TTFT, exposed through Prometheus and Prometheus Adapter.

### C7
- subtopic: D4.2
- tags: nvidia, trap

**Q:** An HPA target of `75` on NIM's `gpu_cache_usage_perc` never triggers. Why?

**A:** The metric is a fraction where 1 means 100%. A reading of 0.97 (shown as `970m`) never reaches 75. Set the target in the metric's own units, for example 0.75 (`750m`).

### C8
- subtopic: D4.2
- tags: nvidia, definition

**Q:** In the NIM Operator, what do the NIMCache and NIMService custom resources do?

**A:** NIMCache runs a job that downloads selected model profiles into a PVC and lists them in `.status.profiles`. NIMService deploys the NIM (Deployment, Service, optional HPA, ServiceMonitor, ingress) and can mount that cache through `spec.storage.nimCache`.

### C9
- subtopic: D4.2
- tags: nvidia, trap

**Q:** On a NIMService with `spec.scale.enabled: true` and HPA settings, can you also set `spec.replicas`?

**A:** No. The NIM Operator docs say `spec.replicas` cannot be defined together with HPA scaling. Use `spec.scale.hpa.minReplicas` and `maxReplicas` instead.

### C10
- subtopic: D4.2
- tags: trade-off

**Q:** New NIM replicas take ~9 minutes to become Ready, and the HPA flaps during traffic dips. Which HPA setting helps?

**A:** A long `behavior.scaleDown.stabilizationWindowSeconds` with a conservative scale-down policy. When capacity is slow to add, remove it slowly. Keep scale-up fast.

### C11
- subtopic: D4.3
- tags: definition, number, nvidia

**Q:** How do benchmarking tools compute inter-token latency (ITL)?

**A:** ITL = (e2e latency − TTFT) / (output tokens − 1). The first token is excluded because TTFT already covers queueing and prefill. Per-user tokens per second approaches 1/ITL for long outputs.

### C12
- subtopic: D4.3
- tags: definition

**Q:** What does TTFT include?

**A:** Everything up to the first generated token: network, queueing or waiting for KV space, and the prompt's prefill. Long prompts and saturated queues both raise it.

### C13
- subtopic: D4.3
- tags: trade-off

**Q:** Raising concurrency raised system tokens/s but users see slower streaming. Why?

**A:** Bigger batches increase total throughput, but each decode step serves more sequences, so per-request ITL rises and per-user tokens/s falls. Choose the highest concurrency that still meets the TTFT and ITL SLOs.

### C14
- subtopic: D4.3
- tags: number, trap

**Q:** An agent makes 10 independent sequential calls. What fraction of tasks hit at least one per-call p99 tail?

**A:** 1 − 0.99¹⁰ ≈ 9.6%. Tails compound across chained calls, so agent SLOs must look at p99/p99.9 per call and at end-to-end task latency, not at medians.

### C15
- subtopic: D4.3
- tags: trap

**Q:** Why can a generic chat benchmark (short input, long output) badly oversize a NIM for agent traffic?

**A:** Agent calls are usually prefill-heavy (thousands of input tokens, tens of output tokens), which stresses TTFT. Benchmark with input and output length distributions taken from production traces, and read tail latencies across a concurrency sweep.

### C16
- subtopic: D4.4
- tags: concept

**Q:** What problem does continuous (in-flight) batching solve compared with static batching?

**A:** Head-of-line blocking. Sequences join and leave the batch at every decode iteration, so short requests don't wait for the longest one in their batch, and the GPU stays full.

### C17
- subtopic: D4.4
- tags: number

**Q:** What is the formula for KV-cache bytes per token?

**A:** 2 (K and V) × layers × KV heads × head_dim × bytes per element. Example: 32 layers, 8 KV heads, head_dim 128, FP16 → 128 KiB per token, or 2 GiB for a 16k-token sequence.

### C18
- subtopic: D4.4
- tags: trap

**Q:** Does paged attention reduce KV bytes per token?

**A:** No. It removes fragmentation and over-reservation by allocating fixed-size blocks on demand, and it lets sequences share prefix blocks. Fewer bytes per token requires KV-cache quantization (for example FP8 KV) or fewer layers or KV heads.

### C19
- subtopic: D4.4
- tags: trade-off

**Q:** Unique 60k-token prompts make every other stream's ITL spike. Which serving feature helps?

**A:** Chunked prefill. It splits a long prefill into chunks interleaved with the decode steps of running requests. The long request's own TTFT rises slightly, and everyone else's ITL stays smooth. Prefix caching can't help with unique prompts.

### C20
- subtopic: D4.4
- tags: trap

**Q:** KV-cache reuse is enabled on 8 round-robin replicas, and the hit rate is about 12%. Why?

**A:** Prefix caches are local to each replica. Round-robin sends a repeat prefix to the warm replica only about 1/N of the time. Route by prefix or tenant (consistent hashing or a KV-aware router) with load-aware fallback.

### C21
- subtopic: D4.5
- tags: number

**Q:** What is the approximate weight memory of a 70B model at BF16, FP8 and INT4?

**A:** About 140 GB, 70 GB and 35–40 GB (INT4 carries some overhead for scales). Add KV cache and runtime overhead on top before checking whether it fits a GPU.

### C22
- subtopic: D4.5
- tags: trap

**Q:** Which GPU generations support FP8 Tensor Cores natively?

**A:** Ada Lovelace (L4, L40S), Hopper (H100, H200) and Blackwell. Ampere (A100, A10G) does not. NVFP4 is Blackwell-only.

### C23
- subtopic: D4.5
- tags: trade-off

**Q:** When does INT4 weight-only quantization help least?

**A:** In compute-bound, high-batch, prefill-heavy workloads. Weight-only quantization cuts bytes read per decode step (great at small batch) but still computes at higher precision. On Hopper, W8A8 FP8 is usually the better throughput lever there.

### C24
- subtopic: D4.5
- tags: trap

**Q:** Does INT4 weight-only quantization shrink the KV cache?

**A:** No. It compresses the weights only. KV entries are activations stored at the KV-cache precision. Use KV-cache quantization (such as FP8 KV) to fit more tokens.

### C25
- subtopic: D4.5
- tags: concept

**Q:** Why decide quantization with the agent's own evaluation set rather than a vendor's benchmark deltas?

**A:** Degradation is task-specific. Exact-value extraction, JSON and tool-argument formatting, and long-context reasoning can regress while general benchmarks barely move. Pick the cheapest precision that passes the agent's golden set.

### C26
- subtopic: D4.6
- tags: nvidia, definition

**Q:** What is the difference between NIM latency-optimized and throughput-optimized profiles?

**A:** Latency profiles use extra GPUs (higher TP) to cut TTFT and ITL per request. Throughput profiles use the minimum GPUs the model needs, which maximizes total tokens per GPU. For batch jobs, run several small-TP replicas.

### C27
- subtopic: D4.6
- tags: trade-off

**Q:** Where should tensor parallelism and pipeline parallelism go when a model spans two 8-GPU nodes?

**A:** TP within each node on NVLink (an all-reduce every layer). PP across nodes (only activations cross at stage boundaries). Use PP only when the model doesn't fit, because it adds stage hops and bubbles.

### C28
- subtopic: D4.6
- tags: concept

**Q:** When does speculative decoding help, and when does it hurt?

**A:** It helps when decode is memory-bound with idle compute (low concurrency) and the draft acceptance rate is high (predictable text). It hurts at compute-saturated large batches, or with high-temperature, diverse outputs where most draft tokens are rejected.

### C29
- subtopic: D4.6
- tags: trap

**Q:** Can any fast small model act as the draft for speculative decoding?

**A:** No. The draft must share the target's tokenizer and vocabulary so its tokens can be verified. Use a same-family small model or draft heads trained on the target (EAGLE/Medusa-style).

### C30
- subtopic: D4.6
- tags: nvidia

**Q:** How does a NIMService express a multi-node model deployment?

**A:** Through `spec.multiNode`, with a `parallelism` block that sets `pipeline` and `tensor` degrees. Tensor parallelism typically spans one node's GPUs, and pipeline stages span the nodes.

### C31
- subtopic: D4.7
- tags: concept

**Q:** What does a "stateless agent service" mean in practice?

**A:** Any replica can serve any turn. Session state, checkpoints and artifacts live in external stores (Redis or a database for state, object storage for large artifacts), so scale-in, crashes and rollouts lose nothing.

### C32
- subtopic: D4.7
- tags: trap

**Q:** Does session affinity make in-pod session state safe?

**A:** No. Affinity is a locality optimization (warm caches, prefix-cache hits). When the pinned pod dies or scales in, the state goes with it. Durability comes only from an external store.

### C33
- subtopic: D4.7
- tags: trap

**Q:** Why can a shared Redis with `allkeys-lru` lose live agent sessions?

**A:** When memory fills, it may evict any key, including sessions, to make room for cache entries. Keep session state in a separate, non-evicting instance or keyspace, size it for peak, and alert on evictions.

### C34
- subtopic: D4.7
- tags: concept

**Q:** Two devices send turns for one session at the same time, and one turn vanishes. What is the fix?

**A:** This is a lost update in a read-modify-write cycle. Use optimistic concurrency (version check or compare-and-set, such as Redis `WATCH`/`MULTI` or Lua) or serialize turns per session with a queue or lock.

### C35
- subtopic: D4.7
- tags: trade-off

**Q:** How do you avoid cutting off streaming responses during rollouts and scale-in?

**A:** On SIGTERM, fail readiness, drain in-flight streams, and set `terminationGracePeriodSeconds` longer than the longest stream. Persist progress per step so clients can reconnect and resume on any replica.

### C36
- subtopic: D4.8
- tags: concept

**Q:** Which steps of an agent typically go to a small model, and which to a large one?

**A:** Small: high-volume, narrow, schema-constrained steps (extraction, formatting, classification, summarizing tool output). Large: planning, multi-constraint reasoning, final review. Validate each routed step separately.

### C37
- subtopic: D4.8
- tags: trade-off

**Q:** What must be true of a router for routing to pay off?

**A:** It must be far cheaper and faster than the savings it creates, and accurate on labeled traffic. A large-LLM router that adds ~1 s can make simple requests slower than no routing. Prefer small classifiers.

### C38
- subtopic: D4.8
- tags: trap

**Q:** Does a small→large cascade always lower p95 latency?

**A:** No. Escalated requests pay small-model time plus large-model time. With a meaningful escalation rate, the tail consists of those requests and can exceed a large-only baseline. Cascades mainly lower mean cost.

### C39
- subtopic: D4.8
- tags: nvidia

**Q:** How does NIM serve several LoRA adapters of one base model?

**A:** Adapters are loaded from `NIM_PEFT_SOURCE` and listed in `/v1/models`. A request selects one through the `model` field. Requests for different adapters can share a batch (batched GEMM), so one deployment replaces many single-adapter GPUs.

### C40
- subtopic: D4.8
- tags: number

**Q:** What is the cost formula for a small→large cascade with a verifier?

**A:** Cost per request = small + verifier + r × large, where r is the escalation rate. Break-even against large-only is r = (large − small − verifier) / large. Latency for escalated requests adds all tiers.

### C41
- subtopic: D4.9
- tags: concept

**Q:** Why meter agent traffic by tokens rather than requests?

**A:** GPU occupancy and cost scale with tokens, especially long-prompt prefill. With request-count quotas, one tenant sending 100k-token prompts can starve others. Use per-tenant token buckets plus concurrency caps.

### C42
- subtopic: D4.9
- tags: concept

**Q:** What is deadline propagation, and why does it matter under overload?

**A:** Each request carries its deadline. Servers drop or cancel queued and in-flight work that has expired or whose client disconnected. This stops GPUs from generating answers nobody receives, which protects goodput.

### C43
- subtopic: D4.9
- tags: trade-off

**Q:** How should a long agent task (minutes) be exposed behind a 60 s gateway timeout?

**A:** As an async job: return 202 with a job ID, run it on a worker queue, and offer status polling, a webhook or an event stream. Deduplicate submissions with idempotency keys so user retries don't start duplicate tasks.

### C44
- subtopic: D4.9
- tags: trap

**Q:** Is an unbounded queue a safe way to "never drop requests" during bursts?

**A:** No. It turns overload into unbounded latency and memory, followed by timeouts and wasted work. Bound the queue, reject explicitly (429 with Retry-After), and shed low-priority work by queueing delay.

### C45
- subtopic: D4.9
- tags: concept

**Q:** Many workers share a hosted API limit of 40 RPM. How do you pace them?

**A:** Use a shared client-side token bucket set to the provider limit across all workers, plus `Retry-After` handling with jittered exponential backoff. Adding workers or keys only multiplies the 429s.

### C46
- subtopic: D4.10
- tags: definition

**Q:** How do shadow, canary and blue/green rollouts differ?

**A:** Shadow: mirror traffic, no user exposure (stub side-effecting tools). Canary: a small real cohort with metric gates. Blue/green: two full environments with an instant switch and instant rollback, at the cost of duplicate capacity.

### C47
- subtopic: D4.10
- tags: trap

**Q:** Why assign canary traffic by session or user rather than per request for agents?

**A:** Multi-turn conversations carry state and tool contracts. Per-request splitting mixes versions within one session, which causes contradictions and state-schema errors. Hash on the session ID and keep each session on one version.

### C48
- subtopic: D4.10
- tags: concept

**Q:** Which signals should gate promoting an agent canary?

**A:** Outcome quality (task success or a rubric score versus baseline), tool-call error rate, steps and tokens (cost) per task, and latency. HTTP 5xx alone misses silent quality regressions.

### C49
- subtopic: D4.10
- tags: concept

**Q:** How do you release a new agent version while multi-day jobs are running from checkpoints?

**A:** Version-stamp checkpoints, and let old-version workers drain in-flight jobs (or migrate checkpoints explicitly) while new jobs start on the new version. Restarting from scratch risks replaying side effects.

### C50
- subtopic: D4.10
- tags: trade-off

**Q:** What does blue/green cost for a GPU model upgrade?

**A:** Full duplicate GPU capacity for green while blue serves, and more if the new model is larger. In return you get an instant cutover and instant rollback. A canary needs far less extra capacity.

### C51
- subtopic: D4.11
- tags: number

**Q:** Why do ReAct-style input tokens grow faster than linearly with the number of steps?

**A:** Every step re-sends the accumulated history, so step n's input ≈ base + (n−1) × per-step additions. Total input grows roughly as n². Compacting tool outputs and summarizing history bend the curve.

### C52
- subtopic: D4.11
- tags: number

**Q:** Why can a cheaper, less accurate model cost more per task?

**A:** Expected cost = token cost + failure rate × failure cost (human escalation, rework). Example: $0.008 + 0.30 × $1.50 = $0.458 versus $0.020 + 0.10 × $1.50 = $0.17.

### C53
- subtopic: D4.11
- tags: trap

**Q:** A team moved to a reasoning model, the bill is 5×, and input tokens are unchanged. Why?

**A:** Thinking tokens are generated, so they count and bill as output, even when hidden from the user. Budget them per call or cap them with the model's reasoning controls.

### C54
- subtopic: D4.11
- tags: trade-off

**Q:** What does a naive self-host versus API break-even analysis usually miss?

**A:** Capacity comes in whole nodes, and throughput must be measured at SLO, with headroom for peaks. Volume past one node's capacity forces a second node, and low utilization raises cost per token. The API may stay cheaper well past the "break-even" volume.

### C55
- subtopic: D4.11
- tags: number

**Q:** How do you turn peak task rate into a replica count?

**A:** Tokens/s = tasks per second × calls per task × tokens per call. Divide by a replica's measured throughput at SLO (not its maximum) and round up. Example: 300 tasks/min × 8 × 250 / 60 = 10,000 tok/s ÷ 1,600 → 7 replicas, before headroom.

### C56
- subtopic: D4.12
- tags: nvidia

**Q:** What are the two NIM air-gap routes?

**A:** (1) Offline cache: run `download-to-cache` on a connected system, transfer the cache, mount it at the NIM cache path, and don't provide `NGC_API_KEY`. (2) Local model store: `create-model-store --profile <id> --model-store <dir>` and mount that directory as the model repository.

### C57
- subtopic: D4.12
- tags: nvidia, trap

**Q:** A cache staged on H100 fails on L40S in the air gap with "no compatible profile". Why, and how do you fix it?

**A:** Optimized profiles are specific to GPU and backend. On the connected side, use `list-model-profiles` to pick a profile compatible with L40S (or a generic one), download it, and pin it with `NIM_MODEL_PROFILE`.

### C58
- subtopic: D4.12
- tags: trap

**Q:** Besides the model, what commonly breaks agents in an air gap?

**A:** Runtime downloads in the application stack: tokenizer and encoding files, pip installs in code sandboxes, web-search tools, and telemetry exporters. Vendor artifacts at build time, use internal mirrors, and remove unreachable tools from the manifest.

### C59
- subtopic: D4.12
- tags: nvidia

**Q:** What must be mirrored to run the NIM Operator in an air-gapped Kubernetes cluster?

**A:** Container images (NIM, operator, GPU Operator components) mirrored to an internal registry with pull secrets, plus model artifacts pre-staged on persistent storage (PVC or NIMCache from a local source). Nothing can be pulled from NGC at runtime.

### C60
- subtopic: D4.12
- tags: trade-off

**Q:** An edge site has one 24 GB GPU and a flaky backhaul. What should the deployment look like?

**A:** A small quantized model (such as 8B at FP8 or INT4) running as a local NIM from a pre-loaded cache, pinned versions, and store-and-forward sync of traces. Remote endpoints fail exactly when the link drops.
