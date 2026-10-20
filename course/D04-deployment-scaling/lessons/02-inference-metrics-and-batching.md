---
id: D04-L02
title: "Inference Metrics, Continuous Batching and the KV Cache"
subtopics: [D4.3, D4.4]
minutes: 45
---
# Inference Metrics, Continuous Batching and the KV Cache

> After this lesson you can map a latency complaint to the right metric (TTFT, ITL, throughput, tail percentile) and explain which serving mechanism (continuous batching, paged KV cache, prefix caching, chunked prefill) moves it.

## Scope and prerequisites

**Prerequisites:** Inference request lifecycle and serving capacity. Preparatory readings: [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](01-nim-containers-and-kubernetes.md).

**Official study-guide objective references:** 4.3, 7.4. **Local course tags:** D4.3, D4.4. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Two phases with different bottlenecks
2. The metrics and what each exposes
3. Batching strategies
4. KV-cache memory management

## Problem and design context

"The agent is slow" can mean any of four things: the first token takes long to arrive, tokens stream slowly, the server can't take more users, or a few requests are terrible while the average looks fine. Each has a different cause and a different fix. Agents make this harder. One user task becomes 5–20 LLM calls, each re-sending a long shared prefix (system prompt, tool schemas, history). Per-call latency multiplies into task latency, and prefill of repeated context dominates cost. The exam expects you to reason from the two phases of LLM inference to the metric that exposes a problem and the batching or caching feature that fixes it.

## Two phases with different bottlenecks
- **Prefill (context phase).** The whole prompt is processed in parallel to build the **KV cache** (the attention keys and values for every prompt token, in every layer) and emit the first token. It is compute-heavy and scales with prompt length.
- **Decode (generation phase).** One token per sequence per forward pass, each attending over the KV cache. Every step must stream the model weights from GPU memory, so at small batch sizes decode is **memory-bandwidth-bound**. The GPU's arithmetic units sit mostly idle.

That asymmetry is why batching works. Adding more sequences to one decode step reuses the same weight read, so aggregate throughput climbs steeply while each sequence's step time rises only slightly.

## The metrics and what each exposes

| Metric | Definition (benchmark convention) | Exposes | Typical fixes |
|---|---|---|---|
| **TTFT** (time to first token) | Request sent → first token received. Includes queueing, prefill and network | Queueing under load; long prompts; slow prefill | Scale out; prefix caching; shorter prompts; chunked prefill; limit max concurrency per replica |
| **ITL / TPOT** (inter-token latency / time per output token) | `(e2e − TTFT) / (output_tokens − 1)`, the decode phase only | Batch too large; prefill stalls interleaved with decode; slow memory bandwidth | Lower max batch; chunked prefill; speculative decoding; quantization; faster GPU |
| **E2E latency** | TTFT + generation time | What a non-streaming agent step actually waits for | Fewer output tokens; everything above |
| **TPS per user** | Output tokens / that request's e2e latency (tends toward 1/ITL for long outputs) | Perceived streaming speed | Same as ITL |
| **System throughput** | Total output tokens/s (or requests/s) across all requests | Capacity and cost per token | Larger batches; continuous batching; quantization; more replicas |
| **Concurrency** | Requests in flight at once | Load level the other numbers were measured at | A benchmark number without its concurrency is meaningless |
| **p95 / p99** | Tail percentiles of any latency | What your worst-off users see; what SLOs are written against | Queue limits, admission control, headroom |

Two relations to keep in mind:
- **Little's law:** in-flight requests = arrival rate × time in system. At a fixed arrival rate, if latency doubles, concurrency doubles, KV-cache pressure rises and latency climbs further. That is the feedback loop behind a latency "cliff".
- **The throughput–latency curve.** Raising concurrency raises throughput until the GPU saturates, while ITL rises steadily and TTFT explodes once requests start queueing:

```text
throughput ▲                         ______ saturation
 (tok/s)   │                 ___----
           │           __---
           │       _--               ITL   ▲            /
           │    _-                   (ms)  │         _-/
           │  /                            │    __--
           │ /                             │_--
           └──────────────────▶            └──────────────────▶
              concurrency                     concurrency
   Pick max concurrency per replica at the knee that still meets p95 TTFT and ITL SLOs.
```

