---
id: cards-D07
domain: D7
title: "D7 Flashcards"
---

### C1
- subtopic: D7.1
- tags: nvidia, definition

**Q:** What does an LLM NIM model profile encode, and how is it named?

**A:** A validated combination of inference backend, precision/quantization (bf16, fp8, nvfp4…), tensor- and pipeline-parallel degree, and optional LoRA support. Descriptions follow `<backend>-<precision>-tp<N>-pp<M>[-lora]`, e.g. `vllm-bf16-tp1-pp1-lora`. TP degree sets GPUs per replica. Which backends ship depends on the NIM version.

### C2
- subtopic: D7.1
- tags: nvidia, concept

**Q:** How does NIM pick a profile when `NIM_MODEL_PROFILE` is unset, and how do you override it?

**A:** It detects the GPUs, drops profiles that are incompatible with the hardware or won't fit in memory, and picks a compatible one. `list-model-profiles` shows the options. Set `NIM_MODEL_PROFILE` to a profile ID or description to pin one, for example to get reproducible deployments.

### C3
- subtopic: D7.1
- tags: nvidia, trap

**Q:** `/v1/health/live` vs `/v1/health/ready` on a NIM: which backs which Kubernetes probe?

**A:** Live returns 200 as soon as the container is running, with no model needed, so use it for liveness. Ready returns 200 only when the model is loaded and can serve, so use it for readiness. Swapping them sends traffic too early and restarts pods mid-load.

### C4
- subtopic: D7.1
- tags: nvidia, trap

**Q:** What are the steps to run an LLM NIM air-gapped?

**A:** On a connected host with `NGC_API_KEY`, run `download-to-cache` (or `create-model-store`) for the profile. Move the cache to the offline host and mount it at `/opt/nim/.cache` (or `NIM_CACHE_PATH`), then pin `NIM_MODEL_PROFILE`. Do NOT set `NGC_API_KEY` or `HF_TOKEN` offline.

### C5
- subtopic: D7.1
- tags: nvidia, concept

**Q:** How does one LLM NIM serve many LoRA adapters?

**A:** Put the adapters in `NIM_PEFT_SOURCE`, one subdirectory each. A client picks an adapter by putting its name in the request's `model` field, and `/v1/models` lists the adapters. `NIM_PEFT_REFRESH_INTERVAL` picks up new ones without a restart. Adapters must be trained on the exact base model being served.

### C6
- subtopic: D7.1
- tags: nvidia, trade-off

**Q:** A profile is marked "low memory": the weights fit but the KV cache for the full context does not. What is the usual fix?

**A:** Reduce the maximum sequence length with `NIM_MAX_MODEL_LEN` to what the workload needs. The KV cache is reserved per sequence length, so a shorter context frees memory. You lose headroom for long prompts but avoid needing a bigger GPU.

### C7
- subtopic: D7.2
- tags: nvidia, trap

**Q:** What is NeMo Agent Toolkit, and what does it NOT do?

**A:** A framework-agnostic library that wraps LangChain/LangGraph, LlamaIndex, CrewAI, Semantic Kernel, ADK and other components as functions. It adds YAML configuration, profiling, evaluation and observability, and can run as an MCP or A2A server. It does not serve model weights. It calls LLM endpoints such as NIM.

### C8
- subtopic: D7.2
- tags: nvidia, concept

**Q:** How does a NeMo Agent Toolkit workflow use tools from a remote MCP server, and how does it publish its own?

**A:** As a client, add a `function_groups` entry with `_type: mcp_client`, `server.transport` and `url`, and optionally `include`/`exclude` and `tool_overrides`. As a server, run `nat mcp serve`, or use the FastMCP runtime, to publish workflow functions as MCP tools.

### C9
- subtopic: D7.2
- tags: nvidia, trade-off

**Q:** In NeMo Agent Toolkit, when would you pick A2A over MCP?

**A:** A2A (`nat a2a serve`) publishes the whole workflow as an agent other agents can delegate tasks to. Functions become skills, and an Agent Card is served at `/.well-known/agent-card.json`. MCP publishes individual tools that the calling agent orchestrates itself.

### C10
- subtopic: D7.2
- tags: nvidia, concept

