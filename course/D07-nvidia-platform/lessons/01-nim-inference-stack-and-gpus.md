---
id: D07-L01
title: "NIM for LLMs, TensorRT-LLM, Triton and GPU/MIG planning"
subtopics: [D7.1, D7.7, D7.11]
minutes: 40
---
# NIM for LLMs, TensorRT-LLM, Triton and GPU/MIG planning

> After this lesson you will be able to choose between NIM, raw TensorRT-LLM and Triton for a serving need, predict which NIM profile will start on a given node (and override it correctly), and decide when to split a GPU with MIG.

## Scope and prerequisites

**Prerequisites:** Inference serving, precision and GPU capacity. Preparatory readings: [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](../../D04-deployment-scaling/lessons/01-nim-containers-and-kubernetes.md); [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](../../D04-deployment-scaling/lessons/02-inference-metrics-and-batching.md); [D04-L03 · Making Models Fit and Fly: Quantization, Speculative Decoding and Parallelism](../../D04-deployment-scaling/lessons/03-quantization-speculative-decoding-parallelism.md).

**Official study-guide objective references:** 7.2, 7.4. **Local course tags:** D7.1, D7.7, D7.11. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The serving stack, bottom to top
2. NIM model profiles
3. Automatic selection order (NIM for LLMs 1.x, documented)

## Problem and design context

Every agent step is an inference call, and agents make many of them. If the model endpoint is slow to start, picks the wrong engine for the hardware, or shares a GPU with a noisy neighbour, you see missed latency SLOs, stuck rollouts and surprise costs. The exam checks whether you know what each NVIDIA serving layer is responsible for. Three examples:

- NIM auto-selects a profile, so you don't compile engines yourself.
- Triton is the general-purpose server for non-LLM models and ensembles.
- MIG is the answer when "isolation" appears in a question stem.

