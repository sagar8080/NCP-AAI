---
id: D07-L04
title: "NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC"
subtopics: [D7.6, D7.8, D7.10]
minutes: 40
---
# NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC

> After this lesson you will be able to design a customize → evaluate → serve loop with NeMo microservices and LoRA on NIM, build a low-latency voice agent on Riva, and choose the right NVIDIA AI Enterprise release branch and NGC workflow for production, regulated or air-gapped deployments.

## Scope and prerequisites

**Prerequisites:** Tuning/evaluation, inference serving and streaming. Preparatory readings: [D03-L04 · Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer](../../D03-evaluation-tuning/lessons/04-prompting-vs-finetuning-peft-and-preference-tuning.md); [D04-L01 · Deploying NIM: Containers, Probes, Kubernetes and Autoscaling Signals](../../D04-deployment-scaling/lessons/01-nim-containers-and-kubernetes.md); [D02-L03 · Resilient Tool Execution and Loop Guards](../../D02-agent-development/lessons/03-resilient-execution-and-loop-guards.md).

**Official study-guide objective references:** 2.2, 7.5, 8.4, 9.5. **Local course tags:** D7.6, D7.8, D7.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. NeMo microservices: the model-improvement platform
2. The data flywheel
3. LoRA on NIM: many adapters, one base deployment
4. Riva: speech AI for voice agents
5. NVIDIA AI Enterprise and NGC

## Problem and design context

Agents in production need continuous improvement (fine-tuning on their own traffic, measured by agent-specific evaluations), sometimes a voice interface, and a supported software supply chain. The exam checks three things:

- whether you know which NeMo microservice does which job,
- how LoRA adapters reach a NIM,
- which Riva customisation is fast enough for a scenario, and what NVIDIA AI Enterprise and NGC provide.

## NeMo microservices: the model-improvement platform
NVIDIA packages the model lifecycle as Kubernetes-native microservices (the "NeMo microservices", also documented as the NeMo Platform):

| Microservice | Job (from the NVIDIA docs) |
|---|---|
| **NeMo Customizer** | Fine-tune models through customization jobs |
| **NeMo Evaluator** | Define evaluation targets and configs, run evaluation jobs |
| **NeMo Guardrails** | Manage guardrails that moderate inputs and responses (the service form of the library in Lesson 2) |
| **NeMo Data Designer** | Generate synthetic data from scratch or from seed data |
| **NeMo Auditor** | Audit model safety |
| **NeMo Safe Synthesizer** | Create private versions of sensitive datasets (PII replacement, synthetic data) |
| **NeMo Entity Store / Data Store** | Namespaces, projects, datasets, models: the registry and storage the other services use |
| **Deployment Management / NIM Proxy** | Deploy NIMs on demand and proxy inference requests to them |

**Customizer** supports **SFT**, **DPO** (preference pairs, no separate reward model), **GRPO** (sample several responses, score them with a reward environment, move toward the better ones), **knowledge distillation**, and **embedding-model** customisation. Each can be done as **LoRA** or as **full fine-tuning**. The docs size the outputs this way: LoRA adapters are about 100–500 MB per task, while a full BF16 checkpoint for a large model is about 140 GB per task. LoRA adapters deploy next to a frozen base model, and full-SFT checkpoints deploy as their own NIM.

**Evaluator** provides evaluation *flows*:

- academic benchmarks (code, safety, reasoning, tool calling, e.g. BFCL),
- retrieval (recall@k, NDCG@k),
- RAG (faithfulness, answer relevancy),
- **agentic** evaluation,
- LLM-as-a-judge,
- custom templates,
- judge-prompt optimisation.

The agentic metrics are *topic adherence*, *tool call accuracy*, *agent goal accuracy* (with or without a reference), *answer accuracy* and *trajectory evaluation*. **Tool call accuracy is the only one that needs no judge LLM.** It compares the actual tool names and arguments against the reference calls, which makes it deterministic and cheap enough for nightly regression runs.

## The data flywheel
```mermaid
flowchart LR
  APP["Agent in production<br/>(NIM-served model)"] -->|prompt/response logs, feedback| LOG[(Log store)]
  LOG -->|dedupe, split by task| DS[(NeMo Data Store)]
  DS -->|train sets| CUS[NeMo Customizer<br/>LoRA / SFT / DPO / GRPO]
  DS -->|eval sets| EVA[NeMo Evaluator<br/>LLM-judge, tool-call accuracy]
  CUS -->|adapter / checkpoint| NIM[NIM: base + LoRA adapters]
  NIM --> EVA
  EVA -->|promote if quality holds at lower cost| APP
```
NVIDIA's Data Flywheel Blueprint (deprecated in April 2026 and kept for reference) automated this loop to find smaller or cheaper models that match a larger model on the app's own tasks. The pattern is what you should know for the exam.