## Batching strategies
- **Static batching** waits to gather N requests and runs them together until the *longest* finishes. Short outputs sit idle as padding, and new arrivals wait for the whole batch to drain. Output length varies a lot for agents (a tool call is 30 tokens, a report is 800), so this is wasteful.
- **Dynamic batching** (request-level) groups requests that arrive within a time window. It suits fixed-cost models such as embedders and rerankers, but still works at request granularity.
- **Continuous / in-flight batching** schedules at *iteration* granularity. After every forward pass, finished sequences leave and waiting ones join, and new sequences' prefill can share an iteration with others' decode. TensorRT-LLM calls this **in-flight batching**. It is the default in modern engines and the main reason one GPU can serve dozens of concurrent agent calls.

## KV-cache memory management
KV cache per token = `2 × layers × kv_heads × head_dim × bytes`. For Llama-3.1-8B at FP16 that is 128 KiB/token, so a single 8k-token sequence holds about 1 GiB (Lab 2). The KV cache, not compute, is what limits concurrency.
- **Paged KV cache / PagedAttention.** The cache is split into fixed-size blocks handed out on demand by a block manager, like virtual-memory pages. This removes the waste of reserving max-length contiguous buffers per request and lets more sequences fit.
- **Prefix caching / KV-cache reuse.** If a new request starts with the same tokens as an earlier one (the same system prompt and tool schemas, or the same conversation so far), its KV blocks are reused and that prefix is not prefilled again. For agents this is often the single biggest TTFT and cost win. It only helps if the prefix is **byte-identical**: putting a timestamp or request ID at the top of the system prompt destroys every hit.
- **Chunked prefill (chunked context).** A long prompt is split into chunks processed across several iterations alongside decode steps. Running decoders then don't stall behind a 30k-token prefill, which smooths ITL at a small TTFT cost.
- **KV offload.** Evicted blocks move to host memory instead of being discarded, which raises effective cache capacity for long multi-turn sessions.
- **Disaggregated serving.** Prefill and decode run on separate GPU pools and the KV cache is transferred between them, so each pool is sized and tuned for its own bottleneck. NVIDIA Dynamo implements this, together with a KV-aware router that sends a request to the worker already holding its prefix.

```mermaid
flowchart LR
  subgraph Iteration k
   P[prefill: new req C<br/>prefix blocks reused] --- D[decode: A, B one token each]
  end
  Q[(waiting queue)] -->|free slot| P
  D -->|A finished| X[slot freed at k+1]
  KV[(paged KV blocks<br/>shared prefix = same blocks)] -.-> P
  KV -.-> D
```

## Implementation walkthrough

### Measure TTFT and ITL from the client
```python
import time
from openai import OpenAI
c = OpenAI(base_url="http://localhost:8000/v1", api_key="x")
t0 = time.perf_counter(); first = None; n = 0
for ch in c.chat.completions.create(model="meta/llama-3.1-8b-instruct", stream=True,
        max_tokens=256, messages=[{"role": "user", "content": "Summarise PagedAttention."}]):
    if ch.choices and ch.choices[0].delta.content:
        n += 1; first = first or time.perf_counter()
end = time.perf_counter()
print("TTFT", first - t0, "ITL~", (end - first) / max(1, n - 1))
```
For real benchmarking, use NVIDIA **AIPerf** (the successor to GenAI-Perf). Sweep concurrency with fixed input/output lengths that match your agent's real distribution, and report TTFT, ITL, throughput and their percentiles at each level.