**Q:** What do the NeMo Agent Toolkit profiler, `nat optimize` and `nat sizing calc` each give you?

**A:** The profiler reports token usage, per-step latency, nested bottlenecks and concurrency spikes, finds shared prompt prefixes worth KV caching, and forecasts usage. `nat optimize` searches parameters (Optuna) and prompts (genetic algorithm) against eval metrics. `nat sizing calc` estimates the GPUs needed for target users and latency.

### C11
- subtopic: D7.3
- tags: nvidia, definition

**Q:** Which NemoGuard NIMs exist and what does each catch?

**A:** Llama 3.1 NemoGuard 8B ContentSafety flags harmful categories in inputs or outputs. Llama 3.1 NemoGuard 8B TopicControl enforces topic boundaries the application defines in its system prompt, answering on-topic or off-topic. NemoGuard JailbreakDetect flags attempts to bypass instructions. All plug into NeMo Guardrails as rails.

### C12
- subtopic: D7.3
- tags: nvidia, concept

**Q:** How is a self-hosted content-safety NIM wired into NeMo Guardrails?

**A:** Add a `models` entry with `type: content_safety`, `engine: nim` and the NIM's `base_url`/model. Reference it in `content safety check input $model=content_safety` (input rails) and `content safety check output $model=content_safety` (output rails). Each task needs a prompt, or loading the config fails.

### C13
- subtopic: D7.3
- tags: nvidia, trap

**Q:** What happens to the jailbreak detection rail when its detector service is down?

**A:** It fails open. Connection errors, timeouts and error responses all let the request through, logged but with no error to the caller. Monitor detector availability and layer checks that don't depend on that service. Its endpoint lives under `rails.config.jailbreak_detection`, not in `models`.

### C14
- subtopic: D7.3
- tags: concept

**Q:** Name the five NeMo Guardrails rail types and what each sees.

**A:** Input: the user message before the LLM. Output: the generated response before it is returned. Retrieval: retrieved chunks before they enter the prompt. Dialog: conversation flow after intent is determined. Execution: inputs and outputs of actions and tools.

### C15
- subtopic: D7.3
- tags: nvidia, trap

**Q:** A reasoning-based content-safety guard suddenly blocks harmless input, and its replies are empty with `finish_reason="length"`. Why?

**A:** The reasoning trace used up the token budget before the verdict, and empty output is usually parsed as unsafe. Raise `max_tokens` on that prompt task in `prompts.yml`. The fallback default is 1024 tokens.

### C16
- subtopic: D7.4
- tags: nvidia, definition

**Q:** What are the three parts of NeMo Retriever?

**A:** Extraction (NV-Ingest) parses PDFs and other files into text, tables, charts and images, using page-element, table-structure, graphic-element and OCR models. Embedding NIMs vectorize queries and passages. Reranking NIMs are cross-encoders that reorder candidates. Together they are the retrieval core of the RAG Blueprint.

### C17
- subtopic: D7.4
- tags: nvidia, trap

**Q:** Why does `input_type` matter for NeMo Retriever embedding NIMs?

**A:** Asymmetric models embed queries and passages differently and require `input_type` of `"query"` or `"passage"`. Embedding the corpus as queries (or the reverse) quietly ruins recall, and the fix is to re-embed. Some symmetric models don't accept the parameter.

### C18
- subtopic: D7.4
- tags: nvidia, trap

**Q:** What do NeMo Retriever reranking NIM responses contain, and what is the common misuse?

**A:** `POST /v1/ranking` takes a query and passages and returns `{index, logit}` sorted by logit, highest first. Logits are unnormalized, not probabilities, so a fixed 0.5 cut-off is meaningless. `truncate` defaults to `NONE`, so over-long pairs error, and `END` truncates them. Upstream vector scores are ignored.

### C19
- subtopic: D7.4
- tags: nvidia, concept

**Q:** Name four optional features of the NVIDIA RAG Blueprint beyond basic retrieve-then-generate.

**A:** Hybrid dense+sparse search, the reranker, self-reflection (context-relevance and groundedness checks with a loop cap), agentic RAG (plan-and-execute for multi-hop questions), retrieval-only mode through `/search`, NeMo Guardrails, VLM support and an MCP server wrapper.

