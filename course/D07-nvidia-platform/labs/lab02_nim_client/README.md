---
id: D07-LAB02
title: "A production-minded NIM client: readiness, LoRA, guided_json, reasoning, rerank"
subtopics: [D7.1, D7.6, D7.9, D7.4]
minutes: 50
live: optional
---
# Lab 2 · A production-minded NIM client

## Goal
Wrap a NIM endpoint the way an agent platform should, and test every behaviour offline against `nim_fakes.FakeNIM`:

- **readiness gating** on `GET /v1/health/ready`, using capped exponential backoff and a deadline,
- **LoRA adapter selection**: adapters loaded from `NIM_PEFT_SOURCE` appear in `GET /v1/models`, and a request picks one by putting its name in `model`,
- **guided decoding** with `guided_json`, either nested in `nvext` (early NIM releases) or at the top level (later 1.x releases),
- **Nemotron reasoning on/off**, using the mechanism each model family actually uses,
- **retries** that only cover transient statuses (429/5xx),
- **reranking** with the NeMo Retriever reranking NIM (`POST /v1/ranking` → `rankings[{index, logit}]`).

## Exam mapping
- *"Traffic hit the pod while the model was still loading"* → route on the readiness endpoint and keep liveness for restarts only. Readiness must wait out model download and engine load.
- *"Five business units, one GPU budget"* → five LoRA adapters on one base-model NIM, chosen per request by model name (D7.6).
- *"The agent's tool-call JSON sometimes fails to parse"* → use `guided_json` constrained decoding, not `response_format={"type":"json_object"}`, which accepts *any* JSON (D7.1, D2.2).
- *"Routing step must be fast, adjudication step benefits from thinking"* → one Nemotron deployment with reasoning toggled per request (D7.9).
- *"Retrying a 400 five times"* → caller errors aren't transient. Retry 429/503 with backoff and jitter only.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `wait_until_ready`**: poll `/v1/health/ready`. Treat `ConnectionError` as "not ready". The poll interval starts at `initial_poll_s`, doubles, and is capped at `max_poll_s`. Raise `NIMNotReady` if the next sleep would pass `timeout_s`. Return the seconds waited.
2. **TODO 2a `list_models`** / **2b `resolve_model`**: parse `/v1/models`. An entry is an adapter when `root` is set and differs from `id`. `resolve_model(None)` returns the base model. A loaded adapter returns its own name. An unknown adapter raises `UnknownModel`, or falls back to the base model when `strict=False`.
3. **TODO 3 `build_chat_payload`**: add `guided_json` under `nvext` or at the top level, depending on `guided_style`. Apply `REASONING_CONTROLS[family]`. For system-prompt families (`"detailed thinking on|off"`, `"/think"`/`"/no_think"`), the control phrase becomes the entire system prompt and the old system instructions move to the start of the first user turn. For Nemotron 3, set `chat_template_kwargs={"enable_thinking": bool}`. Don't mutate the caller's messages.
4. **TODO 4 `chat`**: POST `/v1/chat/completions`. Retry only `RETRYABLE` statuses, with delay `backoff_base_s × 2^attempt` plus ≤10% jitter. Parse and validate JSON when a schema was given (`validate_against_schema` is provided).
5. **TODO 5 `rerank`**: POST `{"model", "query": {"text"}, "passages": [{"text"}], "truncate": "END"}` to `/v1/ranking`. Sort by `logit`, map `index` back to the passage text, and keep `top_n`.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D07-nvidia-platform/labs/lab02_nim_client
python -m pytest D07-nvidia-platform/labs/lab02_nim_client
cd D07-nvidia-platform/labs/lab02_nim_client && PYTHONPATH=../../.. python solution.py
```

## Live mode
- **Self-hosted NIM:** `export NIM_BASE_URL=http://localhost:8000/v1` (and `NIM_MODEL=<the id /v1/models shows>`), then `python solution.py`. The demo waits for readiness first. Watch how long the first start takes compared with a restart that reuses the mounted cache (`-v $LOCAL_NIM_CACHE:/opt/nim/.cache`).
- **build.nvidia.com:** `export NVIDIA_API_KEY=nvapi-...`. The hosted API catalog has no container health endpoints, so the demo skips readiness and only exercises `guided_json`.
- If your NIM version rejects the top-level `guided_json`, switch to `guided_style="nvext"`. Check the structured-generation page of the NIM version you run.

## Checkpoints
1. Why is `/v1/health/live` the wrong gate for routing traffic to a fresh NIM pod?
2. A request names `llama3-8b-legal-lora`, but that adapter directory hasn't been copied to `NIM_PEFT_SOURCE` yet. What does NIM do, and what should your client do in a regulated flow (strict) compared with a best-effort flow?
3. Why is `guided_json` a stronger guarantee than a "respond in JSON" instruction plus retries? What does it still *not* guarantee (hint: semantic correctness)?
4. Your router uses Llama Nemotron Super v1 with reasoning off, and the adjudicator uses the same deployment with reasoning on. What else should change between the two calls (sampling settings from the model card)?

## Stretch goals
- Add streaming (`stream=true`) with a time-to-first-token measurement and a cancel on client timeout.
- Add a circuit breaker: after N consecutive 5xx, stop sending traffic for a cool-down, then send a half-open probe.
- Scrape `GET /v1/metrics` (Prometheus text) and alert when KV-cache usage stays near 1.0.
