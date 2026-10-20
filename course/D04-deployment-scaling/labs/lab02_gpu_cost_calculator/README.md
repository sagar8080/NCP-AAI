---
id: D04-LAB02
title: "GPU memory, sizing and self-host vs API cost calculator"
subtopics: [D4.5, D4.6, D4.11]
minutes: 45
live: none
---
# Lab 2 · GPU memory, sizing and self-host vs API cost calculator

## Goal
Turn sizing questions into arithmetic. You will compute weight memory by precision (BF16, FP8, INT4-AWQ, NVFP4 including scale overhead), KV-cache bytes per token for GQA models, and how many concurrent sequences fit. You will then find the smallest tensor-parallel size for a target load, show that agent token use grows superlinearly with steps, and find where self-hosting beats a per-token API.

## Exam mapping
- "Will a 70B model fit on one 80 GB GPU at FP16?" (No: about 141 GB of weights alone.) "At FP8?" (The weights fit, but there is little room left for KV cache.)
- Why quantizing weights frees KV budget and so raises max concurrency, and why KV-cache precision is a separate knob.
- Why long contexts cut concurrency linearly, and why TP is chosen for *memory* and latency.
- Why an 8-step agent costs far more than 8× a single call, and why prefix caching or cached-input pricing matters.
- Why self-host cost is a step function of volume (you pay for idle GPUs), so break-even needs a capacity check.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `weights_gb`**: `params × bytes/param`. Use `BYTES_PER_PARAM`, which already includes block-scale overhead for 4-bit formats (INT4-AWQ: one FP16 scale per 128 weights; NVFP4: one FP8 E4M3 scale per 16 values).
2. **TODO 2 `kv_bytes_per_token`**: `2 × layers × kv_heads × head_dim × bytes`. Use **KV** heads (GQA: Llama 3.1 has 8 of them), not query heads. Expected: 128 KiB/token for Llama-3.1-8B at FP16 and 320 KiB for 70B.
3. **TODO 3 `max_concurrent_sequences`**: KV budget = `n_gpus × (mem × usable_frac − overhead) − weights`, divided by `kv_bytes_per_token × tokens_per_seq`. TP shards weights *and* KV, so the pool adds up across GPUs. `min_tensor_parallel` (given) then picks the smallest TP in {1, 2, 4, 8}.
4. **TODO 4 `task_tokens`**: step *i* re-sends `system + user + i × (output + observation)`. Return total input, total output, `cacheable_input` (everything that repeats a previous call's prefix) and the last call's context size.
5. **TODO 5 `api_cost_per_task`**: price uncached input, cached input (with the discount) and output per million tokens.
6. **TODO 6 `compare`**: replicas needed for the volume (at least `min_replicas` for availability) → monthly self-host cost vs `tasks × API $/task` → winner.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest D04-deployment-scaling/labs/lab02_gpu_cost_calculator
python -m pytest D04-deployment-scaling/labs/lab02_gpu_cost_calculator
cd D04-deployment-scaling/labs/lab02_gpu_cost_calculator && python solution.py
```
All prices and throughputs in the demo are **hypothetical inputs** chosen to make the arithmetic visible. Replace them with your own quotes and your own measured throughput (from a load test of your NIM with AIPerf).

## Live mode
None. This lab is pure arithmetic. To calibrate it, measure `throughput_tok_s_per_replica` on your own hardware with a realistic prompt/output mix, and read the actual profile (precision, TP) your NIM selected from its startup logs or `list-model-profiles`.

## Checkpoints
1. Llama-3.1-70B at BF16 needs TP=4 on 80 GB GPUs for 32 × 8k sequences, but NVFP4 needs only TP=2. What *hardware* constraint comes with NVFP4, and what must you validate before you ship it?
2. Doubling agent steps from 8 to 16 roughly triples input tokens here. Which two design changes attack this most directly?
3. The naive break-even (monthly cost ÷ API $/task) can sit above the fleet's capacity. What does that tell you, and how does `compare` handle it?
4. Name three costs of self-hosting that GPU-hours leave out.

## Stretch goals
- Add FP8 KV cache and compare concurrency at 32k context.
- Weight input and output tokens differently in the throughput model (prefill is much cheaper per token than decode).
- Add a "reserved + burst to API" hybrid: self-host a baseline and overflow peaks to the API. Find the best baseline size.
