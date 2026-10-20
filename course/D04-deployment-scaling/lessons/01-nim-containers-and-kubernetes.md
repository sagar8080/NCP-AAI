---
id: D04-L01
title: "Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals"
subtopics: [D4.1, D4.2]
minutes: 45
---
# Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals

> After this lesson you can take a NIM from `docker run` to a Kubernetes deployment that pre-caches weights, reports readiness correctly, and scales on a signal that actually tracks LLM load.

## Scope and prerequisites

**Prerequisites:** Containers, HTTP, Kubernetes pods/services and GPU memory.

**Official study-guide objective references:** 4.1, 4.4, 7.2. **Local course tags:** D4.1, D4.2. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. What a NIM is
2. Model profiles
3. The model cache
4. Start-up lifecycle

## Problem and design context

An agent is only as available as the model endpoint behind it. LLM inference containers behave differently from ordinary stateless web services in three ways, and each one breaks a default:

1. **Start-up takes minutes, not seconds.** The container may pull a multi-GB image, download tens to hundreds of GB of weights, and build or load an optimized engine onto the GPU. Default liveness probes kill such pods before they ever become ready.
2. **The bottleneck is the GPU, not the CPU.** A saturated LLM server can show low CPU utilisation while requests queue for tens of seconds. Default CPU-based autoscaling never fires.
3. **Capacity comes in whole GPUs.** You request `nvidia.com/gpu: 1` (or 2, 4, 8). You can't request "0.3 GPU more", so the scaling steps are coarse and expensive.

The exam tests whether you know the NIM-specific mechanics (API key, cache, profiles, endpoints) and whether you can pick the right probe and scaling signal.

## What a NIM is
NVIDIA NIM for LLMs is a prebuilt container that bundles an inference server, optimized runtime back-ends (TensorRT-LLM, and for many models vLLM or SGLang), and logic to download and select the right model artifacts for the GPUs it finds. It exposes an **OpenAI-compatible HTTP API**, so any OpenAI client works by changing `base_url`.

| Endpoint | Purpose |
|---|---|
| `POST /v1/chat/completions`, `POST /v1/completions` | Inference (OpenAI schema, streaming supported) |
| `GET /v1/models` | Lists served model names (use this value in the `model` field) |
| `GET /v1/health/live` | Liveness: the server process is up |
| `GET /v1/health/ready` | Readiness: the model is loaded and requests can be served |
| `GET /v1/metrics` | Prometheus metrics (queue, KV cache, TTFT, etc.) |

## Model profiles
A NIM image can serve one model in several **profiles**. A profile is a combination of back-end (for example TensorRT-LLM or vLLM), precision (for example BF16 or FP8), tensor-parallel degree, and optimization target (latency or throughput) for a given GPU type. At start-up NIM detects the GPUs and **automatically selects a compatible profile**. You can list the profiles with the `list-model-profiles` command inside the container and pin one with `NIM_MODEL_PROFILE`. Pin a profile when you need reproducibility across nodes, or when you want to force a throughput or latency profile, or a specific TP size.

## The model cache
Weights and engines are written to `NIM_CACHE_PATH`, which defaults to `/opt/nim/.cache` inside the container. Mount a persistent volume there. Without it, every restart re-downloads the model. On Kubernetes, a shared, pre-populated cache (a PVC) lets new replicas start without touching the network. That shortens scale-out time, and scale-out time directly drives SLO misses during bursts (Lab 3).

## Start-up lifecycle

```mermaid
flowchart LR
  A[Pod scheduled on GPU node] --> B[Pull NIM image from nvcr.io]
  B --> C{Weights in NIM_CACHE_PATH?}
  C -- no --> D[Download profile from NGC<br/>needs NGC_API_KEY]
  C -- yes --> E[Load / build engine on GPU]
  D --> E
  E --> F[/v1/health/live = 200/]
  F --> G[/v1/health/ready = 200/]
  G --> H[Service routes traffic]
```