## LoRA on NIM: many adapters, one base deployment
NIM for LLMs loads LoRA adapters from `NIM_PEFT_SOURCE`, a local directory or an NGC URI. Each adapter sits in its own sub-directory, and **the directory name is the model name clients request**. Supported formats are NeMo (`.nemo`) and Hugging Face PEFT (`adapter_config.json` plus `adapter_model.safetensors` or `adapter_model.bin`). `GET /v1/models` lists the base model and every adapter (adapters have `root` = the base model). Other documented 1.x variables:

- `NIM_PEFT_REFRESH_INTERVAL`: re-scan the source every N seconds, so new adapters appear without a restart.
- `NIM_MAX_GPU_LORAS` / `NIM_MAX_CPU_LORAS`: how many adapters are cached in GPU and host memory.
- `NIM_MAX_LORA_RANK`: the largest adapter rank accepted.

LoRA serving also needs a LoRA-capable profile (Lesson 1).

## Riva: speech AI for voice agents
**Riva** provides GPU-accelerated **ASR** and **TTS** (plus translation), served over gRPC. It's also packaged as NVIDIA Speech NIM microservices; the TTS NIM tutorial uses gRPC port 50051 and HTTP port 9000.

- **ASR modes.** **Streaming** recognition returns *interim* transcripts as audio arrives, and **offline** recognition processes a complete file. Streaming uses **endpointing** (silence thresholds such as `stop_history`, with an optional early end-of-utterance pass) to decide when the speaker has finished. Riva also provides word-level timestamps and confidences, automatic punctuation, inverse text normalisation, and offline or streaming speaker diarisation. Model families include Parakeet (CTC/RNN-T), Conformer, Canary and Whisper.
- **TTS.** Magpie TTS models (multilingual, and zero-shot voice cloning with restricted access). The **streaming** synthesis API returns audio in chunks as it's produced, which the docs recommend for real-time, lowest-latency use.
- **ASR customisation ladder**, from least to most effort:

| Technique | Effort | When it takes effect |
|---|---|---|
| **Word boosting** | quick | **per request**, no restart. Pass the words and a boost score in the recognition config |
| Custom vocabulary | easy | at server restart |
| Pronunciation lexicon | easy | at server restart |
| Inverse text normalisation rules | moderate | redeploy |
| N-gram LM fine-tuning | moderate | rebuild with `riva-build`, redeploy |
| Acoustic model fine-tuning | hardest | retrain, rebuild, redeploy |

## NVIDIA AI Enterprise and NGC
**NVIDIA AI Enterprise (NVAIE)** is the licensed, supported software platform that covers NIM, the NeMo microservices, Triton, RAPIDS and the other frameworks, with enterprise support, security patching and API-stable release branches. Documented access paths:

- NVIDIA Developer Program members get free access to downloadable NIM microservices **for development, testing and research** on up to two nodes or 16 GPUs.
- Production use needs an NVAIE licence, and a **free 90-day evaluation licence** is available.

Release branches (application layer):

| Branch | Cadence | Support window | Fits |
|---|---|---|---|
| **Feature Branch (FB)** | monthly | one month per release | developers who want the latest features |
| **Production Branch (PB)** | new branch every 6 months | 9 months, with monthly fixes for high/critical CVEs | mission-critical production needing API stability |
| **Long-Term Support Branch (LTSB)** | new branch every 30 months | 3 years, with quarterly fixes for high/critical CVEs | highly regulated industries with long validation cycles |

**NGC** is NVIDIA's catalog of GPU-optimised containers (served from the `nvcr.io` registry), pre-trained models, Helm charts and resources. An **NGC API key** authenticates both pulls: `docker login nvcr.io` with the literal username `$oauthtoken`, and the NIM's own model-artifact downloads (`-e NGC_API_KEY`).

