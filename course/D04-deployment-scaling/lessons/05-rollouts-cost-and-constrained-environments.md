---
id: D04-L05
title: "Shipping Safely and Cheaply: Rollouts, Cost Models and Air-Gapped Deployment"
subtopics: [D4.10, D4.11, D4.12]
minutes: 45
---
# Shipping Safely and Cheaply: Rollouts, Cost Models and Air-Gapped Deployment

> After this lesson you can release a new agent version (prompt + tools + model) with canary or shadow traffic and a rollback trigger, estimate cost per task and self-host break-even, and deploy NIM where there is no internet.

## Scope and prerequisites

**Prerequisites:** Release evaluation, serving capacity and external state. Preparatory readings: [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](../../D03-evaluation-tuning/lessons/03-eval-suites-ci-and-nat-profiler.md); [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](01-nim-containers-and-kubernetes.md); [D04-L04 · Scalable Agent Services: Externalized State, Model Routing and Backpressure](04-stateless-services-routing-backpressure.md).

**Official study-guide objective references:** 4.2, 4.5. **Local course tags:** D4.10, D4.11, D4.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Version the bundle, not the parts
2. Rollout strategies
3. Cost modeling
4. Edge, on-prem and air-gapped constraints

## Problem and design context

Agent behaviour depends on a **bundle**: model weights and serving profile, system prompt, tool schemas and implementations, guardrail configuration, retrieval index and decoding parameters. Change any one and behaviour changes, often in ways offline evals miss. The exam tests whether you roll these out as a unit with production guardrails, whether you can reason about what a task really costs, and whether you know how NIM runs when the cluster cannot reach NGC.

## Version the bundle, not the parts
```yaml
# agent-release.yaml: one immutable, content-addressed release
release: support-agent@2026.09.3
model:
  image: nvcr.io/nim/meta/llama-3.1-70b-instruct:<tag>
  profile: <profile-id>              # pinned: same precision / TP everywhere
  served_name: support-llm
prompts:
  system: prompts/system@sha256:4be1...
tools:
  schema_bundle: tools/v14.json       # names, args, descriptions (tool descriptions are prompts too)
  implementations: tools-svc:1.8.2
guardrails: guardrails/config@v7
retrieval_index: kb-2026-09-20
decoding: {temperature: 0.2, max_tokens: 1024}
eval_baseline: evals/support@2026.09.2   # the scores this release must match or beat
```
Why bundle: a prompt tuned for model A may break tool calling on model B; a renamed tool argument breaks every prompt's few-shot examples; a rollback of only the model leaves a prompt that references a tool that no longer exists. Deploy, route and roll back by **release ID**. Stamp the release ID on every trace, so a regression can be tied to the release that caused it.

## Rollout strategies

| Strategy | Mechanism | What it proves | Agent-specific caveat |
|---|---|---|---|
| **Blue/green** | Two full environments; switch all traffic at once; keep blue warm for instant rollback | The new stack works end-to-end | Double GPU capacity during the switch; keep blue's model cache warm or rollback isn't instant |
| **Canary** | Small % of traffic (1 → 5 → 25 → 100) to the new release, with automated gates | Real-traffic quality, cost and latency at limited blast radius | Route by **session**, not by request: a session must not flip versions mid-task (state and prompt formats differ) |
| **Shadow (dark launch)** | Mirror live requests to the new release; discard its responses | Behaviour on real inputs with zero user impact | Side effects: shadow tools must be **read-only or stubbed** (no double emails, orders, tickets). Costs a full extra copy of inference |
| **A/B test** | Split users to compare a business metric with statistical rigour | Which version is *better*, not just *safe* | Needs enough traffic for significance (see D3.12) |
| **Feature flag** | Toggle prompt/tool variants inside one deployment | Fast iteration on prompts | Still log the effective bundle per request |

```mermaid
flowchart LR
  subgraph Gate[Promotion gate per stage]
    M1[task success ≥ baseline − 1pt]
    M2[tool-call error rate ≤ baseline]
    M3[p95 TTFT / e2e ≤ SLO]
    M4[cost per task ≤ +10 %]
    M5[guardrail block rate within band]
  end
  S[Shadow: 100 % mirrored, no side effects] --> C1[Canary 5 % of sessions] --> C2[25 %] --> F[100 %]
  C1 & C2 -- any gate fails --> RB[Automatic rollback to previous release ID]
```