Liveness goes green well before readiness. If your **readiness** probe points at `/v1/health/live`, traffic arrives before the model is loaded and requests fail. If your **liveness** probe has a short timeout and no **startup** probe guards it, Kubernetes restarts the pod mid-download, and the pod loops forever.

## Implementation walkthrough

### Docker: authenticate, inspect profiles, run
```bash
# 1. Log in to NVIDIA's registry. The username is literally $oauthtoken; the password is your NGC API key.
export NGC_API_KEY=nvapi-...
echo "$NGC_API_KEY" | docker login nvcr.io --username '$oauthtoken' --password-stdin

# 2. See which profiles this image offers for the GPUs on this host
export IMG=nvcr.io/nim/meta/llama-3.1-8b-instruct:<tag>
docker run --rm --gpus all -e NGC_API_KEY $IMG list-model-profiles

# 3. Run it with a persistent cache
export LOCAL_NIM_CACHE=~/.cache/nim && mkdir -p "$LOCAL_NIM_CACHE"
docker run -d --name llm --gpus all --shm-size=16GB \
  -e NGC_API_KEY \
  -e NIM_ENABLE_KV_CACHE_REUSE=1 \
  -v "$LOCAL_NIM_CACHE:/opt/nim/.cache" -u $(id -u) \
  -p 8000:8000 $IMG
#   optional: -e NIM_MODEL_PROFILE=<profile-id-from-step-2>
#             -e NIM_MAX_MODEL_LEN=16384   (cap context -> more KV cache for concurrency)

# 4. Wait for readiness, not liveness
until curl -sf localhost:8000/v1/health/ready; do sleep 10; done
curl -s localhost:8000/v1/models
```
`--shm-size` matters for multi-GPU (tensor-parallel) profiles, which communicate through shared memory. The `-u $(id -u)` flag keeps cache files owned by you.

### Calling it from an agent
```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="not-used-locally")
r = client.chat.completions.create(
    model="meta/llama-3.1-8b-instruct",           # must match GET /v1/models
    messages=[{"role": "user", "content": "ping"}], max_tokens=16)
```
The same code targets the hosted API catalog (`https://integrate.api.nvidia.com/v1` with an `nvapi-` key). That portability is the point of the OpenAI-compatible surface: you prototype on hosted endpoints and move to self-hosted NIM without changing agent code.

### Kubernetes option 1: the `nim-llm` Helm chart
```bash
kubectl create secret docker-registry ngc-secret --docker-server=nvcr.io \
  --docker-username='$oauthtoken' --docker-password=$NGC_API_KEY
kubectl create secret generic ngc-api --from-literal=NGC_API_KEY=$NGC_API_KEY
helm fetch https://helm.ngc.nvidia.com/nim/charts/nim-llm-<version>.tgz \
  --username='$oauthtoken' --password=$NGC_API_KEY
```
```yaml
# custom-values.yaml
image:
  repository: nvcr.io/nim/meta/llama-3.1-8b-instruct
  tag: <tag>
model:
  ngcAPISecret: ngc-api          # generic secret holding NGC_API_KEY
imagePullSecrets:
  - name: ngc-secret             # docker-registry secret for nvcr.io
persistence:
  enabled: true                  # PVC for /opt/nim/.cache
resources:
  limits:
    nvidia.com/gpu: 1
```
The chart exposes `startupProbe`, `livenessProbe` and `readinessProbe` settings; its start-up probe allows a long failure threshold because model loading is slow. It also exposes `autoscaling.enabled/minReplicas/maxReplicas` for an HPA.

### Kubernetes option 2: NIM Operator (`NIMCache` + `NIMService`)
The NIM Operator adds custom resources. **NIMCache** downloads model profiles into a PVC *before* any service needs them. **NIMService** deploys the NIM, mounts that cache, exposes a Service, and can create an HPA and a Prometheus ServiceMonitor.

