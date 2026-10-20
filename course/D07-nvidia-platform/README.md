---
id: D07
domain: D7
title: "NVIDIA Platform Implementation"
weight: 7
hours: 6
---
# D7 · NVIDIA Platform Implementation

## Domain structure: NVIDIA components and integration boundaries

**Prerequisites:** D2 Toolkit; D4 serving; D6 retrieval; model evaluation.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Inference stack | NIM; TensorRT-LLM; Triton; profiles; GPUs; MIG | Separate service packaging, inference engine and hardware allocation. |
| Agent and safety layer | NeMo Agent Toolkit; NeMo Guardrails; NemoGuard; Nemotron | Assign orchestration, evaluation, policy and model responsibilities correctly. |
| Evidence and acceleration | Retriever extraction/embedding/reranking; RAG/AI-Q Blueprints; cuVS; cuDF | Map each component to the pipeline stage and performance constraint. |
| Model and enterprise lifecycle | Customizer; Evaluator; LoRA serving; Riva; NGC; AI Enterprise | Connect customization, evaluation, speech, artifacts and support without conflating them. |

```mermaid
flowchart TD
  App["Agent application"] --> NAT["NeMo Agent Toolkit"]
  NAT --> Inference["NIM inference services"]
  NAT --> Retrieval["NeMo Retriever pipeline"]
  NAT --> Policy["NeMo Guardrails / safety models"]
  Inference --> Engine["Compatible backend + GPU profile"]
  Tune["Customizer + evaluation"] --> Inference
  Riva["Riva ASR / TTS"] <--> App
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=10). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 7.1 | [D09-L01 · NeMo Guardrails, NemoGuard Safety Models and Red-Teaming](../D09-safety-ethics-compliance/lessons/01-guardrails-rails-and-safety-models.md); [D07-L02 · NeMo Agent Toolkit, NeMo Guardrails with NemoGuard NIMs, and Nemotron model choice](lessons/02-agent-toolkit-guardrails-nemotron.md) |
| 7.2 | [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](../D04-deployment-scaling/lessons/01-nim-containers-and-kubernetes.md); [D07-L01 · NIM for LLMs, TensorRT-LLM, Triton and GPU/MIG planning](lessons/01-nim-inference-stack-and-gpus.md) |
| 7.3 | [D02-L05 · NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop](../D02-agent-development/lessons/05-nemo-agent-toolkit-in-practice.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](../D03-evaluation-tuning/lessons/03-eval-suites-ci-and-nat-profiler.md); [D07-L02 · NeMo Agent Toolkit, NeMo Guardrails with NemoGuard NIMs, and Nemotron model choice](lessons/02-agent-toolkit-guardrails-nemotron.md) |
| 7.4 | [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](../D04-deployment-scaling/lessons/02-inference-metrics-and-batching.md); [D04-L03 · Making Models Fit and Fly: Quantization, Speculative Decoding and Parallelism](../D04-deployment-scaling/lessons/03-quantization-speculative-decoding-parallelism.md); [D07-L01 · NIM for LLMs, TensorRT-LLM, Triton and GPU/MIG planning](lessons/01-nim-inference-stack-and-gpus.md) |
| 7.5 | [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](../D06-knowledge-integration/lessons/01-ingestion-chunking-data-quality.md); [D07-L03 · NeMo Retriever, NVIDIA Blueprints, and cuVS/RAPIDS data acceleration](lessons/03-retriever-blueprints-and-acceleration.md); [D07-L04 · NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC](lessons/04-nemo-microservices-riva-enterprise.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D7.1, D7.7, D7.11 | [D07-L01 · NIM for LLMs, TensorRT-LLM, Triton and GPU/MIG planning](lessons/01-nim-inference-stack-and-gpus.md) |
| D7.2, D7.3, D7.9 | [D07-L02 · NeMo Agent Toolkit, NeMo Guardrails with NemoGuard NIMs, and Nemotron model choice](lessons/02-agent-toolkit-guardrails-nemotron.md) |
| D7.4, D7.5, D7.12 | [D07-L03 · NeMo Retriever, NVIDIA Blueprints, and cuVS/RAPIDS data acceleration](lessons/03-retriever-blueprints-and-acceleration.md) |
| D7.6, D7.8, D7.10 | [D07-L04 · NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC](lessons/04-nemo-microservices-riva-enterprise.md) |

## Learning objectives

- Explain what a NIM profile is. Predict which profile NIM auto-selects on given hardware, and when to pin a throughput or latency profile or unset `NIM_MODEL_PROFILE` (D7.1)
- Gate traffic on NIM readiness, discover LoRA adapters through `/v1/models`, and request `guided_json` output from a NIM (D7.1, D7.6)
- Distinguish NIM, TensorRT-LLM, Triton/Dynamo-Triton and Dynamo, and choose among them for mixed LLM and non-LLM serving (D7.7)
- Describe what NeMo Agent Toolkit adds to existing framework agents (wrappers, profiler, `nat eval`, MCP/A2A) and what it doesn't do (D7.2)
- Map ContentSafety, TopicControl and JailbreakDetect NIMs to input and output rails in a Guardrails `config.yml` (D7.3)
- Assemble a RAG pipeline from NeMo Retriever extraction, embedding (query vs passage) and reranking NIMs, and apply the RAG Blueprint's hybrid-search and re-ingestion rules (D7.4)
- Choose the right Blueprint (RAG, AI-Q, VSS) for a use case and explain what a Blueprint is (D7.5)
- Design a customize → evaluate → serve loop with NeMo Customizer, NeMo Evaluator and multi-LoRA NIM serving (D7.6)
- Build a low-latency voice agent with Riva streaming ASR/TTS, and choose the right ASR customisation for a deadline (D7.8)
- Pick a Nemotron tier and reasoning mode per agent step, and move from build.nvidia.com to self-hosted NIM (D7.9)
- Pick an NVIDIA AI Enterprise branch and NGC workflow for production, regulated and air-gapped deployments (D7.10)
- Size GPUs for a model and plan MIG partitions for multi-model serving, and accelerate indexing and ETL with cuVS and cuDF (D7.11, D7.12)

## Lessons and reading order

1. [NIM for LLMs, TensorRT-LLM, Triton and GPU/MIG planning](lessons/01-nim-inference-stack-and-gpus.md): 40 min (D7.1, D7.7, D7.11)
2. [NeMo Agent Toolkit, NeMo Guardrails with NemoGuard NIMs, and Nemotron model choice](lessons/02-agent-toolkit-guardrails-nemotron.md): 40 min (D7.2, D7.3, D7.9)
3. [NeMo Retriever, NVIDIA Blueprints, and cuVS/RAPIDS data acceleration](lessons/03-retriever-blueprints-and-acceleration.md): 40 min (D7.4, D7.5, D7.12)
4. [NeMo microservices, Riva voice agents, NVIDIA AI Enterprise and NGC](lessons/04-nemo-microservices-riva-enterprise.md): 40 min (D7.6, D7.8, D7.10)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NIM for LLMs documentation: https://docs.nvidia.com/nim/large-language-models/latest/
- NIM model profiles (1.x): https://docs.nvidia.com/nim/large-language-models/1.14.0/profiles.html
- NIM Operator: https://docs.nvidia.com/nim-operator/latest/index.html
- NeMo Agent Toolkit: https://github.com/NVIDIA/NeMo-Agent-Toolkit and https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NeMo Guardrails: https://github.com/NVIDIA/NeMo-Guardrails
- NeMo Retriever: https://github.com/NVIDIA/NeMo-Retriever and https://docs.nvidia.com/nemo/retriever/latest/extraction/overview/
- NVIDIA Blueprints: https://github.com/NVIDIA-AI-Blueprints (rag, aiq, video-search-and-summarization)
- NeMo microservices: https://docs.nvidia.com/nemo/microservices/latest/about/index.html
- TensorRT-LLM: https://github.com/NVIDIA/TensorRT-LLM
- Dynamo-Triton: https://developer.nvidia.com/dynamo-triton
- Riva: https://docs.nvidia.com/deeplearning/riva/user-guide/docs/asr/asr-overview.html
- cuVS: https://github.com/rapidsai/cuvs · cuDF: https://github.com/rapidsai/cudf
- MIG User Guide: https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html
- NVIDIA AI Enterprise lifecycle: https://docs.nvidia.com/ai-enterprise/lifecycle/latest/application-software.html
- NVIDIA API catalog: https://build.nvidia.com · NGC catalog: https://catalog.ngc.nvidia.com
- Certification page: https://www.nvidia.com/en-us/learn/certification/agentic-ai-professional/
