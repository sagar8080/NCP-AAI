# Software Development · 24%

## Read the system from input to output

For an LLM application, trace **request → validation/authentication → task logic/retrieval → model → output validation → response/monitoring**. Choose components according to the user's task and operational constraints. The model is one component of the system.

A chatbot needs conversation management; a RAG assistant needs ingestion and retrieval; a summarizer needs source-length handling and factual checks. For long documents, split into coherent units, summarize carefully and combine while retaining source traceability. A short fluent summary can omit the deciding fact.

## Building and testing components

Keep model calls behind an interface. Configure endpoints and secrets outside source code. Apply explicit timeouts, bounded retries and observable errors. Validate input length and output schemas. Log model/prompt versions, durations and failure types while minimizing sensitive payloads. Distinguish transient transport failures from invalid requests; indiscriminate retries can increase cost and duplicate side effects.

| Test level | What it answers |
|---|---|
| Unit | Does this parser, chunker or validator work on known cases? |
| Integration | Do ingestion, retrieval and model interfaces work together? |
| End-to-end quality | Does the application solve representative user tasks? |
| Load and failure | Does it meet concurrency/latency/reliability constraints under stress? |

Use NumPy for array operations, spaCy for linguistic processing, scikit-learn for baseline classifiers/regressors, and a neural-network framework for training. A vector database solves similarity storage/search; it does not replace authorization or a transactional source of truth. Version preprocessing, tokenizers and embedding models with the index.

## Customization choices

**Pretraining** builds broad capabilities from substantial data/compute. **Supervised fine-tuning** trains on task examples. **Full fine-tuning** updates many or all model parameters. **PEFT** updates a small subset or added parameters to lower training cost. **LoRA** learns low-rank weight updates while keeping base weights frozen. **QLoRA** combines a quantized base with adapter training. These techniques save training memory; they do not automatically solve inference context limits.

Prompt tuning learns soft prompt parameters; ordinary prompting supplies text without training. Choose adaptation only after measuring a real gap and checking whether instructions or retrieval solve it more cheaply.

## Latency, throughput and memory

Time to first token reflects initial processing and waiting; inter-token latency reflects generation speed after output begins; throughput measures useful work per unit time. Measure p95/p99, not only averages. Batch processing can improve GPU utilization but waiting to fill batches can worsen interactive latency.

LLM generation has a **prefill** phase that processes the prompt and a **decode** phase that produces successive tokens. KV caching reuses attention keys/values during decoding; it trades memory for avoided recomputation. Longer contexts and more concurrent sequences can increase cache memory substantially.

Weight memory is approximately **parameter count × bytes per parameter**. A 7-billion-parameter model at 2 bytes per weight needs about 14 GB for weights alone (decimal units). Runtime buffers, KV cache, activations and training optimizer/gradient state add more. This is not a complete GPU sizing formula.

Quantization uses lower-precision representations to reduce memory and may improve performance with compatible kernels/hardware. Evaluate the accuracy impact. More GPUs do not automatically make a small workload faster because communication and scheduling add overhead.

| Strategy | Purpose | Cost or constraint |
|---|---|---|
| Batching | Amortize execution across requests | Memory use and waiting time |
| KV cache | Avoid recomputing past attention state | Cache memory |
| Quantization | Reduce representation size | Potential quality loss; hardware/backend support |
| Data parallelism | Replicate model, split training batches | Each replica must fit unless also sharded |
| Tensor/model parallelism | Split model computation across devices | Inter-device communication |
| Pipeline parallelism | Place stages on different devices | Pipeline scheduling and idle bubbles |

## NVIDIA and ecosystem map

| Component | Remember its main role |
|---|---|
| CUDA | GPU programming/compute platform |
| TensorRT | Optimize supported neural-network inference workloads |
| TensorRT-LLM | Optimize LLM inference on supported NVIDIA platforms |
| Triton Inference Server | Serve models with backend integration and scheduling |
| NVIDIA NIM | Packaged inference microservices for supported models |
| NeMo Framework | Build/customize/train models and related workflows |
| NeMo Guardrails | Add programmable controls to LLM application flows |
| RAPIDS | GPU-accelerated data science libraries |
| ONNX | Model interchange representation; runtime/backend support still matters |
| Hugging Face Transformers | Model and tokenizer interfaces |

Think **optimize → TensorRT; serve → Triton; packaged inference → NIM; customize → NeMo**. These roles can coexist. Do not treat a serving tool as a training framework.

## Deployment and monitoring

Package reproducible dependencies, select a compatible backend and expose a controlled API. Containers help reproducibility; orchestration manages scheduling/scaling and health. Keep readiness checks distinct from process liveness. Roll out versions with representative checks, compare against the prior version and keep rollback possible.

Watch latency percentiles, error rate, throughput, queue depth, resource memory/utilization, cost and task quality. Infrastructure health alone does not reveal hallucinations or retrieval failure. Check the whole pipeline, including retrieval and network overhead.

