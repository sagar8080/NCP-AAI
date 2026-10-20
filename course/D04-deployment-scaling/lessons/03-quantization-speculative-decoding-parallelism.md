---
id: D04-L03
title: "Making Models Fit and Fly: Quantization, Speculative Decoding and Parallelism"
subtopics: [D4.5, D4.6]
minutes: 40
---
# Making Models Fit and Fly: Quantization, Speculative Decoding and Parallelism

> After this lesson you can choose a precision (BF16, FP8, INT8/INT4 weight-only, NVFP4), decide whether speculative decoding will help, and pick tensor vs pipeline parallelism vs more replicas for a given model, GPU and SLO.

## Scope and prerequisites

**Prerequisites:** Prefill, decode, KV cache and latency metrics. Preparatory readings: [D04-L02 · Inference Metrics, Continuous Batching and the KV Cache](02-inference-metrics-and-batching.md).

**Official study-guide objective references:** 4.5, 7.4. **Local course tags:** D4.5, D4.6. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Where memory goes
2. Precision formats
3. Agent-specific accuracy risk
4. Speculative decoding
5. Parallelism

## Problem and design context

Every self-hosted agent deployment eventually hits one of three walls:
1. **The model doesn't fit.** A 70B model at BF16 has about 141 GB of weights, more than one 80 GB GPU holds.
2. **It fits but serves too few users.** Weights leave little room for KV cache, so concurrency is tiny.
3. **It serves enough users but each is too slow.** Per-token decode latency misses the SLO.

The exam gives you a scenario and asks which lever to pull. Quantization changes bytes per parameter (and possibly accuracy). Speculative decoding changes tokens per forward pass without changing output. Parallelism changes how many GPUs one model instance spans. Replicas change how many instances you run. Picking the wrong lever wastes GPUs or silently degrades agent accuracy.

## Where memory goes
```text
GPU memory  =  weights (params × bytes/param)
            +  KV cache (tokens in flight × 2 × layers × kv_heads × head_dim × bytes)
            +  activations / workspace / CUDA graphs / runtime overhead
```
Decode is **memory-bandwidth-bound**: every generated token re-reads all weights from HBM. Fewer bytes per weight therefore means (a) more free memory for KV cache and so more concurrency, and (b) faster decode steps at low batch sizes. That is why quantization is often a *throughput* and *latency* win as well as a memory win.

## Precision formats

| Format | What is quantized | Bytes/param (approx.) | Hardware notes | Accuracy profile |
|---|---|---|---|---|
| BF16 / FP16 | Nothing (baseline) | 2 | All data-center GPUs | Reference |
| **FP8** (E4M3) W8A8 | Weights **and** activations | 1 | FP8 Tensor Cores: Hopper, Ada, Blackwell | Usually close to BF16 with calibration; the default "safe" optimization |
| **INT8** SmoothQuant (W8A8) / INT8 weight-only (W8A16) | Weights (+ activations for SQ) | 1 | Broad support incl. Ampere | Good; activation outliers need SmoothQuant-style handling |
| **INT4 weight-only** (AWQ, GPTQ; W4A16) | Weights only; activations stay 16-bit | ~0.5 + group scales | Broad support | Larger drop than FP8, task-dependent; strong at low batch (bandwidth-bound), less gain at large batch because of dequantization overhead |
| **NVFP4** | Weights (and activations with W4A4) as 4-bit E2M1 with an FP8 E4M3 scale per 16-value block, plus a per-tensor FP32 scale | ~0.5625 | Blackwell 5th-gen Tensor Cores | NVIDIA reports ~1 % or less degradation vs FP8 on several benchmarks for large models; still validate on *your* tasks |
| FP8 **KV cache** | KV cache (independent of weight precision) | 1 per KV element | Engine support needed | Halves KV bytes/token and doubles concurrency at a given memory; small quality risk on long contexts |

NVIDIA's NVFP4 introduction states a footprint about 3.5× smaller than FP16 and about 1.8× smaller than FP8. The two-level scaling (a fine-grained block scale plus a tensor scale) is what keeps 4-bit values accurate enough for inference.

**How quantization is produced**
- **PTQ (post-training quantization):** run a small, *representative* calibration set through the model to collect activation ranges, then compute scales. Hours, not days.
- **AWQ:** activation-aware weight quantization. It protects the most salient weight channels using activation statistics, and is the common method for INT4 weight-only.
- **QAT (quantization-aware training):** fine-tune with quantization simulated in the forward pass to recover accuracy that PTQ lost. It costs training compute.

