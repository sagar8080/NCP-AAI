---
id: D04-LAB01
title: "Simulate an LLM server: batching, prefix caching and the latency/throughput curve"
subtopics: [D4.3, D4.4]
minutes: 50
live: optional
---
# Lab 1 · Simulate an LLM server: batching, prefix caching and the latency/throughput curve

## Goal
Build a small iteration-level simulator of an inference engine and use it to *see* why continuous (in-flight) batching beats static batching, why prefix caching (KV-cache reuse) cuts TTFT for agents, and why raising concurrency raises throughput and ITL together. You will compute TTFT, ITL, p95/p99 and tokens/s exactly the way benchmarking tools define them.

## Exam mapping
- Which metric a symptom maps to: "first word is slow" → TTFT (queueing + prefill); "text streams slowly" → ITL; "we can't serve enough users" → throughput / max concurrency.
- Why continuous batching raises throughput and cuts queueing without changing the model.
- Why prefix caching helps agents (same system prompt + tool schemas every call) and does nothing for unique prompts.
- Why p95/p99 latency, not the mean, belongs in an SLO, and how to pick the max-concurrency knee.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
The engine model (in the `solution.py` docstring): one iteration = one forward pass;
`iteration_ms = decode_base_ms + decode_per_seq_ms × decode_width + prefill_ms_per_token × prefilled_tokens`.
Newly admitted requests are prefilled in the iteration they join, which emits their first token.

1. **TODO 1 `percentile`**: nearest-rank percentile. p95 of 20 values is the 19th smallest. Tail percentiles are what SLOs are written against.
2. **TODO 2 `inter_token_latency`**: `(e2e − TTFT) / (output_tokens − 1)`. ITL leaves out TTFT; it measures the decode phase only.
3. **TODO 3 `iteration_ms`**: implement the cost formula above. Note what dominates each term: the fixed base is reading weights from HBM once per step (memory-bound decode), so adding sequences to a batch is cheap. That is why batching works.
4. **TODO 4 `admit`**: the two scheduling policies. *Continuous*: at every iteration boundary, fill every free slot. *Static*: admit a new batch only when the previous batch has fully drained. The simulator also charges static batches for their original width until they drain, which models padding waste.
5. **TODO 5 `PrefixCache.tokens_to_prefill`**: if caching is enabled and this `prefix_id` has been seen, prefill only `prompt_tokens − prefix_tokens`. Otherwise register the prefix and prefill everything.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest D04-deployment-scaling/labs/lab01_serving_simulator   # your work
python -m pytest D04-deployment-scaling/labs/lab01_serving_simulator                      # reference
cd D04-deployment-scaling/labs/lab01_serving_simulator && PYTHONPATH=../../.. python solution.py
```
The demo prints the 4 combinations of {static, continuous} × {prefix cache off, on} and a concurrency sweep (`max_batch` 1 → 32). As batch size grows, throughput rises, ITL rises, and TTFT falls sharply once the server stops queueing.

## Live mode
With `NVIDIA_API_KEY` (build.nvidia.com) or `NIM_BASE_URL=http://localhost:8000/v1` set, the demo also calls `measure_live()`. It streams a chat completion and prints measured TTFT and approximate ITL (per streamed chunk; a chunk can hold more than one token). Against a local NIM, run it while a second shell loads the server, for example with a loop of concurrent requests. TTFT climbs first, because requests queue and prefill competes with decode. For rigorous numbers use NVIDIA's benchmarking tool (AIPerf, formerly GenAI-Perf) rather than this script.

## Checkpoints
1. At `max_batch=8`, continuous batching improves throughput *and* p95 TTFT over static. Name the two mechanisms responsible.
2. Prefix caching lowered ITL a little as well as TTFT. Why? (Hint: prefill of new arrivals shares iterations with decoding sequences.)
3. From the sweep, which `max_batch` would you choose for an interactive agent with a p95 TTFT SLO of 1 s and an ITL SLO of 25 ms? What would you do if no value met both?
4. Mean TTFT and p99 TTFT diverge sharply under load. Which one would you alert on, and why?

## Stretch goals
- Add **chunked prefill**: cap prefill tokens per iteration (e.g. 512) and carry the remainder over. Watch ITL spikes fall and TTFT rise slightly.
- Make the prefix cache an LRU with a token budget and show the hit rate collapse when many distinct system prompts compete.
- Add a KV-cache capacity limit in tokens instead of `max_batch`, and preempt (evict and recompute) when it overflows.
