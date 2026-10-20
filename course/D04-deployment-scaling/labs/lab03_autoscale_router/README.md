---
id: D04-LAB03
title: "Autoscale on the right signal, shed load, and cascade models"
subtopics: [D4.2, D4.8, D4.9]
minutes: 55
live: optional
---
# Lab 3 · Autoscale on the right signal, shed load, and cascade models

## Goal
Show with a simulator that CPU-based HPA never scales a GPU-bound LLM server during a burst. Show that queue depth and KV-cache utilisation do scale it, and that taking the max of both avoids the oscillation queue depth causes on its own. Then build the two guards every bursty agent platform needs: per-tenant token-rate limits with a bounded queue (429 vs 503 + Retry-After), and a small→large model cascade that escalates on low confidence or malformed output.

## Exam mapping
- "Pods show 15 % CPU while users wait 40 s": the scaling signal is wrong. Scale on `num_requests_waiting`, `gpu_cache_usage_perc` or TTFT through a custom/external metrics adapter.
- The HPA formula `desired = ceil(current × metric / target)`, the 10 % tolerance, the default 5-minute scale-down stabilization, and "multiple metrics → the largest proposal wins".
- Why pod start-up time (weight download, engine load) decides how many SLO misses a burst causes, and how a pre-populated model cache (NIMCache/PVC) helps.
- Rate-limit in **tokens** per tenant. Return 429 for "you are over quota" and 503 for "we are saturated". Bounded queues protect latency for the requests you do accept.
- Cascade vs router: a router decides *before* calling any model; a cascade pays for the small call and escalates *after* seeing its output.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `hpa_desired`**: `ceil(current × metric / target)`. Return `current` unchanged when `|ratio − 1| ≤ tolerance`. (`simulate_hpa` clamps to min/max, scales up at once, scales down only to the highest recommendation in the stabilization window, and delays new pods by `startup_ticks`.)
2. **TODO 2 `observe_metric`**: return what each metric reads. CPU: `0.10 + 0.15 × busy` (GPU-bound servers barely use CPU). Queue depth: waiting requests per ready pod. KV cache: fraction of capacity in use (`min(1, demand / capacity)`).
3. **TODO 3 `TokenBucket.try_take`**: refill by elapsed time × rate (capped at capacity). Take `cost` if available. Otherwise return `(False, seconds until enough)`, or `inf` if `cost > capacity`.
4. **TODO 4 `AdmissionController.submit`**: global bounded queue full → **503** with Retry-After ≈ `1 / drain_rps`. Tenant bucket refuses → **429** with the bucket's Retry-After. Otherwise enqueue → **202**. Check saturation first so a rejected request does not burn tenant quota.
5. **TODO 5 `cascade`**: call the small tier with `CASCADE_SYSTEM`. Accept if `parse_confident` succeeds and confidence ≥ threshold. Otherwise call the large tier. Cost includes **both** calls.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest D04-deployment-scaling/labs/lab03_autoscale_router
python -m pytest D04-deployment-scaling/labs/lab03_autoscale_router
cd D04-deployment-scaling/labs/lab03_autoscale_router && PYTHONPATH=../../.. python solution.py
```

## Live mode
With `NVIDIA_API_KEY` or `NIM_BASE_URL` set, the demo runs one cascade against a real endpoint. It uses the same model for both tiers unless you point the tiers at different models. A small model's self-reported confidence is a weak signal. In production, prefer a verifier, such as a schema check, unit test, retrieval-grounding check or reward/judge model, and calibrate the threshold on labelled traffic. To see real autoscaling signals, scrape a local NIM's `/v1/metrics` endpoint and look at `num_requests_waiting`, `num_requests_running`, `gpu_cache_usage_perc` and `time_to_first_token_seconds`.

## Checkpoints
1. In the burst demo, why does the KV-cache-only policy change replica count more often than queue+KV?
2. Cutting start-up from 120 s to 30 s removed most SLO violations. List three ways to cut NIM pod start-up in Kubernetes.
3. A tenant gets 429 while the platform is idle. Is that a bug? When would you still want it?
4. Your cascade escalates 70 % of traffic. Is it still saving money? Write the inequality.

## Stretch goals
- Add a TTFT-p95 metric (from a latency model) as a third HPA input.
- Add priority classes: interactive requests jump the queue, batch/offline agent jobs are shed first.
- Make the cascade use a verifier function instead of self-reported confidence, and measure escalation rate against accuracy on a labelled set.