### Watch the server side
NIM publishes Prometheus metrics at `/v1/metrics`. The latency metrics are histograms, so you compute tail percentiles in PromQL:
```text
# p95 TTFT over 5 minutes
histogram_quantile(0.95, sum by (le) (rate(time_to_first_token_seconds_bucket[5m])))
# p95 time per output token (ITL)
histogram_quantile(0.95, sum by (le) (rate(time_per_output_token_seconds_bucket[5m])))
# generation throughput (tokens/s)
sum(rate(generation_tokens_total[1m]))
# pressure signals
max(gpu_cache_usage_perc)   sum(num_requests_waiting)   sum(num_requests_running)
```
Reading them together: rising `num_requests_waiting` plus rising TTFT with flat ITL means you need more replicas. Rising ITL with `gpu_cache_usage_perc` near 1 means the batch is too full; lower max concurrency or add capacity. A high `prompt_tokens_total` rate relative to `generation_tokens_total` in an agent means prefill dominates, which is where prefix caching and context trimming pay off.

### Turn on the knobs
```bash
docker run ... \
  -e NIM_ENABLE_KV_CACHE_REUSE=1 \   # prefix caching / KV cache reuse
  -e NIM_MAX_MODEL_LEN=16384 \       # smaller max context -> more concurrent sequences fit
  -e NIM_MAX_NUM_SEQS=64 \           # cap sequences per iteration (concurrency per replica)
  $IMG
```
Keep agent prompts cache-friendly: put static content first (system prompt, tool schemas, few-shot examples), put dynamic content (retrieved docs, user turn, timestamps) last, and never reorder tool definitions between calls.

Lab 1 builds an iteration-level simulator of exactly these mechanics. In it, continuous batching beats static on both throughput and p95 TTFT; prefix caching cuts TTFT only when prefixes are shared; and raising `max_batch` raises throughput and ITL together.

## NVIDIA implementation
- **TensorRT-LLM** (a NIM back-end) implements in-flight batching, a paged KV cache, KV-cache reuse and chunked context. Its attention documentation describes context-phase and generation-phase sequences being processed in the same batch.
- **NIM for LLMs** exposes these through environment variables: `NIM_ENABLE_KV_CACHE_REUSE`, `NIM_MAX_MODEL_LEN`, `NIM_MAX_NUM_SEQS`, `NIM_MAX_BATCH_SIZE`, `NIM_KVCACHE_PERCENT` (fraction of GPU memory for KV cache), `NIM_ENABLE_KV_CACHE_HOST_OFFLOAD`. Profiles tuned for *latency* or *throughput* encode different batch/parallelism trade-offs.
- **NIM metrics**: `time_to_first_token_seconds`, `time_per_output_token_seconds`, `e2e_request_latency_seconds` (histograms); `num_requests_running`, `num_requests_waiting`, `gpu_cache_usage_perc` (gauges); `prompt_tokens_total`, `generation_tokens_total`, `request_success_total`, `request_failure_total` (counters). Set `NIM_PER_REQ_METRICS_ENABLE=1` to add per-request metrics to API responses.
- **AIPerf** is NVIDIA's benchmarking client. It defines ITL as `(e2e − TTFT)/(output_tokens − 1)` and TPS per user as output length ÷ e2e latency.
- **NVIDIA Dynamo** provides disaggregated prefill/decode serving and KV-cache-aware routing across workers, for large multi-node deployments.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Raise max concurrency per replica | Throughput/cost matters more than per-user speed (batch agents, offline evals) | Interactive SLO on ITL is already tight | ↑ throughput, ↑ ITL, ↑ KV pressure |
| Lower max concurrency, add replicas | Strict interactive latency | GPU budget is fixed | ↓ ITL, ↑ $/token |
| Prefix caching | Agents and chat with a stable system prompt/tools/history | Every prompt is unique, or the prefix changes per call | ↓ TTFT and prefill compute; uses KV memory for cached blocks |
| Chunked prefill | Mixed long-prompt and streaming traffic; ITL spikes | Pure short-prompt traffic | Smoother ITL; slightly ↑ TTFT for long prompts |
| Cap `NIM_MAX_MODEL_LEN` | Real prompts are far below the model's max context | Some tasks truly need long context (route them elsewhere) | ↑ concurrency per GPU |
| Disaggregated prefill/decode | Large scale, long prompts plus long outputs, multi-node | Single GPU or small fleets | Better utilisation at scale; more moving parts |