## Worked decision

A summarization API handles a large nightly batch successfully but misses interactive latency targets. Larger batches can help the nightly workload while worsening queue waits for live users. Separate scheduling policies, measure time to first token and tail latency under realistic load, and optimize the bottleneck before buying another GPU.

## Recall before looking

Explain the roles of TensorRT-LLM, Triton and NIM. Why can a model's weights fit in GPU memory while requests still fail with out-of-memory errors?

<details>
<summary>Check your explanation</summary>

Optimization, model serving and packaged inference are different roles. KV cache, activations, buffers, concurrent requests and runtime overhead consume memory beyond weights. Shorten contexts/concurrency or use supported memory optimizations after profiling.

</details>

## Choosing a model and an application pattern

Start with task, language, evidence needs and service constraints. Compare context length, model quality on representative inputs, licensing, deployment compatibility, hardware demand and operating cost. Parameter count alone does not determine suitability. A smaller specialized model may outperform a larger general model on a narrow task.

| Application | Components beyond the model | Failure to inspect |
|---|---|---|
| Conversational assistant | Session/history handling, retrieval if needed, safety and escalation | Old instructions or irrelevant history dominate the current request |
| Document summarizer | Extraction, chunk strategy, combination and source checks | An important exception disappears during compression |
| Structured extraction | Schema, field definitions, validation and error handling | Valid JSON contains invented or incorrectly typed values |
| Semantic search | Encoder, authorized index, ranking and relevance evaluation | Nearest neighbors are related but do not answer the question |
| RAG question answering | Search plus evidence assembly, generation and citations | A citation exists but does not support the claim |

For summarization, **extractive** methods select source passages; **abstractive** methods generate a paraphrase. Abstractive output can be more readable but requires factual checks. For long sources, independently summarizing chunks and combining summaries can lose cross-chunk relationships. Preserve key entities, chronology, caveats and source references throughout the process.

## A complete RAG request, step by step

Imagine an employee asking for the travel reimbursement limit. The application identifies the user and eligible documents, normalizes the query if needed, retrieves relevant passages, reranks candidates, and assembles a prompt with the current policy version. The model answers using those passages; the application validates the response and records enough metadata to inspect failures.

Check the returned passages rather than assuming that a successful database query means successful retrieval. A cache must respect user permissions and source/model versions. A shared answer cache keyed only by question text could expose another user's restricted evidence. Updating a policy requires updating its searchable representation and invalidating stale derived answers where applicable.

Retrieval-augmented generation is a pipeline, not a single library call. Workflow frameworks can coordinate components, but ingestion, metadata, model behavior, tests and access controls still need explicit design.

## Compatibility, portability and serving

A model artifact, tokenizer, runtime and GPU backend must work together. Interchange formats reduce coupling but not every operator, quantization format or architecture works in every runtime. Pin and test dependencies. Containers package the application environment; they still rely on suitable host drivers/hardware. An orchestration platform can distribute containers and restart unhealthy instances; it does not evaluate answer quality.

For online generation, streaming sends incremental output and improves perceived responsiveness, but does not automatically reduce total completion time. A stateless API can be easier to scale; conversation state then needs an explicit store or request representation. Limit concurrency according to measured memory and service behavior rather than assuming unlimited requests can share a loaded model.

Dynamic batching commonly combines compatible requests to improve utilization. Sequence-aware workloads may need scheduling that preserves state. Continuous batching for LLMs can admit and retire sequences as generation progresses. The available scheduling options depend on the actual runtime/backend; the names are not interchangeable configurations.

## Diagnose reliability and cost together

| Observation | Inspect before changing hardware |
|---|---|
| Long wait before the first token | Queueing, retrieval/network time and prompt prefill |
| Slow output after generation starts | Decode behavior, token length, runtime and resource pressure |
| Errors only at high concurrency | Cache/buffer memory, admission limits and queueing |
| GPU looks healthy, answers are bad | Retrieval, model/prompt versions and task-quality drift |
| Costs rise with unchanged request count | Longer inputs/outputs, retries, model changes or poor batching |

Timeouts bound waiting; retries should be limited and suited to transient failures; circuit breakers can temporarily stop calls to a failing dependency. Use idempotency when an operation has side effects. A fallback model should be evaluated for the same task and safety constraints. Returning an unsupported answer faster is not recovery.

**Changed constraint:** the bot may recommend a reimbursement category but may not approve payments. Keep recommendation and authorization separate, validate any tool arguments, and require the application's permission checks before changing business state.

## Primary references

[LoRA paper](https://arxiv.org/abs/2106.09685), [PEFT LoRA guide](https://huggingface.co/docs/peft/conceptual_guides/lora), [Triton batching](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html), [TensorRT-LLM documentation](https://nvidia.github.io/TensorRT-LLM/), [NIM documentation](https://docs.nvidia.com/nim/), [NeMo documentation](https://docs.nvidia.com/nemo-framework/user-guide/latest/overview.html).
