---
id: D07-LAB01
title: "NIM deployment planner: profile selection and MIG placement"
subtopics: [D7.1, D7.7, D7.11]
minutes: 45
live: none
---
# Lab 1 · NIM deployment planner: profile selection and MIG placement

## Goal
Write the logic a platform engineer runs in their head before deploying NIM microservices:

1. estimate how much GPU memory a model's weights need at a given precision,
2. decide which **NIM model profile** runs on a given node. This covers auto-selection, a pinned `NIM_MODEL_PROFILE`, an offline-throughput objective and LoRA,
3. pack several small NIMs (embedding, reranking, NemoGuard safety models) onto **MIG instances** of one GPU, and reject GPUs that don't support MIG.

The manifest in `profiles_manifest.json` is modelled on the metadata `list-model-profiles` prints for NIM for LLMs 1.x profiles (`llm_engine`, `precision`, `tp`, `pp`, `profile` = latency|throughput, `gpu`, `feat_lora`). It adds a per-GPU memory estimate like the one NIM 2.x shows (`[requires >=18 GB/gpu]`). The IDs are SHA-256 hashes of the descriptions and stand in for real 64-character profile IDs.

## Exam mapping
- *"Containers fail on the new GPU pool after we pinned a profile."* → Optimized TensorRT-LLM profiles are tied to a GPU model. Run `list-model-profiles` on the target hardware, then pin a compatible profile or unset the variable.
- *"Why didn't NIM pick the throughput profile for our batch job?"* → The documented auto-selection prefers latency profiles and higher TP. For offline batch work, pick throughput profiles explicitly (fewest GPUs per replica, more replicas).
- *"The GPU is an L40S/L4, so NIM falls back to …"* → If no optimized profile matches, NIM uses a generic profile (vLLM/SGLang, or a TensorRT-LLM engine built locally).
- *"Put embed + rerank + safety NIMs on one H100 with isolation"* → MIG (hardware-isolated memory and compute), not time-slicing or MPS. MIG isn't available on L40S/L4.
- Weights are roughly params × bytes/param: 70B in BF16 is about 140 GB, so it needs at least 2×80 GB. The KV cache comes on top.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `weights_gb`**: return `params_billion × BYTES_PER_PARAM[precision]`. Raise `ValueError` for unknown precisions.
2. **TODO 2a `is_compatible`**: a profile fits a node when `tp × pp ≤ GPU count`, `min_gpu_mem_gb ≤ GPU memory`, and (for *optimized* profiles only) the profile's `gpu` tag matches the node's GPU name.
   **TODO 2b `rank_key`**: return a sort key that reproduces the documented order. Optimized comes before generic, then engine `tensorrt_llm > vllm > sglang`, then precision `int4_awq > fp8 > int8 > fp16 > bf16`, then the highest TP, then latency before throughput.
3. **TODO 3 `select_profile`**:
   - `env_profile` (the value of `NIM_MODEL_PROFILE`) can be an ID or a description. `"default"` or `None` means auto. An unknown profile raises `ProfileError`. An incompatible one raises `ProfileError` that lists the compatible alternatives.
   - `objective="throughput"` means among compatible *optimized throughput* profiles, choose the one with the fewest GPUs per replica, and report `replicas = GPUs // (tp × pp)`.
   - `lora=True` limits the choice to LoRA-capable profiles.
   - Otherwise choose the best compatible profile by `rank_key`. This falls back to generic profiles automatically.
4. **TODO 4a `smallest_fitting_profile`** / **4b `plan_mig`**: choose the smallest MIG profile with `memory ≥ need × (1 + headroom)`. Pack first-fit-decreasing into each GPU's compute-slice and memory-slice budget (H100 80GB has 7 compute and 8 memory slices). Raise `PlacementError` for GPUs that don't support MIG, services that are too big, or overflow.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D07-nvidia-platform/labs/lab01_nim_deploy_planner   # grade your work
python -m pytest D07-nvidia-platform/labs/lab01_nim_deploy_planner                      # reference solution
cd D07-nvidia-platform/labs/lab01_nim_deploy_planner && PYTHONPATH=../../.. python solution.py   # demo
```

## Live mode
None. This lab is pure planning logic. To compare with reality on a GPU host, run these (read-only):
```bash
docker run --rm --gpus=all -e NGC_API_KEY=$NGC_API_KEY <nim_llm_image> list-model-profiles
nvidia-smi mig -lgip      # GPU instance profiles this GPU supports
nvidia-smi mig -lgipp     # the exact placements (start slots) allowed
```
Compare the real compatible/incompatible split with what your `is_compatible` predicts. Real MIG placement also has start-slot rules that this lab's slice budget ignores, so `-lgipp` is the source of truth.

## Checkpoints
1. On 8×H100, auto-selection gives one TP2 latency profile ×4 replicas, and the throughput objective gives TP1 ×8. Which one gives lower p95 latency for a single interactive user, and which gives more tokens/s per GPU for a batch job?
2. Why is a pinned optimized profile ID a portability hazard in a shared Helm chart, and what should the chart do instead?
3. Why does the planner put the two 17 GB NemoGuard models on `1g.20gb` rather than `2g.20gb`? What would you give up by choosing `2g.20gb`?
4. Your cluster has L40S nodes only. How do you isolate the safety NIM from bursts on the embedding NIM?

## Stretch goals
- Add a `low_memory` class (weights fit, but not full context), like NIM 2.x does. Suggest a smaller max model length instead of rejecting the profile.
- Model MIG start-slot placement rules from the `-lgipp` output and make the packer respect them.
- Add a cost function: given GPU-hour prices you supply, choose between "one TP2 replica" and "two TP1 replicas" for a target QPS.