### C20
- subtopic: D7.5
- tags: nvidia, concept

**Q:** What is the AI-Q Blueprint for?

**A:** An enterprise research agent built on NeMo Agent Toolkit. It gives quick cited answers and in-depth, report-style research across sources, with evaluation harnesses. Choose it for deep research and long reports, not for single-hop document Q&A.

### C21
- subtopic: D7.5
- tags: nvidia, concept

**Q:** What problems does the Video Search and Summarization (VSS) Blueprint solve?

**A:** Vision agents over live or archived video: natural-language video search, long-video summarization, visual Q&A and report generation, and alert verification, where a VLM checks detector alerts to cut false positives.

### C22
- subtopic: D7.5
- tags: nvidia, trap

**Q:** What is an NVIDIA Blueprint, and what is it not?

**A:** A reference workflow with open code, deployment assets such as Docker Compose and Helm, and docs, combining NIMs and NVIDIA libraries for one use case. You deploy, operate and customize it. It is not a managed SaaS. Check each repo's status, because some Blueprints were deprecated in 2026.

### C23
- subtopic: D7.6
- tags: nvidia, concept

**Q:** What kinds of jobs does NeMo Customizer run, and what does SFT data look like?

**A:** Training types include SFT and DPO, and newer releases also document GRPO. Fine-tuning can be LoRA or all-weights. SFT data is JSONL with `prompt` and `completion` fields. DPO uses a prompt with a preferred and a rejected response.

### C24
- subtopic: D7.6
- tags: nvidia, trade-off

**Q:** How are LoRA and full-SFT outputs from Customizer deployed differently?

**A:** A LoRA adapter is small and attaches to an unchanged base model, so many adapters can be loaded dynamically on one NIM. Full SFT rewrites every weight, so the result is a new model that needs its own NIM deployment and full GPU footprint. LoRA is cheaper. Full SFT can absorb larger behavior changes.

### C25
- subtopic: D7.6
- tags: nvidia, definition

**Q:** What are NeMo Evaluator's core objects and main evaluation families?

**A:** Targets (what you evaluate), configs (how) and jobs (a target run with a config). Families: academic benchmarks (LM Harness, BigCode, BFCL, Safety Harness, Simple Evals), LLM-as-a-judge, retriever metrics (Recall@K, NDCG@K), RAG metrics (faithfulness, answer relevancy, context precision) and agentic metrics (tool-call accuracy, topic adherence, goal accuracy).

### C26
- subtopic: D7.6
- tags: nvidia, trade-off

**Q:** What is a data flywheel on NeMo microservices?

**A:** Production prompt/response logs become datasets in the Data Store. Customizer fine-tunes cheaper candidate models, Evaluator compares them with the incumbent, and the winners get promoted. Caveats: remove PII, and don't treat the production model's own answers as ground truth.

### C27
- subtopic: D7.7
- tags: nvidia, definition

**Q:** How do TensorRT-LLM, Triton and NIM relate?

**A:** TensorRT-LLM is an LLM optimization library and runtime: a PyTorch-based LLM API, `trtllm-serve`, in-flight batching, paged KV cache, quantization and speculative decoding. Triton is a general multi-framework inference server with a TensorRT-LLM backend. NIM packages optimized engines into a ready OpenAI-compatible microservice. NIM is the packaged product. The other two are for do-it-yourself stacks.

### C28
- subtopic: D7.7
- tags: nvidia, trade-off

**Q:** What are Triton's three model control modes?

**A:** `NONE` loads everything at start-up with no load/unload API. `EXPLICIT` loads and unloads only through API calls, for controllers. `POLL` reacts to changes in the model repository, and Triton's docs advise against it in production.

### C29
- subtopic: D7.7
- tags: nvidia, trade-off

**Q:** Triton ensemble vs Business Logic Scripting (BLS): when do you use each?

**A:** An ensemble is a static pipeline of models, such as pre-process then model then post-process. BLS runs Python-backend code that calls other models with branches, loops and data-dependent decisions. Use BLS when the next call depends on intermediate results.

### C30
- subtopic: D7.7
- tags: nvidia, number