## Agent-specific accuracy risk
A 1–2 point drop on a general benchmark can become a much larger task-level drop in an agent, because errors compound over steps. A malformed tool-call JSON at step 3 derails steps 4–10. Validate a quantized model on **agent evals**: tool-call validity and argument accuracy, multi-step task success, long-context retrieval, and reasoning traces. Perplexity alone is not enough. Where a single step is sensitive, keep the planner or router model at higher precision and quantize the high-volume worker model.

## Speculative decoding
A cheap **drafter** proposes *k* next tokens. The **target** model verifies all *k* in a single forward pass, accepts the longest prefix that matches what it would have produced, and adds one token of its own. Because verification uses the target's own distribution, **output is equivalent to normal decoding**; only speed changes. (With greedy decoding "matches" means the same argmax token; with sampling, a rejection-sampling acceptance rule keeps the output distribution identical to the target's.)

```mermaid
sequenceDiagram
  participant D as Drafter (small / heads / n-gram)
  participant T as Target model
  D->>T: propose t1..t4
  T->>T: one forward pass scores all 4 in parallel
  T-->>D: accept t1,t2 (t3 rejected) + emit own t3'
  Note over T: 3 tokens for ~1 target pass instead of 3
```

The speed-up depends on the **acceptance rate** (how predictable the text is: code, JSON and templated tool calls predict well) and on **spare compute**. TensorRT-LLM's documentation frames the benefit as reducing latency when the GPU is underutilized at small batch sizes. At high concurrency the GPU is already busy, verification of rejected drafts is wasted work, and throughput can fall. Variants: draft-target (a separate small model with the same vocabulary), Medusa (extra prediction heads), EAGLE (a light layer on the target's hidden states), ReDrafter, lookahead decoding, and n-gram/prompt lookup (copies spans from the context, which works well when the agent quotes retrieved text or tool output).

## Parallelism

| Strategy | What is split | Communication | Helps with | Hurts / needs |
|---|---|---|---|---|
| **Tensor parallelism (TP)** | Each layer's weight matrices across GPUs | All-reduce **every layer**, latency-critical | Fitting a large model; **lower per-token latency** (each GPU does 1/N of each matmul) | Fast interconnect (NVLink/NVSwitch), so keep TP within a node; efficiency drops as N grows |
| **Pipeline parallelism (PP)** | Consecutive layer groups (stages) across GPUs | Activations passed stage to stage | Fitting a model across **nodes** over slower links; throughput with micro-batching | Does **not** cut single-request latency; pipeline bubbles |
| **Data parallelism (replicas)** | Nothing: full copies | None between replicas | **Throughput** and availability, linearly | Each replica must fit on its own GPU set |
| **Expert parallelism (MoE)** | Experts across GPUs | All-to-all token routing | Large MoE models | Load balance across experts |

Rules of thumb: use the **smallest TP that fits the model plus enough KV cache** for your target concurrency. Add **PP** only when one node isn't enough. Scale **throughput with replicas**, not with larger TP. Lab 2 computes this directly. Llama-3.1-70B serving 32 concurrent 8k-token sequences on 80 GB GPUs needs TP=4 at BF16 but TP=2 at NVFP4 (Blackwell only). The TP=2 answer means half the GPUs per replica, so twice the replicas for the same hardware.

## Implementation walkthrough

### Choosing a NIM profile instead of building engines yourself
NIM ships prebuilt, pre-validated profiles that combine precision and parallelism per GPU type. Start there:
```bash
docker run --rm --gpus all -e NGC_API_KEY $IMG list-model-profiles
# e.g. entries differing by precision (bf16 / fp8), tp (1/2/4/8), and latency vs throughput
docker run -d --gpus all --shm-size=16GB -e NGC_API_KEY \
  -e NIM_MODEL_PROFILE=<fp8-throughput-tp2-profile-id> \
  -v "$LOCAL_NIM_CACHE:/opt/nim/.cache" -p 8000:8000 $IMG
```
You can also set `NIM_TENSOR_PARALLEL_SIZE` and `NIM_PIPELINE_PARALLEL_SIZE`. The GPU count is their product. Multi-GPU runs need enough shared memory (`--shm-size`).