Canary metrics for agents go beyond HTTP errors: **task success** (online judge or user signal), **steps per task** (a regression often shows as loops), **tokens and cost per task**, **tool-call validity**, **guardrail triggers**, and p95 latency. Compare against the concurrent baseline, not last week's numbers.

## Cost modeling
Cost per task is driven by *tokens per call × calls per task*, and in agents the input side dominates, because every step re-sends the growing transcript:

```text
input_tokens(task)  = Σ_{i=0}^{steps-1} [ system + user + i · (output_per_step + observation_per_step) ]
output_tokens(task) = steps · output_per_step
API cost/task       = in_uncached · p_in + in_cached · p_in · (1 − discount) + out · p_out
Self-host $/month   = GPU $/h × GPUs/replica × replicas × 730 h + fixed (ops, storage, network, support)
replicas            = max(min_for_HA, ceil(tasks/month × tokens/task ÷ (throughput_per_replica × utilization × seconds/month)))
```
Lab 2 shows the consequences: doubling steps from 8 to 16 roughly triples input tokens, and self-host cost is a **step function**. You pay for whole replicas whether busy or idle, and you need at least two for availability. Utilization is the swing factor. A fleet sized for peak and idle at night can cost more per token than an API.

**Cost levers, in rough order of leverage**
1. Fewer steps: better planning, parallel tool calls, early termination, step budgets.
2. Smaller context per step: summarize or compact history, trim tool outputs, retrieve fewer and better chunks.
3. Prefix caching / cached-input pricing: a stable static prefix first.
4. Right-size models per step: router or cascade (Lesson 4).
5. Serving efficiency: quantization, continuous batching, higher utilization (Lessons 2–3).
6. Capacity planning: autoscaling with sensible min/max, or reserved baseline plus API burst.

**Self-host vs API.** Self-host wins at high, steady volume, when data residency or air-gap requires it, when you need a fine-tuned or pinned model, or when latency to a remote API is unacceptable. API wins at low or spiky volume, for fast experimentation, and when you lack GPU operations staff. Always compute break-even **and** check it against the fleet's capacity and the hidden costs of self-hosting: on-call, upgrades, security patching, idle headroom, and evaluation of every new model version.

## Edge, on-prem and air-gapped constraints
- **Air-gapped** means no route to NGC, Hugging Face or public APIs. Images must come from an internal registry mirror, weights from a pre-populated cache or model store, and no tool may call external services. Telemetry has to stay inside too.
- **On-prem (connected through a proxy)** often means egress only through a corporate proxy with TLS inspection, so NIM needs the proxy settings and the proxy's CA certificate.
- **Edge** means small devices with limited memory and power, intermittent connectivity, and physical exposure. It calls for small quantized models, local guardrails, local queues that sync when connected, and signed update bundles.

## Implementation walkthrough

### Air-gapped NIM, route A: carry the cache
```bash
# On a connected machine (same NIM image and a compatible GPU type):
docker run --rm --gpus all -e NGC_API_KEY -v "$LOCAL_NIM_CACHE:/opt/nim/.cache" \
  $IMG download-to-cache -p <profile-id>          # or --all for every profile
# Transfer the image (docker save / internal registry) and the cache directory across the gap.

# In the air-gapped environment: mount the cache, and do NOT pass NGC_API_KEY
docker run -d --gpus all --shm-size=16GB \
  -v "/secure/nim-cache:/opt/nim/.cache" -u $(id -u) -p 8000:8000 $IMG
```