**Q:** What are Triton's default ports, and which settings control dynamic batching?

**A:** HTTP 8000, gRPC 8001, and Prometheus metrics on 8002 at `/metrics`. Dynamic batching uses `max_queue_delay_microseconds` (how long to wait to fill a batch) and `preferred_batch_size`. `instance_group` `count` adds parallel model copies.

### C31
- subtopic: D7.8
- tags: nvidia, trade-off

**Q:** Riva ASR streaming vs offline recognition: when do you use each?

**A:** Streaming sends audio chunks as they are captured and returns interim transcripts with low latency, for voice agents and barge-in. Offline sends the whole recording, which adds latency but suits batch transcription such as call archives.

### C32
- subtopic: D7.8
- tags: nvidia, concept

**Q:** Which Riva ASR features solve "who said what", "$1,200 not words", and "when did the user stop talking"?

**A:** Speaker diarization, inverse text normalization (ITN) and VAD-based endpointing. Automatic punctuation adds sentence formatting. Word boosting, sent per request at run time, raises recognition of specific terms.

### C33
- subtopic: D7.8
- tags: nvidia, concept

**Q:** How do you fix a Riva TTS voice that mispronounces specific words without retraining?

**A:** Use SSML `phoneme` in the request, or deploy a custom pronunciation dictionary of grapheme–phoneme pairs. SSML also offers `prosody` and `sub`, and which tags work depends on the model.

### C34
- subtopic: D7.8
- tags: nvidia, trade-off

**Q:** Riva TTS streaming vs offline synthesis: what is the trade-off?

**A:** Streaming returns audio chunks as they are generated, which lowers time to first audio for conversations. Offline returns audio only after the full sequence is generated and can reach higher throughput, so it suits unattended batch narration.

### C35
- subtopic: D7.9
- tags: nvidia, concept

**Q:** How do the Nemotron size tiers differ?

**A:** Nano is for efficiency: edge, PC and cost-sensitive agents. Super gives high accuracy that fits a single data-center GPU. Ultra gives maximum accuracy on multi-GPU servers. Pick the most accurate tier that meets your hardware and latency budget.

### C36
- subtopic: D7.9
- tags: nvidia, trade-off

**Q:** How is reasoning controlled on Nemotron reasoning models?

**A:** The switch is model-specific. For example, `/think` or `/no_think` in the system prompt on Nemotron Nano 9B v2, or `enable_thinking` in the chat template on Nemotron 3 Nano. A thinking budget caps reasoning tokens to meet latency SLOs while keeping most of the accuracy gain.

### C37
- subtopic: D7.9
- tags: trap, number

**Q:** Nemotron 3 Nano has about 30B parameters, about 3.5B of them active. How do you budget memory and compute?

**A:** Memory must hold all ~30B parameters, because any token can route to any expert, plus the cache. Per-token compute tracks the ~3.5B active parameters. Budgeting memory as if it were a 3.5B dense model is the trap.

### C38
- subtopic: D7.9
- tags: nvidia, concept

**Q:** What is build.nvidia.com used for, and how do you move off it?

**A:** It is NVIDIA's API catalog: model cards, browser trials, and hosted NIM endpoints with an OpenAI-compatible API for prototyping with Developer Program access. For production, self-host the NIM under NVIDIA AI Enterprise. Client code changes only `base_url`, credentials and the model name.

### C39
- subtopic: D7.10
- tags: nvidia, trap

**Q:** What is NGC, and how do you log in to its registry?

**A:** NVIDIA's catalog of GPU-optimized containers, models, Helm charts and resources, with registry `nvcr.io`. Run `docker login nvcr.io` with the username literally `$oauthtoken` and your NGC API key as the password. The same key, as `NGC_API_KEY`, lets NIM download model files.

### C40
- subtopic: D7.10
- tags: nvidia, concept

**Q:** What does NVIDIA AI Enterprise add on top of the free software?

**A:** Enterprise support, security patches, API-stable release branches and production-use rights for NIM and other NVIDIA AI software. It is licensed per GPU, not per NIM or model deployed.

### C41
- subtopic: D7.10
- tags: nvidia, number

