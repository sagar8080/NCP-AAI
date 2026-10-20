---
id: D04
domain: D4
title: "Deployment and Scaling"
weight: 13
hours: 8
---
# D4 · Deployment and Scaling

## Domain structure: Inference serving and distributed deployment

**Prerequisites:** Containers; Kubernetes resources; GPU memory; p95/p99 latency.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Serving lifecycle | NIM images; NGC credentials; model profiles; cache; health endpoints | Distinguish process startup, model readiness and traffic admission. |
| Inference mechanics | Prefill; decode; TTFT; ITL/TPOT; continuous batching; KV cache | Relate workload shape to compute, memory and queue bottlenecks. |
| Optimization | FP8/INT8/INT4/NVFP4; speculative decoding; tensor/pipeline parallelism | Compare memory fit, acceptance rate, communication and quality trade-offs. |
| Distributed execution | Externalized state; load balancing; model routing; backpressure | Scale active and waiting work without losing ownership or duplicating effects. |
| Release and operations | Canary/shadow/blue-green; version bundles; cost models; air-gap | Specify compatible rollback and staged artifacts under deployment constraints. |

```mermaid
flowchart LR
  In["Admission + bounded queue"] --> Agent["Agent replicas"]
  Agent <--> State["External run/session state"]
  Agent --> NIM["NIM: prefill → decode"]
  NIM --> GPU["GPU weights + KV cache + workspace"]
  GPU --> Signals["Queue / TTFT / TPOT / cache pressure"]
  Signals --> Scale["Capacity and admission policy"]
  Scale --> In
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=7). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 4.1 | [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](lessons/01-nim-containers-and-kubernetes.md); [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](lessons/04-stateless-services-routing-backpressure.md) |
| 4.2 | [D04-L05 · Shipping Safely and Cheaply: Rollouts, Cost Models and Air-Gapped Deployment](lessons/05-rollouts-cost-and-constrained-environments.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](../D03-evaluation-tuning/lessons/03-eval-suites-ci-and-nat-profiler.md); [D08-L03 · Drift, Incident Response, Feedback Loops and Regression Evals](../D08-run-monitor-maintain/lessons/03-drift-incidents-maintenance.md) |
| 4.3 | [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](lessons/02-inference-metrics-and-batching.md); [D08-L02 · Production Metrics, SLO Alerting, Runaway Detection and Capacity](../D08-run-monitor-maintain/lessons/02-metrics-slos-alerting-capacity.md) |
| 4.4 | [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](lessons/01-nim-containers-and-kubernetes.md); [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](lessons/04-stateless-services-routing-backpressure.md) |
| 4.5 | [D04-L03 · Making Models Fit and Fly: Quantization, Speculative Decoding and Parallelism](lessons/03-quantization-speculative-decoding-parallelism.md); [D04-L05 · Shipping Safely and Cheaply: Rollouts, Cost Models and Air-Gapped Deployment](lessons/05-rollouts-cost-and-constrained-environments.md); [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](lessons/04-stateless-services-routing-backpressure.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D4.1, D4.2 | [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](lessons/01-nim-containers-and-kubernetes.md) |
| D4.3, D4.4 | [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](lessons/02-inference-metrics-and-batching.md) |
| D4.5, D4.6 | [D04-L03 · Making Models Fit and Fly: Quantization, Speculative Decoding and Parallelism](lessons/03-quantization-speculative-decoding-parallelism.md) |
| D4.7, D4.8, D4.9 | [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](lessons/04-stateless-services-routing-backpressure.md) |
| D4.10, D4.11, D4.12 | [D04-L05 · Shipping Safely and Cheaply: Rollouts, Cost Models and Air-Gapped Deployment](lessons/05-rollouts-cost-and-constrained-environments.md) |

## Learning objectives

- Deploy a NIM with `docker run` and on Kubernetes: `NGC_API_KEY`, a persistent `/opt/nim/.cache`, profile inspection and pinning, and liveness vs readiness vs startup probes. (D4.1, D4.2)
- Configure NIM Operator `NIMCache`/`NIMService` or the `nim-llm` Helm chart with GPU resources, and autoscale on queue depth / KV-cache utilisation / TTFT instead of CPU. (D4.2)
- Define TTFT, ITL/TPOT, e2e latency, throughput, concurrency and tail percentiles, and map a user-visible symptom to the metric and root cause. (D4.3)
- Explain continuous/in-flight batching, paged KV cache, prefix caching and chunked prefill, and predict their effect on TTFT, ITL and throughput. (D4.3, D4.4)
- Choose among BF16, FP8, INT8/INT4 weight-only and NVFP4 by memory, hardware and accuracy risk. Size GPUs and KV cache for a target concurrency. (D4.5, D4.11)
- Decide when speculative decoding, tensor parallelism, pipeline parallelism or more replicas is the right lever. (D4.6)
- Design stateless agent services with externalized state and idempotent steps, using session affinity only as an optimization. (D4.7)
- Build model routers and cascades, compute when a cascade pays off, and protect the platform with token-rate limits, bounded queues, 429/503 + Retry-After and backoff with jitter. (D4.8, D4.9)
- Release agents as versioned prompt+tool+model bundles via blue/green, canary-by-session and shadow, with agent-specific promotion gates. (D4.10)
- Model cost per task (tokens × steps with context growth) and self-host vs API break-even, and deploy NIM in air-gapped, proxied or edge environments. (D4.11, D4.12)

## Lessons and reading order

1. [Deploying NIM: containers, probes, Kubernetes and autoscaling signals](lessons/01-nim-containers-and-kubernetes.md) (45 min)
2. [Inference metrics, continuous batching and the KV cache](lessons/02-inference-metrics-and-batching.md) (45 min)
3. [Quantization, speculative decoding and parallelism](lessons/03-quantization-speculative-decoding-parallelism.md) (40 min)
4. [Scalable agent services: externalized state, model routing and backpressure](lessons/04-stateless-services-routing-backpressure.md) (45 min)
5. [Rollouts, cost models and air-gapped deployment](lessons/05-rollouts-cost-and-constrained-environments.md) (45 min)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NVIDIA NIM for LLMs, quickstart: https://docs.nvidia.com/nim/large-language-models/2.0.2/get-started/quickstart.html
- NIM for LLMs, configuration (environment variables): https://docs.nvidia.com/nim/large-language-models/1.14.0/configuration.html
- NIM for LLMs, utilities and air-gap deployment: https://docs.nvidia.com/nim/large-language-models/1.13.0/utilities.html · https://docs.nvidia.com/nim/large-language-models/1.14.0/deploy-air-gap.html
- NIM for LLMs, observability (Prometheus metrics): https://docs.nvidia.com/nim/large-language-models/1.12.0/observability.html
- NIM for LLMs, Helm deployment: https://docs.nvidia.com/nim/large-language-models/1.10.0/deploy-helm.html
- NVIDIA NIM Operator (NIMCache, NIMService): https://docs.nvidia.com/nim-operator/latest/cache.html · https://docs.nvidia.com/nim-operator/latest/service.html
- NIM LLM benchmarking metrics: https://docs.nvidia.com/nim/benchmarking/llm/latest/metrics.html
- TensorRT-LLM (in-flight batching, paged KV cache, speculative decoding): https://nvidia.github.io/TensorRT-LLM/advanced/gpt-attention.html · https://nvidia.github.io/TensorRT-LLM/advanced/speculative-decoding.html
- TensorRT Model Optimizer: https://nvidia.github.io/TensorRT-Model-Optimizer/guides/_pytorch_quantization.html
- Introducing NVFP4 (NVIDIA technical blog): https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/
- NVIDIA Dynamo: https://github.com/ai-dynamo/dynamo
- NVIDIA AI Blueprint, LLM Router: https://github.com/NVIDIA-AI-Blueprints/llm-router
- NeMo Agent Toolkit: https://github.com/NVIDIA/NeMo-Agent-Toolkit