### Quantizing a custom or fine-tuned model with Model Optimizer
```python
import modelopt.torch.quantization as mtq
from modelopt.torch.export import export_hf_checkpoint

model = load_my_finetuned_model()              # HF / NeMo model
calib = representative_prompts(n=512)          # real agent prompts incl. tool schemas

def forward_loop(m):
    for batch in calib:
        m(batch)

# choose a preset from ModelOpt's quantization-config list (FP8, INT8 SmoothQuant, INT4 AWQ, NVFP4 ...)
model = mtq.quantize(model, mtq.INT8_SMOOTHQUANT_CFG, forward_loop)
export_hf_checkpoint(model, export_dir="ckpt-quantized")   # unified HF checkpoint for serving
```
Then **evaluate before promotion** with the same agent eval set as the baseline, using a canary rollout (Lesson 5):
```yaml
promotion_gate:
  tool_call_json_valid: ">= 0.99"
  task_success_delta_vs_bf16: ">= -0.01"   # max 1 point absolute drop
  p95_ttft_ms: "<= 800"
  p95_itl_ms:  "<= 40"
```

### Quick decision flow
```text
Doesn't fit?          -> FP8 (Hopper/Ada/Blackwell) or INT4-AWQ / NVFP4 (Blackwell) -> still no? TP within node -> PP across nodes
Fits, low concurrency -> free KV memory: quantize weights, FP8 KV cache, cap max context, then consider TP
ITL too high, low QPS -> speculative decoding, FP8/INT4 (fewer bytes/step), latency profile, larger TP
Throughput too low    -> more replicas, continuous batching + larger batch, FP8/NVFP4, throughput profile
```

## NVIDIA implementation
- **NIM for LLMs** selects an optimized profile per GPU automatically. Profiles encode precision (e.g., BF16, FP8), TP/PP size and latency vs throughput optimization. They are listed with `list-model-profiles` and pinned with `NIM_MODEL_PROFILE`. Parallelism can also be set with `NIM_TENSOR_PARALLEL_SIZE` and `NIM_PIPELINE_PARALLEL_SIZE`.
- **TensorRT-LLM** supports FP8, INT8 (SmoothQuant and weight-only), INT4 (AWQ/GPTQ) and FP4 formats, TP/PP/expert parallelism, and speculative decoding via draft-target, n-gram, Medusa, ReDrafter, EAGLE and lookahead.
- **TensorRT Model Optimizer (ModelOpt)** performs PTQ (including SmoothQuant and AWQ) and QAT through `mtq.quantize(model, config, forward_loop)`, and exports a unified Hugging Face checkpoint (`export_hf_checkpoint`) with formats including FP8, NVFP4 and INT4-AWQ for TensorRT-LLM, vLLM or SGLang.
- **Blackwell** GPUs add 5th-generation Tensor Cores with NVFP4 support; **Hopper** and **Ada** introduced FP8 Tensor Core support. Hardware generation therefore limits which quantized profiles are available.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| BF16 | Accuracy-critical step (planner, judge); you have the memory | Memory-constrained; high-volume worker | Highest memory; baseline speed |
| FP8 W8A8 | Default optimization on Hopper/Ada/Blackwell | Pre-Hopper GPUs without FP8 Tensor Cores | ~½ weight memory; faster decode and prefill; usually minimal accuracy loss |
| INT4-AWQ (weight-only) | Fitting large models on fewer/smaller GPUs; low-batch latency; edge | Heavy batch throughput serving; accuracy-sensitive tool use unvalidated | ~¼ weight memory; less gain at high batch |
| NVFP4 | Blackwell fleets needing max density/throughput | Non-Blackwell hardware; no eval pipeline | ~3.5× smaller than FP16; needs validation |
| Speculative decoding | Interactive, low-concurrency, predictable output (JSON, code, quoting) | Server already saturated; high-temperature creative output | ↓ ITL at low batch; can ↓ throughput at high batch |
| Larger TP | Model doesn't fit; need lower per-token latency | Just want more throughput (use replicas) | More GPUs per replica; all-reduce overhead |
| PP across nodes | Model exceeds one node | Latency-sensitive single requests | Enables huge models; bubbles; no latency gain |
| More replicas | Throughput / availability | Model doesn't fit one replica | Linear cost, linear throughput |