## The serving stack, bottom to top

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Agent / NeMo Agent Toolkit / LangGraph  ── OpenAI-compatible HTTP ──┐ │
├──────────────────────────────────────────────────────────────────────┤
│ NIM for LLMs container                                               │
│   • OpenAI-compatible API server  (/v1/chat/completions, /v1/models) │
│   • health (/v1/health/live, /v1/health/ready), metrics (/v1/metrics)│
│   • model manifest of *profiles* + automatic profile selection       │
│   • inference engine: TensorRT-LLM | vLLM | SGLang                   │
├──────────────────────────────────────────────────────────────────────┤
│ CUDA / driver / GPU (whole GPU, several GPUs with TP/PP, or a MIG slice) │
└──────────────────────────────────────────────────────────────────────┘
```

**TensorRT-LLM** is NVIDIA's open-source library for optimising LLM inference. It provides custom attention/GEMM/MoE kernels, quantization (FP8, FP4 …), in-flight batching, paged KV cache and speculative decoding. Its current architecture is built on PyTorch and offers a Python *LLM API* plus a `trtllm-serve` command. You can use it directly, without NIM.

**Triton Inference Server** is NVIDIA's general-purpose inference server. NVIDIA now brands it **Dynamo-Triton** ("formerly NVIDIA Triton Inference Server"). It serves models from many frameworks through backends: TensorRT, PyTorch, ONNX, OpenVINO, Python, and RAPIDS FIL for tree models. It adds dynamic batching, concurrent model execution and *ensembles* that chain pre-processing and models. A TensorRT-LLM backend lets Triton serve LLM engines too. Use it when you want to manage the serving stack yourself, or when you need one server for a mix of non-LLM models.

**NVIDIA Dynamo** is a separate, datacenter-scale distributed LLM serving framework (disaggregated prefill/decode, KV-cache-aware routing). It works with TensorRT-LLM. Don't confuse it with Dynamo-Triton.

**NIM** is the packaged, supported path. Each NIM is a container with a validated model, one or more inference engines, a *manifest* of pre-validated configurations (profiles), an OpenAI-compatible API, health and metrics endpoints, and enterprise support through NVIDIA AI Enterprise. You `docker run` it and get an endpoint. You don't build engines.

## NIM model profiles
A **profile** is a pre-validated inference configuration: engine, precision, tensor parallelism (TP), pipeline parallelism (PP), latency or throughput tuning, and LoRA support. The NIM for LLMs 1.x documentation describes two families:

- **Optimized profiles**: GPU-specific TensorRT-LLM engines that NIM downloads *pre-compiled*, which gives the fastest start-up and best performance. Example name: `tensorrt_llm-A100-fp16-tp2-latency`.
- **Generic profiles**: names containing `vllm`, `sglang` or `local_build`. They run on any GPU with enough memory. A `local_build` profile downloads raw weights and compiles the engine on the local system, so the first start is longer.

The optimisation target is part of the profile:

| Target | Optimises | How |
|---|---|---|
| **latency** | Time to first token (TTFT) and inter-token latency (ITL) | uses *more* GPUs per replica (higher TP) at the cost of throughput per GPU |
| **throughput** | total tokens/s per GPU | uses the *minimum* number of GPUs that hosts the model |

## Automatic selection order (NIM for LLMs 1.x, documented)
When `NIM_MODEL_PROFILE` is not set, NIM filters the manifest to profiles compatible with the detected GPUs and ranks them:

1. Custom (cached fine-tuned) profiles first.
2. **Optimized** profiles, if any are compatible, ranked by
   engine `tensorrt_llm > vllm > sglang` → precision `INT4_AWQ > FP8 > INT8 > FP16 > BF16` → **highest TP** → **latency over throughput**.
3. Otherwise **generic** profiles, ranked by engine, precision, then higher TP.

Two consequences come up on the exam. First, **by default NIM prefers latency profiles and high TP**, so an offline batch job has to *choose* throughput profiles explicitly. Second, when the GPU has no optimized profile (a GPU model the NIM wasn't built for), NIM still starts, using a generic profile.

```mermaid
flowchart TD
  A[container start] --> B[detect GPUs: model, count, memory]
  B --> C{NIM_MODEL_PROFILE set?}
  C -- yes --> D[match by ID or description] --> E{compatible?}
  E -- no --> X[fail fast: profile incompatible]
  E -- yes --> G
  C -- no --> F[filter manifest to compatible profiles<br/>rank: optimized > generic, engine, precision, TP, latency]
  F --> G["download artifacts to NIM_CACHE_PATH<br/>(skip if cache already populated)"]
  G --> H[start engine] --> I[/v1/health/ready = 200/]
```

**NIM 2.x** (the current major line) keeps the concept and changes some details, so read the docs for the version you deploy. Profiles are named `<backend>-<precision>-tp<N>-pp1[-lora]` (for example `vllm-bf16-tp4-pp1-lora`), and precisions include `bf16`, `fp8`, `mxfp4` and `nvfp4`. `list-model-profiles` groups profiles as compatible, low-memory or incompatible and shows estimated VRAM per GPU. `NIM_MODEL_PROFILE="default"` requests the default selector. The backend now follows the container image variant rather than a cross-backend priority.

## Implementation walkthrough

### Run a NIM (documented 1.x getting-started pattern)
```bash
echo "$NGC_API_KEY" | docker login nvcr.io --username '$oauthtoken' --password-stdin
export LOCAL_NIM_CACHE=~/.cache/nim && mkdir -p "$LOCAL_NIM_CACHE"
docker run -it --rm --name=llm-nim \
  --runtime=nvidia --gpus all --shm-size=16GB \
  -e NGC_API_KEY=$NGC_API_KEY \
  -v "$LOCAL_NIM_CACHE:/opt/nim/.cache" \
  -u $(id -u) -p 8000:8000 \
  $IMG_NAME                         # e.g. an nvcr.io/nim/... LLM image