### Air-gapped NIM, route B: a model store
```bash
# Connected side: extract one profile into a plain directory
docker run --rm --gpus all -e NGC_API_KEY -v "$LOCAL_NIM_CACHE:/opt/nim/.cache" \
  -v "$MODEL_REPO:/model-repo" $IMG create-model-store -p <profile-id> -m /model-repo
# Air-gapped side: point NIM at the local store
docker run -d --gpus all --shm-size=16GB \
  -e NIM_MODEL_NAME=/model-repo -e NIM_SERVED_MODEL_NAME=support-llm \
  -v "$MODEL_REPO:/model-repo" -u $(id -u) -p 8000:8000 $IMG
```
For an internal mirror (S3-compatible or HTTPS) instead of a mounted directory, `NIM_REPOSITORY_OVERRIDE` replaces the hard-coded repository location (supporting `ngc://`, `s3://`, `https://`), with the matching credentials. Behind a proxy, set `https_proxy` and `SSL_CERT_FILE` (the proxy's CA bundle).

On Kubernetes the same ideas apply: mirror images into the internal registry and set `image.repository` or `spec.image.repository` to it, then pre-populate the PVC that NIMCache or the Helm chart mounts. Pin profiles, because the air-gapped cluster can only start profiles that were carried across.

### Canary routing by session (Gateway API style)
```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: support-agent}
spec:
  rules:
  - matches: [{headers: [{name: x-release, value: "2026.09.3"}]}]   # sticky: session already assigned
    backendRefs: [{name: agent-2026-09-3, port: 8080}]
  - backendRefs:                                                     # new sessions: weighted split
    - {name: agent-2026-09-2, port: 8080, weight: 95}
    - {name: agent-2026-09-3, port: 8080, weight: 5}
```
The gateway (or the agent's session service) assigns a release when a session starts and stores it with the session state. Later requests carry it, so a session never changes version mid-task.

## NVIDIA implementation
- **NIM air-gap support**: `download-to-cache` (profiles by `-p`, or `--all`) and `create-model-store` (`-p <profile>`, `-m <dir>`) prepare artifacts on a connected host. After caching, NIM runs without `NGC_API_KEY`. `NIM_MODEL_NAME` can point to a local model directory. `NIM_REPOSITORY_OVERRIDE` redirects downloads to an internal `s3://` or `https://` mirror. Proxied environments use `https_proxy` and `SSL_CERT_FILE`.
- **NIM Operator**: NIMCache can source models from NGC, Hugging Face or NeMo Data Store into a PVC. Combined with an internal registry, it gives declarative pre-caching for disconnected clusters.
- **Pinned profiles** (`NIM_MODEL_PROFILE`) keep precision and parallelism identical across blue/green or canary environments, so a comparison measures the release, not a different engine.
- **NVIDIA edge platforms** (for example Jetson, and desktop-class DGX Spark) run smaller or quantized models locally. Use Model Optimizer formats (INT4-AWQ, NVFP4 where supported) to fit device memory.
- **NeMo Agent Toolkit** evaluation (`nat eval`) and profiling produce the per-release quality, latency and token numbers that feed promotion gates and cost models.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Blue/green | Big-bang changes (new model family), instant rollback required | GPU budget can't hold two full fleets | 2× capacity during switch |
| Canary by session | Default for agent releases | Traffic too low to read gates quickly (use shadow + offline evals) | Small extra capacity; slower rollout |
| Shadow | Risky model or prompt swaps; validating cost and latency on real inputs | Tools with side effects can't be stubbed | Full extra inference cost while it runs |
| API | Low or spiky volume, prototyping, no residency constraints | Air-gap, strict residency, pinned or fine-tuned models | Linear per token, zero idle cost |
| Self-hosted NIM | High steady volume, residency, custom models, predictable latency | No GPU operations capability; very spiky low volume | Step-function fixed cost; cheaper per token at high utilization |
| Hybrid (reserved baseline + API burst) | Steady base with peaks | Air-gap (no API) | Minimizes idle GPUs |
| Air-gap via cache transfer | Same NIM image and GPU type on both sides | Profiles for the target GPU weren't downloaded | Manual transfer per model update |
| Air-gap via internal mirror (`NIM_REPOSITORY_OVERRIDE`) | Many clusters, regular updates | Tiny one-off installs | Mirror infrastructure to operate |

## Exam distinctions
- **"Canary the model, then canary the prompt next week."** If they are coupled, release them as one versioned bundle. Separate rollouts produce combinations nobody tested.
- **"Split canary traffic per request."** Agents are multi-step; route per session so a task doesn't switch versions mid-flight.
- **"Shadow traffic is free and harmless."** It doubles inference cost for the mirrored share, and side-effecting tools must be stubbed or read-only.
- **"HTTP 5xx rate is the canary gate."** Agent regressions are mostly silent: task success, steps per task, tool-call validity and cost per task must be gated.
- **"Cost per task = price × tokens of one call × steps."** Each step re-sends the growing context, so input tokens grow roughly quadratically with steps.
- **"Self-hosting is cheaper once tokens × price exceeds the GPU bill."** Only at sufficient utilization, with HA minimums, ops costs and capacity limits included; self-host cost is a step function.
- **"Air-gapped NIM still needs NGC_API_KEY at runtime."** After `download-to-cache` or `create-model-store`, the key is not provided in the disconnected environment. The cached profile must match the target GPU.
- **"Any profile will run offline."** Only profiles carried across are available, and auto-selection can't download a better match. Pin the profile you tested.

## Technical self-assessment
1. You are upgrading the model and rewriting the system prompt for the new model's tool-call format. Outline the rollout.
<details><summary>Answer</summary>Package model + profile + prompt + tool schemas as one release ID. Run offline evals against the baseline, then shadow with stubbed side-effecting tools. Then canary by session (5 % → 25 % → 100 %) with gates on task success, tool-call validity, steps and cost per task, p95 latency and guardrail rates, and automatic rollback to the previous release ID. Keep the old release warm until 100 %.</details>

2. An 8-step agent averages 43k input and 1.2k output tokens per task. A proposal cuts steps to 5 using parallel tool calls. Why does cost fall by more than 3/8?
<details><summary>Answer</summary>Input tokens scale roughly with the square of the step count, because each step re-sends everything before it. Removing late steps removes the largest calls, so the input total falls by more than the step-count ratio. Output tokens fall linearly.</details>

3. A defence customer's cluster has no internet. List the NIM-specific steps to serve a model there.
<details><summary>Answer</summary>On a connected host with the same image and GPU type: <code>download-to-cache -p &lt;profile&gt;</code> (or <code>create-model-store</code>). Transfer the image to the internal registry and the cache or model store across the gap. Run NIM with the cache mounted at <code>/opt/nim/.cache</code> (or <code>NIM_MODEL_NAME=/model-repo</code>), without <code>NGC_API_KEY</code>, with the tested profile pinned, and with tools and telemetry kept internal.</details>

## Applied exam analysis

**Existing course bank Q29 · D4.10.** A team canaries a new agent version that renames two tools and restructures the system prompt. The load balancer sends 10% of requests to the canary, chosen per request. Users in multi-turn conversations report contradictory answers, and logs show state-schema errors when a turn lands on a different version than the previous one. What is the BEST fix?

- **A.** Reduce the canary to 1% so fewer conversations are affected
- **B.** Switch to blue/green so all traffic moves at once
- **C.** Run the new version as a shadow instead, mirroring every request and comparing its outputs with production offline
- **D.** Assign the canary per session (hash the session ID) and keep each session on one version

**Answer: D.** Agent versions carry state and tool contracts across turns. Per-request splitting mixes versions within one conversation. Sticky assignment by session keeps each conversation consistent and still gives a clean comparison between cohorts.

- **A:** A smaller share still mixes versions within the affected conversations. It only reduces how often it happens.
- **B:** This drops incremental risk control altogether instead of fixing the assignment unit.
- **C:** Shadowing is useful before a canary, but it does not answer how to run a live canary correctly.

## References
- NIM for LLMs, air-gap deployment: https://docs.nvidia.com/nim/large-language-models/1.14.0/deploy-air-gap.html
- NIM for LLMs, utilities (`download-to-cache`, `create-model-store`): https://docs.nvidia.com/nim/large-language-models/1.13.0/utilities.html
- NIM for LLMs, configuration (`NIM_REPOSITORY_OVERRIDE`, proxy settings): https://docs.nvidia.com/nim/large-language-models/1.14.0/configuration.html
- NIM Operator, NIMCache: https://docs.nvidia.com/nim-operator/latest/cache.html
- NeMo Agent Toolkit (evaluation, profiling): https://github.com/NVIDIA/NeMo-Agent-Toolkit
- Kubernetes Gateway API, HTTP traffic splitting: https://gateway-api.sigs.k8s.io/guides/traffic-splitting/
- Google SRE Workbook, "Canarying Releases": https://sre.google/workbook/canarying-releases/
- Martin Fowler, "BlueGreenDeployment": https://martinfowler.com/bliki/BlueGreenDeployment.html