**Air-gapped deployment.** Pre-populate the model cache on a connected machine (NIM provides a `download-to-cache` utility, and the NIM Operator's `NIMCache` does the same job on Kubernetes). Move the cache into the isolated environment and mount it at the container's cache path (`NIM_CACHE_PATH`, default `/opt/nim/.cache`). Mirror the images to an internal registry.

## Implementation walkthrough

### Serve per-business-unit LoRA adapters from one NIM
```bash
# loras/
#   claims-lora/   adapter_config.json  adapter_model.safetensors
#   billing-lora/  adapter_config.json  adapter_model.safetensors
docker run -d --gpus all --shm-size=16GB \
  -e NGC_API_KEY=$NGC_API_KEY \
  -e NIM_PEFT_SOURCE=/home/nvs/loras \
  -e NIM_PEFT_REFRESH_INTERVAL=60 \
  -v $PWD/loras:/home/nvs/loras \
  -v $LOCAL_NIM_CACHE:/opt/nim/.cache \
  -p 8000:8000 $IMG_NAME
curl -s localhost:8000/v1/models | jq '.data[].id'     # base + claims-lora + billing-lora
```
```python
client.chat.completions.create(model="claims-lora", messages=msgs)    # adapter chosen by name
client.chat.completions.create(model="billing-lora", messages=msgs)
```
Lab 2 implements adapter discovery and strict or lenient resolution against a fake NIM.

### Riva word boosting per request (nvidia-riva `python-clients`)
```python
import riva.client                                     # live-mode only
config = riva.client.StreamingRecognitionConfig(
    config=riva.client.RecognitionConfig(language_code="en-US",
                                         enable_automatic_punctuation=True),
    interim_results=True)
# adds a SpeechContext(phrases=..., boost=...) to the request's RecognitionConfig
riva.client.add_word_boosting_to_config(
    config, ["OTDR", "eNodeB", work_order.site_code],  # site code changes every job
    20)                                                # docs: start at 20, raise toward 100 if needed
# riva.client.add_endpoint_parameters_to_config(...) tunes end-of-utterance detection (see client docs)
```

### A voice agent that feels responsive
```text
mic ──stream──► Riva ASR (streaming, interim results, endpointing)
                    │ final transcript at end-of-utterance
                    ▼
              Agent / LLM NIM (stream tokens)
                    │ sentence-sized chunks as soon as they complete
                    ▼
              Riva TTS (streaming synthesis) ──► speaker
   barge-in: keep ASR listening during playback; on user speech → stop TTS, cancel LLM stream
```
Silence comes from running the stages one after another. Streaming at every stage overlaps them: time to first audio is roughly endpointing delay + LLM TTFT + time to the first sentence + TTS first-chunk latency, rather than the sum of full stage times. Barge-in needs ASR to keep listening while TTS plays.

## NVIDIA implementation
- **Customizer → NIM**: LoRA outputs load onto a base-model NIM through `NIM_PEFT_SOURCE`, and full-SFT checkpoints become their own NIM deployment. Deployment Management and NIM Proxy can start NIMs on demand for evaluation sweeps.
- **Evaluator ↔ NeMo Agent Toolkit**: `nat eval` evaluates a *workflow* during development, and Evaluator provides platform-level jobs, including the agentic metrics above, for regression and model comparison.
- **Riva** appears in the RAG Blueprint as an optional ASR NIM for voice queries, and its streaming APIs are the building blocks for voice agents (D10.9).
- **NVAIE** is the support and licensing umbrella for NIM, NeMo microservices, Riva, Triton and RAPIDS. **NGC** is where the containers, models and charts come from.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| LoRA via Customizer, many adapters on one NIM | Per-tenant or per-task specialisation on a fixed GPU budget | The task needs deep capability changes across the whole model | Small adapters; one base deployment |
| Full SFT | Large domain shift, enough data and GPUs | Several variants needed cheaply | Full checkpoint per task; a NIM per model |
| DPO | Shape tone/preferences from chosen vs rejected pairs | You only have single demonstrations (use SFT) | No reward model to train |
| GRPO | Verifiable rewards (tests, exact answers, tool success) | Reward can't be computed reliably | Many samples per prompt |
| Evaluator tool-call accuracy | Deterministic nightly regression of tool use | Judging open-ended answer quality | No judge LLM |
| Evaluator LLM-judge metrics | Goal accuracy, topic adherence, trajectory quality | You need bit-for-bit reproducibility | Judge tokens per case |
| Riva word boosting | Jargon or per-request vocabulary (IDs, names), fix needed now | Systematic acoustic mismatch (accents, noise) | Per request, no restart |
| Riva AM/LM fine-tuning | Persistent domain accuracy gap | Deadline in days, vocabulary changes daily | Retrain + redeploy |
| NVAIE Feature Branch | Development, early features | Production change control | Monthly churn |
| NVAIE Production Branch | Most production deployments | Multi-year validation cycles | Re-validate about every 6–9 months |
| NVAIE LTSB | Regulated industries (health, finance, public sector) | You need the newest models and features | Fewer, slower updates |

## Exam distinctions
- "NeMo Customizer serves the fine-tuned model." It trains. Serving is NIM (adapters through `NIM_PEFT_SOURCE`), and deployment can be orchestrated with Deployment Management.
- "Every agentic metric in Evaluator needs an LLM judge." Tool call accuracy doesn't.
- "Five business units need five NIM deployments." Not with LoRA. Use one base NIM with five adapters, chosen per request by model name.
- "A LoRA adapter is selected with a special header." It's selected by the `model` field, which must equal the adapter's directory name.
- "Riva custom vocabulary fixes tomorrow's work-order codes without downtime." Vocabulary and lexicon changes need a restart. Word boosting is per request.
- "Offline ASR gives a better voice experience because it's more accurate." It waits for the whole utterance and adds silence. Voice agents use streaming with endpointing.
- "The NGC API key is what licenses NIM for production." The key authenticates downloads. Production entitlement comes from an NVIDIA AI Enterprise licence (Developer Program access covers dev/test/research only).
- "LTSB is the default choice for production." LTSB is for highly regulated, long-validation environments. PB is standard production.

## Technical self-assessment
1. A contact centre has five business units and budget for one 8B base-model deployment. Each unit needs its own tone and terminology, and adapters will be retrained monthly. Describe the pipeline end to end.
   <details><summary>Answer</summary>Curate each unit's data (NeMo Data Store, optionally augmented with Data Designer), train five LoRA adapters with NeMo Customizer, and evaluate each against the base with NeMo Evaluator. Publish passing adapters into the directory behind <code>NIM_PEFT_SOURCE</code>, with a refresh interval so new versions load without a restart. Requests choose the unit's adapter by model name, all on one base NIM with a LoRA-capable profile.</details>
2. A field-technician voice assistant mis-hears equipment terms and per-job site codes. The fix is needed this week with no restarts during shifts. What do you use?
   <details><summary>Answer</summary>Riva word boosting, sending the equipment terms plus the current job's site codes in each recognition request's speech context with a boost score (start around 20). Vocabulary and lexicon changes need restarts, and LM or acoustic fine-tuning needs retraining and redeployment.</details>
3. A hospital runs NIMs under NVAIE. Its change-control process makes re-validation expensive, and it needs security fixes for as long as possible. Which branch, and what support window does it get?
   <details><summary>Answer</summary>The Long-Term Support Branch: a new branch every 30 months, supported for 3 years, with quarterly fixes for high and critical vulnerabilities. It's aimed at highly regulated industries. The Production Branch has 9-month windows, and the Feature Branch changes monthly.</details>

## Applied exam analysis

**Existing course bank Q35 · D7.6.** A team ran a full-weight SFT job (not LoRA) in NeMo Customizer to build a domain model. They try to serve it the way they serve their LoRA adapters, by placing the output in the base NIM's adapter directory, and it fails. Why, and what is the correct approach?

- **A.** The adapter directory only accepts files below a fixed size, so the output should be compressed first
- **B.** Full SFT outputs can only be used inside Customizer and Evaluator, so they cannot be served by a NIM
- **C.** The base NIM needs `NIM_MODEL_PROFILE` set to a `-lora` profile before it will accept full-weight outputs
- **D.** Full SFT produces a complete new set of weights, which must be deployed as its own model in a NIM, not loaded as an adapter

**Answer: D.** LoRA produces small adapter weights that attach to an unchanged base model, which is why many adapters can be loaded dynamically onto one NIM. Full SFT updates all the weights, so the result is a new model. It needs its own deployment, with the GPU footprint of the full model.

NVIDIA implementation reference: [NeMo evaluation services](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **A:** The issue is the kind of artifact, not its file size.
- **B:** Fully fine-tuned models can be deployed for inference. They are just deployed as models, not adapters.
- **C:** LoRA-capable profiles host adapters. They do not turn a full checkpoint into an adapter.

## References
- NeMo microservices documentation: https://docs.nvidia.com/nemo/microservices/latest/about/index.html
- NeMo Customizer concepts: https://docs.nvidia.com/nemo-platform/documentation/customizer-reference/customization-concepts
- NeMo Evaluator (flows, agentic metrics): https://docs.nvidia.com/nemo/microservices/25.12.0/evaluate/index.html , https://docs.nvidia.com/nemo/microservices/25.12.0/evaluate/flows/agentic.html
- Data Flywheel Blueprint (deprecated, reference): https://github.com/NVIDIA-AI-Blueprints/data-flywheel
- NIM for LLMs – PEFT/LoRA (1.x): https://docs.nvidia.com/nim/large-language-models/1.14.0/peft.html
- Riva ASR overview: https://docs.nvidia.com/deeplearning/riva/user-guide/docs/asr/asr-overview.html
- Riva ASR customisation: https://docs.nvidia.com/deeplearning/riva/user-guide/docs/asr/asr-customizing.html
- Speech NIM TTS tutorial: https://docs.nvidia.com/nim/speech/26.07.0/get-started/tutorials/tts.html
- NVAIE release branches: https://docs.nvidia.com/ai-enterprise/lifecycle/latest/application-software.html
- Free NIM access for Developer Program members: https://developer.nvidia.com/blog/access-to-nvidia-nim-now-available-free-to-developer-program-members
- NGC catalog: https://catalog.ngc.nvidia.com