```
- `NGC_API_KEY` authorises the download of model artifacts from NGC. It has nothing to do with the GPU or the engine.
- The `/opt/nim/.cache` mount (the default `NIM_CACHE_PATH`) persists downloaded profiles, so restarts and scale-outs don't download again.
- `--shm-size` matters for multi-GPU (TP) communication.

### Inspect and pin profiles
```bash
docker run --rm --gpus=all -e NGC_API_KEY=$NGC_API_KEY $IMG_NAME list-model-profiles
# pin by description or by the 64-character ID:
docker run ... -e NIM_MODEL_PROFILE=tensorrt_llm-H100-fp8-tp1-throughput ... $IMG_NAME
```
Other documented variables you'll meet: `NIM_MAX_MODEL_LEN` (override the context window), `NIM_SERVED_MODEL_NAME`, `NIM_TENSOR_PARALLEL_SIZE`, `NIM_SERVER_PORT`, `NIM_LOG_LEVEL`, and the LoRA variables `NIM_PEFT_SOURCE` and `NIM_PEFT_REFRESH_INTERVAL` (Lesson 4).

### Health, models and metrics
```bash
curl -s localhost:8000/v1/health/ready    # 200 only when the model is loaded, gate traffic on this
curl -s localhost:8000/v1/health/live     # the process is up, use it for restarts
curl -s localhost:8000/v1/models          # base model + any LoRA adapters
curl -s localhost:8000/v1/metrics         # Prometheus text
```
Useful metrics from the NIM for LLMs 1.x observability docs: `time_to_first_token_seconds`, `time_per_output_token_seconds`, `e2e_request_latency_seconds`, `gpu_cache_usage_perc` (KV-cache usage, 1 = 100%), `num_requests_running` and `num_requests_waiting`. NIM 2.x serves the same `/v1/metrics` endpoint but passes the vLLM backend's native metrics through unchanged, so the equivalents carry a `vllm:` prefix (for example `vllm:kv_cache_usage_perc`, `vllm:num_requests_waiting`). Queue depth and KV-cache pressure are better autoscaling signals for LLMs than CPU (D4.2).

### Call it: the same OpenAI client for hosted and self-hosted
```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="not-used")   # or build.nvidia.com
r = client.chat.completions.create(
    model="meta/llama-3.1-8b-instruct",
    messages=[{"role": "user", "content": "Classify: 'where is my refund?'"}],
    extra_body={"guided_json": {"type": "object",
                                "properties": {"intent": {"type": "string"}},
                                "required": ["intent"]}})
```
Structured generation (`guided_json`, `guided_regex`, `guided_choice`, `guided_grammar`) is passed through `extra_body`. Early NIM releases nested it under `nvext` (`extra_body={"nvext": {"guided_json": schema}}`), and later 1.x releases accept it at the top level. The docs also warn that `response_format={"type": "json_object"}` "permits the model to produce any valid JSON, including empty objects", so prefer `guided_json` for tool arguments.

### GPU sizing, a first-order rule
Weights need about *parameters × bytes per parameter*: BF16/FP16 = 2 bytes, FP8/INT8 = 1 byte, 4-bit ≈ 0.5 bytes. The KV cache comes on top and grows with context length × concurrent sequences.

| Model | BF16 weights | FP8 weights | Implication |
|---|---|---|---|
| 8B | ~16 GB | ~8 GB | one L40S/A100/H100; fits a MIG slice only with small KV budget |
| 49B | ~98 GB | ~49 GB | BF16 needs >80 GB (H200 141 GB or 2×80 GB); FP8 fits one 80 GB GPU |
| 70B | ~140 GB | ~70 GB | BF16 needs ≥2×80 GB (TP2); FP8 fits one 80 GB GPU with limited KV headroom |

### MIG: partitioning one GPU for several small models
**Multi-Instance GPU** partitions a supported GPU into up to seven hardware-isolated instances. Each instance has its own memory, cache and compute slices, which gives predictable quality of service and fault isolation. Supported GPUs include A100, A30 (up to 4 instances), H100, H200, H20, B200/GB200 and some RTX PRO Blackwell parts. **L40S and L4 are not in the supported list.** H100 80GB profiles:

| Profile | Memory | Compute | Max per GPU |
|---|---|---|---|
| `1g.10gb` | 1/8 | 1/7 | 7 |
| `1g.20gb` | 2/8 | 1/7 | 4 |
| `2g.20gb` | 2/8 | 2/7 | 3 |
| `3g.40gb` | 4/8 | 3/7 | 2 |
| `4g.40gb` | 4/8 | 4/7 | 1 |
| `7g.80gb` | full | 7/7 | 1 |

```bash
sudo nvidia-smi -i 0 -mig 1          # enable MIG mode (stop GPU clients first)
nvidia-smi mig -lgip                 # profiles available
nvidia-smi mig -lgipp                # valid placements
sudo nvidia-smi mig -cgi 1g.10gb,1g.10gb,1g.20gb -C   # create GPU + compute instances
```
MIG devices don't persist across reboots unless something recreates them. On Kubernetes, the **GPU Operator's MIG manager** applies a geometry from the node label `nvidia.com/mig.config` (for example `all-1g.10gb`, `all-balanced`). With the **single** strategy, slices appear as `nvidia.com/gpu`. With the **mixed** strategy, they appear as profile-specific resources such as `nvidia.com/mig-1g.10gb`:
```yaml
resources:
  limits:
    nvidia.com/mig-1g.10gb: 1     # mixed strategy: request a specific slice size