## Exam distinctions
- **"Quantization only saves memory; it's always slower."** Decode is bandwidth-bound, so fewer bytes per weight usually *speeds up* decode, and the freed memory raises concurrency.
- **"INT4 weight-only speeds up everything."** Its gain is largest at small batch. At large batch, dequantization overhead and compute-bound kernels shrink the benefit, and accuracy risk is higher than FP8.
- **"NVFP4 runs on any recent GPU."** Hardware-accelerated NVFP4 is a Blackwell feature. FP8 needs Hopper/Ada or newer.
- **"Speculative decoding trades quality for speed."** Verified speculative decoding is output-equivalent to the target model. The trade-off is compute: it helps at low batch and can hurt at high batch.
- **"Use tensor parallelism to increase throughput."** TP is for fit and per-request latency. Replicas scale throughput more efficiently.
- **"Pipeline parallelism lowers latency."** It lets a model span nodes. A single request still passes through every stage sequentially.
- **"The benchmark score didn't move, so the quantized model is safe for the agent."** Validate tool-call validity and multi-step success; small per-step errors compound.

## Technical self-assessment
1. Your agent serves 4 concurrent users on an H100 with a BF16 8B model. ITL is the complaint, and the GPU is far from saturated. Which two levers do you try first?
<details><summary>Answer</summary>Speculative decoding (low batch leaves spare compute; tool-call JSON is predictable, so acceptance is high) and FP8 weights (fewer bytes per decode step on an FP8-capable GPU). A latency-optimized NIM profile is a good third. Adding replicas won't lower ITL.</details>

2. A 70B model at BF16 must serve 32 concurrent 8k-token sessions on 80 GB GPUs. Why does TP=2 fail while TP=4 works, and what changes with NVFP4 on Blackwell?
<details><summary>Answer</summary>The KV cache needs 32 × 8,192 tokens × 320 KiB ≈ 86 GB. At TP=2 the usable memory (~140 GB after a ~10 % reserve and runtime overhead) doesn't even hold the ~141 GB of BF16 weights. At TP=4, ~280 GB usable minus 141 GB of weights leaves ~139 GB, which is enough. NVFP4 shrinks weights to ~40 GB, so TP=2 leaves ~100 GB for KV and fits (see Lab 2), once accuracy is validated.</details>

3. Why is TP kept within a node while PP can span nodes?
<details><summary>Answer</summary>TP needs an all-reduce after every layer, on the critical path of every token, so it needs NVLink/NVSwitch bandwidth and latency. PP only passes activations between stages, which tolerates slower inter-node networks.</details>

## Applied exam analysis

**Existing course bank Q25 · D4.5.** An LLM NIM offers an FP8 profile. The deployment is moving between GPU generations. What must be established before using that profile?

- **A.** Only that FP8 weights use fewer bits than BF16
- **B.** GPU architecture and backend/profile compatibility
- **C.** Only that both nodes run Linux
- **D.** That the Toolkit YAML parses

**Answer: B.** NIM profiles encode serving compatibility. Choose supported hardware/profile combinations and validate task behavior rather than selecting by precision name alone.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** Smaller numeric representation does not establish executable support.
- **C:** OS compatibility is insufficient for GPU kernel/profile support.
- **D:** YAML validity does not validate the inference engine against hardware.

## References
- Introducing NVFP4 for efficient and accurate low-precision inference (NVIDIA blog): https://developer.nvidia.com/blog/introducing-nvfp4-for-efficient-and-accurate-low-precision-inference/
- TensorRT-LLM speculative decoding: https://nvidia.github.io/TensorRT-LLM/advanced/speculative-decoding.html
- TensorRT Model Optimizer, PyTorch quantization guide: https://nvidia.github.io/TensorRT-Model-Optimizer/guides/_pytorch_quantization.html
- Model Optimizer, unified Hugging Face checkpoint export: https://nvidia.github.io/Model-Optimizer/deployment/3_unified_hf.html
- NIM for LLMs, configuration (TP/PP, profile variables): https://docs.nvidia.com/nim/large-language-models/1.14.0/configuration.html
- Model profiles in NIM for LLMs: https://docs.nvidia.com/nim/large-language-models/1.13.0/profiles.html
- Lin et al., "AWQ: Activation-aware Weight Quantization": https://arxiv.org/abs/2306.00978
- Xiao et al., "SmoothQuant": https://arxiv.org/abs/2211.10438
- Leviathan et al., "Fast Inference from Transformers via Speculative Decoding": https://arxiv.org/abs/2211.17192
- Shoeybi et al., "Megatron-LM" (tensor parallelism): https://arxiv.org/abs/1909.08053