**Q:** What are the NVIDIA AI Enterprise release branches?

**A:** Feature Branch: monthly releases, about 1 month of support, for development and PoCs. Production Branch: a new branch every 6 months, 9 months of support, API-stable. LTSB: about 3 years of support, for regulated industries. The Infrastructure branch covers drivers, operators and the container runtime.

### C42
- subtopic: D7.10
- tags: nvidia, trap

**Q:** What does free NVIDIA Developer Program access to NIM cover?

**A:** Downloadable NIMs for development, testing and research on up to 2 nodes or 16 GPUs. Serving production traffic requires an NVIDIA AI Enterprise license, and a 90-day trial is offered.

### C43
- subtopic: D7.11
- tags: nvidia, trap

**Q:** Which GPUs support MIG, and what does MIG isolate?

**A:** Specific Ampere-and-later data-center and professional GPUs, such as A100, A30, H100, H200, B200 and some RTX PRO Blackwell parts. Up to 7 instances on A100 and H100-class GPUs. Each instance gets dedicated SMs, L2 cache, memory paths and fault isolation. The L40S and L4 are not on the supported list.

### C44
- subtopic: D7.11
- tags: trade-off

**Q:** MIG vs time-slicing vs MPS for sharing one GPU between several models?

**A:** MIG gives hardware-partitioned memory and compute, predictable latency and fault isolation, but fixed slice sizes. Time-slicing takes turns on the whole GPU, with no memory isolation and jitter under bursts. MPS runs processes concurrently for higher utilization, with weaker isolation.

### C45
- subtopic: D7.11
- tags: nvidia, concept

**Q:** How does the GPU Operator expose and reconfigure MIG?

**A:** The `single` strategy exposes uniform slices as `nvidia.com/gpu`. The `mixed` strategy exposes per-profile resources such as `nvidia.com/mig-1g.10gb`. MIG Manager applies the layout named in the `nvidia.com/mig.config` node label and requires no workloads on those GPUs, so drain the node first.

### C46
- subtopic: D7.11
- tags: number, trade-off

**Q:** How do you estimate whether an LLM's weights fit a GPU or MIG slice?

**A:** Weights ≈ parameters × bytes per parameter: BF16 = 2, FP8/INT8 = 1, 4-bit ≈ 0.5. Then add the KV cache and overhead. An 8B model in BF16 is about 16 GB and won't fit a 1g.10gb slice. A 70B model in BF16 is about 140 GB and needs tensor parallelism across at least two 80 GB GPUs, or quantization.

### C47
- subtopic: D7.12
- tags: nvidia, definition

**Q:** What is cuVS, and where does it show up?

**A:** The RAPIDS library for GPU vector search and clustering: CAGRA, IVF-Flat, IVF-PQ, brute force, HNSW interop (build on GPU, search on CPU) and more. It is integrated into Milvus, FAISS, Lucene, OpenSearch, Elasticsearch and others, and the RAG Blueprint's vector store is cuVS-accelerated.

### C48
- subtopic: D7.12
- tags: nvidia, trade-off

**Q:** How do you choose a cuVS index type?

**A:** CAGRA gives the fastest high-recall graph search when vectors fit in GPU memory. IVF-PQ compresses vectors for billion-scale data or tight memory, trading some recall, which refinement or reranking recovers. IVF-Flat partitions without compression. Brute force is exact, for small sets or ground-truth labels.

### C49
- subtopic: D7.12
- tags: nvidia, trap

**Q:** What does `cudf.pandas` do, and what does it not do?

**A:** It accelerates existing pandas code with no code changes (`python -m cudf.pandas script.py` or `%load_ext cudf.pandas`). Proxy objects try the GPU first and fall back to CPU pandas for unsupported operations. It does not build vector indexes or speed up non-pandas code.

### C50
- subtopic: D7.12
- tags: nvidia, concept

**Q:** Where do RAPIDS libraries fit in an agent's data pipeline?

**A:** cuDF (including `cudf.pandas` and `cudf-polars`) speeds up ETL and cleanup of corpora and metadata before indexing. cuML accelerates classical ML such as clustering. cuVS builds and searches embedding indexes. None of them speeds up the LLM itself.