```

**MIG vs the alternatives**
- **Time-slicing** shares the whole GPU in turns. It has no memory or fault isolation, and a burst on one service adds latency jitter to the others.
- **MPS** runs kernels from several processes concurrently. Utilisation is better than time-slicing, but isolation is weaker.
- **Separate GPUs** give the strongest isolation and waste capacity when the models are small.

A typical agent platform case is embedding NIM + reranking NIM + NemoGuard safety NIMs on one H100, each on its own slice. Lab 1 builds this planner.

## NVIDIA implementation
- NIM for LLMs 1.x uses **TensorRT-LLM** for its optimized profiles and **vLLM/SGLang** for generic ones. In 2.x the backend (`vllm`, `sglang` or `trtllm`) is part of the profile name and follows the container image variant. With NIM, you never need to compile an engine yourself to start serving.
- **NIM Operator** (Kubernetes) adds custom resources: `NIMCache` pre-downloads models to persistent storage, `NIMService` deploys a NIM with autoscaling, ingress and monitoring, `NIMPipeline` groups services, and `NIMBuild` builds optimized TensorRT-LLM engines ahead of time.
- **Triton/Dynamo-Triton** remains the right tool for XGBoost/ONNX/vision models, Python pre-processing and ensembles in the same fleet.
- The **NeMo Agent Toolkit** and other frameworks call NIMs as LLM providers. They aren't inference servers.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| NIM with auto-selected profile | Standard LLM serving with support and fastest time to production | You need a model or engine config NIM doesn't ship | Optimized profiles: best perf, fast start (pre-built engines) |
| NIM, pinned throughput profile | Offline batch or high-QPS jobs where per-request latency doesn't matter | Interactive agents with TTFT SLOs | Most tokens/s per GPU, more replicas |
| NIM, pinned latency profile | Interactive agents, voice, tight TTFT/ITL | Cost-sensitive batch work | Lower latency, fewer tokens/s per GPU |
| TensorRT-LLM directly (LLM API / `trtllm-serve`) | You own the stack and need custom kernels or settings | You want vendor-validated packaging and support | Maximum control, maximum engineering effort |
| Triton / Dynamo-Triton | Mixed non-LLM models, ensembles, Python pre/post-processing | You only serve one LLM behind an OpenAI API | Dynamic batching across frameworks |
| MIG slices | Several small models need guaranteed isolation on A100/H100/H200 | GPU lacks MIG (L40S/L4) or the model needs the whole GPU | Fixed slice sizes can strand capacity |
| Time-slicing / MPS | Dev/test density, or no MIG support | Latency SLOs or fault isolation are required | Cheap density, noisy neighbours |

## Exam distinctions
- "You must build a TensorRT-LLM engine before a NIM container can start." False. Optimized profiles ship pre-built, and generic profiles cover other GPUs.
- "NIM auto-selection picks the throughput profile when several GPUs are present." False. The documented default prefers latency and the highest TP. Throughput has to be chosen.
- "A profile ID validated on H100 can be reused on L40S." False. Optimized profiles are GPU-specific. Run `list-model-profiles` on the target, then pin a compatible profile or unset the variable.
- "The NGC API key compiles or unlocks engines." False. It only authorises pulling images and model artifacts.
- "Triton and NIM are competitors, pick one." They are layers. NIM packages engines, and Triton is a general server. The same fleet can use both.
- "MIG works on any data-center GPU." False. L40S and L4 don't support it. Use separate GPUs or accept weaker time-slicing/MPS isolation.
- "`/v1/health/live` = ready." False. A live container may still be downloading or loading the model.
- "`response_format: json_object` enforces my schema." False. It allows any JSON. Use `guided_json`.

## Technical self-assessment
1. A team moves a Helm chart from an A100 pool to an H100 pool. The chart hard-codes `NIM_MODEL_PROFILE=tensorrt_llm-A100-fp16-tp2-latency`. What happens, and what is the robust fix?
   <details><summary>Answer</summary>The pinned optimized profile targets A100, so it is incompatible with the H100 pool and the container fails its compatibility check. The robust fix is to unset the variable so NIM auto-selects the best compatible profile, or to pin per node pool after running <code>list-model-profiles</code> on H100 nodes. Also keep the cache volume so the new profile is downloaded only once.</details>
2. You need to serve an ONNX vision model, an XGBoost model and a Python pre-processor as a chained pipeline, next to an existing LLM NIM. Which component, and why not a second LLM NIM?
   <details><summary>Answer</summary>Triton (Dynamo-Triton). It has ONNX, FIL (tree models) and Python backends, plus ensembles for chaining and dynamic batching. NIM for LLMs packages LLM serving behind an OpenAI-compatible API. It isn't a generic multi-framework model server.</details>
3. Three NIMs need about 6, 5 and 17 GB. A burst on one must not raise another's latency, and the node has one H100 80GB. What do you configure?
   <details><summary>Answer</summary>Enable MIG and give each service its own instance: <code>1g.10gb</code>, <code>1g.10gb</code> and <code>1g.20gb</code>. On Kubernetes, use the mixed strategy and have each pod request its <code>nvidia.com/mig-…</code> resource. Time-slicing and MPS don't give memory or fault isolation.</details>

## Applied exam analysis

**Existing course bank Q21 · D7.1.** A platform engineer runs `list-model-profiles` in an LLM NIM and sees profile descriptions such as `vllm-bf16-tp2-pp1` and `vllm-bf16-tp1-pp1-lora`. A change board wants to know what pinning a profile fixes about the deployment. Which THREE attributes does a NIM model profile encode? (Choose three.)

- **A.** The inference backend engine that runs the model
- **B.** The numeric precision or quantization format of the weights
- **C.** The tensor-parallel degree, and so how many GPUs one replica uses
- **D.** The maximum number of concurrent client connections that the NIM will accept
- **E.** The NGC entitlement tier of the API key that downloaded the model

**Answer: A, B, C.** A profile is a validated combination of backend, precision (such as bf16, fp8 or nvfp4), tensor and pipeline parallelism, and optionally LoRA support, as the `<backend>-<precision>-tp<N>-pp<M>[-lora]` naming shows. Pinning one fixes these choices, and with them how many GPUs each replica needs.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **D:** Concurrency is limited by server settings and memory, not by the profile identity.
- **E:** The API key authorizes downloads. It has no role in what the profile contains.

## References
- NIM for LLMs – Model profiles (1.x): https://docs.nvidia.com/nim/large-language-models/1.14.0/profiles.html
- NIM for LLMs – Model profiles and selection (current): https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html
- NIM for LLMs – Environment variables: https://docs.nvidia.com/nim/large-language-models/latest/reference/environment-variables.html
- NIM for LLMs – Getting started (1.x): https://docs.nvidia.com/nim/large-language-models/1.14.0/getting-started.html
- NIM for LLMs – Structured generation: https://docs.nvidia.com/nim/large-language-models/1.14.0/structured-generation.html
- NIM for LLMs – Observability/metrics: https://docs.nvidia.com/nim/large-language-models/1.14.0/observability.html
- NIM Operator: https://docs.nvidia.com/nim-operator/latest/index.html
- TensorRT-LLM: https://github.com/NVIDIA/TensorRT-LLM
- Dynamo-Triton (Triton Inference Server): https://developer.nvidia.com/dynamo-triton
- MIG User Guide: https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html
- GPU Operator with MIG: https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html