```yaml
apiVersion: apps.nvidia.com/v1alpha1
kind: NIMCache
metadata:
  name: llama-3-1-8b
spec:
  source:
    ngc:
      modelPuller: nvcr.io/nim/meta/llama-3.1-8b-instruct:<tag>
      pullSecret: ngc-secret          # registry secret
      authSecret: ngc-api-secret      # secret holding NGC_API_KEY
      model:
        engine: tensorrt_llm
        tensorParallelism: "1"
  storage:
    pvc:
      create: true
      storageClass: <rwx-storage-class>
      size: "50Gi"
      volumeAccessMode: ReadWriteMany # many replicas mount the same cache
---
apiVersion: apps.nvidia.com/v1alpha1
kind: NIMService
metadata:
  name: llama-3-1-8b
spec:
  image:
    repository: nvcr.io/nim/meta/llama-3.1-8b-instruct
    tag: <tag>
    pullPolicy: IfNotPresent
    pullSecrets: [ngc-secret]
  authSecret: ngc-api-secret
  storage:
    nimCache:
      name: llama-3-1-8b              # reuse the pre-populated cache
      profile: ''
  resources:
    limits:
      nvidia.com/gpu: 1
  expose:
    service:
      type: ClusterIP
      port: 8000
  metrics:
    enabled: true
    serviceMonitor:
      additionalLabels:
        release: kube-prometheus-stack
  scale:
    enabled: true
    hpa:
      minReplicas: 1
      maxReplicas: 4
      metrics:
      - type: Object
        object:
          metric:
            name: gpu_cache_usage_perc
          describedObject:
            apiVersion: v1
            kind: Service
            name: llama-3-1-8b
          target:
            type: Value
            value: "0.5"
```
NIMCache reports status such as `Pending`, `InProgress`, `Ready` and `Failed`. Deploy the NIMService after the cache is `Ready` so pods don't race to download.

### Autoscaling on the right signal
The HPA rule is `desired = ceil(current × currentMetric / targetMetric)`. It skips the change if the ratio is within a tolerance (10 % by default). It waits out a scale-down stabilization window (5 minutes by default) before shrinking. With several metrics, it computes a proposal for each and **takes the largest**.

For LLM servers, the useful metrics come from the NIM's `/v1/metrics`, not from the kubelet:

| NIM metric | Type | What it tells the autoscaler |
|---|---|---|
| `num_requests_waiting` | gauge | Backlog. Best **scale-up** trigger, but reads ~0 when capacity is enough, so on its own it pushes toward scale-in and oscillation |
| `num_requests_running` | gauge | In-flight concurrency vs `num_request_max` |
| `gpu_cache_usage_perc` | gauge | KV-cache fullness (1 = 100 %). Tracks load in proportion; near 1 means new requests must wait or evict |
| `time_to_first_token_seconds` | histogram | User-facing symptom. Good as an SLO guard, but noisy and lagging as a sole driver |