## Exam distinctions
- **"Throughput and latency improve together."** Past the knee, more concurrency raises throughput a little and latency a lot. Batching trades per-user ITL for aggregate tokens/s.
- **"ITL includes TTFT."** It does not. ITL measures the decode phase; TTFT covers queueing and prefill. A slow first token with fast streaming points to queueing or prefill, not decode.
- **"Report the mean latency."** SLOs and alerts use p95/p99. Under load the mean hides the tail that users complain about.
- **"Prefix caching speeds up decode."** Mainly it removes repeated *prefill* (lower TTFT and compute). Any ITL gain is indirect, from less prefill interference.
- **"Continuous batching needs requests of equal length."** That describes static batching. Continuous batching exists to handle unequal lengths.
- **"Paged attention makes the KV cache smaller per token."** It cuts *fragmentation and over-reservation*; bytes per token are unchanged. KV-cache precision (e.g., FP8) or GQA reduces bytes per token.
- **"A throughput number is enough to compare two servers."** Without concurrency, input/output lengths and percentiles, it isn't comparable.

## Technical self-assessment
1. After a release, p95 TTFT doubled but ITL is unchanged and `num_requests_waiting` is flat. The new version injects the current timestamp at the top of the system prompt. What happened?
<details><summary>Answer</summary>The prefix is no longer identical between calls, so KV-cache reuse (prefix caching) stopped hitting and every call re-prefills the full system prompt and tool schemas. Move dynamic content after the static prefix.</details>

2. An interactive agent meets its TTFT SLO but users complain that answers "type slowly". `gpu_cache_usage_perc` sits near 0.95. Which metric and which knob?
<details><summary>Answer</summary>ITL (time per output token). The batch is very full, so each decode step is slower. Lower max concurrency per replica (e.g., <code>NIM_MAX_NUM_SEQS</code>) and add replicas, or use a latency-optimized profile, chunked prefill or speculative decoding.</details>

3. Why does static batching hurt agent workloads more than it would a fixed-length classification workload?
<details><summary>Answer</summary>Agent outputs vary widely in length (short tool calls, long answers). Static batches run until the longest sequence ends, so short ones waste slots and new requests queue behind the batch. Continuous batching refills slots every iteration.</details>

## Applied exam analysis

**Existing course bank Q22 · D4.4.** A Triton stateful model receives multi-request sessions whose hidden state must remain associated with the correct sequence. Which serving mechanism fits?

- **A.** Dynamic batching without sequence metadata
- **B.** A shared model repository folder named after the user
- **C.** Only a larger max_batch_size
- **D.** Sequence batching with sequence lifecycle metadata

**Answer: D.** Triton’s sequence scheduler coordinates stateful sequences. Sequence identity and lifecycle metadata are essential to correct scheduling.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **A:** It does not preserve the requested stateful sequence contract.
- **B:** File names do not associate live requests with state.
- **C:** Batch capacity does not identify sessions.

## References
- NIM for LLMs, observability / metrics: https://docs.nvidia.com/nim/large-language-models/1.12.0/observability.html
- NIM benchmarking, LLM metrics definitions: https://docs.nvidia.com/nim/benchmarking/llm/latest/metrics.html
- AIPerf: https://github.com/ai-dynamo/aiperf
- TensorRT-LLM, attention / in-flight batching / paged KV cache / chunked context: https://nvidia.github.io/TensorRT-LLM/advanced/gpt-attention.html
- NVIDIA Dynamo, disaggregated serving: https://docs.nvidia.com/dynamo/v1.2.1/design-docs/disaggregated-serving
- Kwon et al., "Efficient Memory Management for LLM Serving with PagedAttention" (vLLM): https://arxiv.org/abs/2309.06180
- Yu et al., "Orca: A Distributed Serving System for Transformer-Based Generative Models" (iteration-level scheduling), OSDI 2022: https://www.usenix.org/conference/osdi22/presentation/yu
- Agrawal et al., "Sarathi-Serve" (chunked prefill): https://arxiv.org/abs/2403.02310