Getting these to the HPA takes a pipeline: **Prometheus scrapes the NIM → an adapter (Prometheus Adapter, or KEDA) publishes them through the custom/external metrics API → the HPA reads them**. A plain HPA on queue depth per pod looks like this:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {name: llm}
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: llm}
  minReplicas: 2
  maxReplicas: 8
  metrics:
  - type: Pods
    pods:
      metric: {name: num_requests_waiting}      # as exposed by your metrics adapter
      target: {type: AverageValue, averageValue: "8"}
  - type: Object                                 # second signal: HPA takes the max proposal
    object:
      metric: {name: gpu_cache_usage_perc}
      describedObject: {apiVersion: v1, kind: Service, name: llm}
      target: {type: Value, value: "0.7"}
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 600            # don't release GPUs on a short lull
```
Lab 3 shows the results side by side. On a burst, CPU-based HPA never scales. Queue depth alone reacts fast but oscillates under steady load. Queue depth plus KV-cache utilisation holds steady, and cutting start-up time removes most SLO misses.

## NVIDIA implementation
- **NIM for LLMs**: OpenAI-compatible API; health at `/v1/health/live` and `/v1/health/ready`; Prometheus metrics at `/v1/metrics` on the service port (8000 by default, set by `NIM_SERVER_PORT`); configuration by environment variables. Key variables: `NGC_API_KEY` (required to download from NGC), `NIM_CACHE_PATH` (default `/opt/nim/.cache`), `NIM_MODEL_PROFILE`, `NIM_MAX_MODEL_LEN`, `NIM_SERVED_MODEL_NAME`, `NIM_ENABLE_KV_CACHE_REUSE`, `NIM_TENSOR_PARALLEL_SIZE`.
- **Container utilities**: `list-model-profiles`, `download-to-cache` (pre-fetch profiles, `-p <id>` or `--all`), `create-model-store` (extract a profile to a directory for air-gapped use; see Lesson 5).
- **Helm**: the `nim-llm` chart from `helm.ngc.nvidia.com/nim/charts`, configured with `image.*`, `model.ngcAPISecret`, `persistence.*`, `resources`, the probe blocks and `autoscaling.*`.
- **NIM Operator**: `NIMCache` (pre-caches to a PVC from NGC, Hugging Face or NeMo Data Store sources) and `NIMService` (Deployment + Service + optional HPA via `spec.scale.hpa` + ServiceMonitor via `spec.metrics`). It relies on the **GPU Operator**, which provides the device plugin that makes `nvidia.com/gpu` schedulable.
- **NeMo Agent Toolkit** agents talk to the NIM through the same OpenAI-compatible endpoint. `nat serve` turns a workflow into its own HTTP service, which you deploy and scale separately from the model (Lesson 4).

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency notes |
|---|---|---|---|
| Hosted API catalog (build.nvidia.com) | Prototyping, low or spiky volume, no data-residency constraint | Data can't leave your boundary; you need pinned versions or custom fine-tunes | Per-token billing; zero ops; network RTT added to TTFT |
| `docker run` NIM | Single node, dev/test, edge box, air-gapped appliance | You need self-healing, rolling updates, autoscaling | Cheapest ops; manual failover |
| `nim-llm` Helm chart | Kubernetes, one or a few models, GitOps with values files | Many models to cache and lifecycle-manage; you want CRD-level status | Standard Deployment + HPA; you wire caching yourself |
| NIM Operator | Many NIMs, shared pre-cached PVCs, declarative lifecycle, built-in HPA/ServiceMonitor | Cluster policy forbids operators/CRDs; tiny single-model setup | Faster, predictable scale-out from a warm cache |
| HPA on CPU | Never the main signal for GPU inference | Always, for LLM pods | Won't fire; queue grows unseen |
| HPA on queue depth + KV cache (+ TTFT guard) | Production LLM serving | Metrics pipeline missing (fix that first) | Needs Prometheus + adapter; tune the target and stabilization window |

## Exam distinctions
- **"Readiness probe → `/v1/health/live`."** Wrong. Liveness says "process up"; readiness says "model loaded, send traffic". Mixing them up sends traffic to pods that can't serve.
- **"Short liveness timeouts protect availability."** For NIM they cause restart loops during download or engine build. Use a startup probe with a long failure budget.
- **"HPA on CPU/memory will scale the LLM tier."** GPU-bound inference keeps CPU low. Use queue depth, KV-cache utilisation or TTFT through a custom metrics adapter.
- **"Queue depth alone is the perfect metric."** It reads zero whenever capacity is enough, so it recommends scale-in under steady load. Pair it with a load-proportional metric; the HPA takes the max.
- **"NGC_API_KEY is only for docker login."** It also authorizes the model download inside the container. It is the password for `nvcr.io`, with the literal username `$oauthtoken`.
- **"Forcing a profile is always better."** Auto-selection picks a profile that is compatible with the detected GPUs. Pin with `NIM_MODEL_PROFILE` for reproducibility, but a profile built for other hardware or another TP size will not start.
- **"Scale-out is instant once HPA decides."** New pods still download or load weights. Pre-caching with NIMCache or a PVC shortens that window; min replicas above 1 covers the rest.

## Technical self-assessment
1. A NIM pod restarts every ~4 minutes on first deployment, and logs show a download in progress each time. What is wrong and what do you change?
<details><summary>Answer</summary>The liveness probe (or a missing startup probe) kills the container before the download and engine load finish. Add a startup probe with a long failure threshold, keep readiness on <code>/v1/health/ready</code>, and pre-populate the cache (NIMCache / PVC mounted at <code>/opt/nim/.cache</code>) so later starts skip the download.</details>

2. Users report 30 s waits for the first token during a morning spike, yet the HPA shows CPU at 18 % and zero scaling events. Give the fix in one sentence.
<details><summary>Answer</summary>Scrape NIM's <code>/v1/metrics</code> with Prometheus, publish <code>num_requests_waiting</code> and <code>gpu_cache_usage_perc</code> through a custom/external metrics adapter, and drive the HPA from them (the HPA takes the max of the two proposals) instead of CPU.</details>

3. Why does a `ReadWriteMany` PVC appear in the NIMCache example?
<details><summary>Answer</summary>Several NIMService replicas, often on different nodes, mount the same pre-downloaded model cache at once. Each new replica then loads from the shared volume instead of pulling from NGC, which cuts scale-out time.</details>

## Applied exam analysis

**Existing course bank Q21 · D4.2.** A team autoscales an LLM NIM with an HPA on `gpu_cache_usage_perc`, exposed through Prometheus Adapter, with an `AverageValue` target of `75`. During a peak the KV cache is nearly full and requests queue, but the HPA never scales. `kubectl describe hpa` shows the current value as `970m` against the target of `75`. What is the root cause?

- **A.** Prometheus Adapter can expose counters but not gauges, so the HPA sees a stale value
- **B.** The HPA also needs a CPU metric, because custom metrics are only evaluated together with a resource metric
- **C.** The metric is a 0–1 fraction (1 = 100%), so 0.97 can never reach 75; the target should be about 0.75
- **D.** The NIM Operator ignores custom metrics unless `spec.replicas` is also set on the NIMService

**Answer: C.** NIM reports KV-cache usage as a 0–1 fraction ("1 means 100 percent usage"). `970m` is Kubernetes notation for 0.97. A target of 75 can never be reached, so the HPA sees no pressure. Setting the target in the metric's own units (such as `750m`) fixes scaling.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Gauges are exposed normally, and the HPA is clearly reading a live value (970m).
- **B:** An HPA can scale on a custom metric alone.
- **D:** The NIM Operator docs say `spec.replicas` cannot be set when HPA scaling is enabled, and it does not gate custom metrics.

## References
- NIM for LLMs, Getting started / quickstart: https://docs.nvidia.com/nim/large-language-models/2.0.2/get-started/quickstart.html
- NIM for LLMs, configuration (environment variables): https://docs.nvidia.com/nim/large-language-models/1.14.0/configuration.html
- NIM for LLMs, utilities (`list-model-profiles`, `download-to-cache`, `create-model-store`): https://docs.nvidia.com/nim/large-language-models/1.13.0/utilities.html
- NIM for LLMs, observability (metrics): https://docs.nvidia.com/nim/large-language-models/1.12.0/observability.html
- NIM for LLMs, Helm deployment: https://docs.nvidia.com/nim/large-language-models/1.10.0/deploy-helm.html
- NIM Operator, NIMCache: https://docs.nvidia.com/nim-operator/latest/cache.html
- NIM Operator, NIMService (including autoscaling): https://docs.nvidia.com/nim-operator/latest/service.html
- Kubernetes Horizontal Pod Autoscaling (algorithm, behavior): https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/
- Kubernetes probes: https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
