---
id: D03-L04
title: "Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer"
subtopics: [D3.8, D3.9, D3.10]
minutes: 45
---
# Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer

> After this lesson you can choose between prompt engineering, few-shot, retrieval and fine-tuning for a given gap; set LoRA/QLoRA hyper-parameters with a reason for each; and place SFT, DPO, RLHF and RL with verifiable rewards in the right order for an agent — including what NeMo Customizer offers for each.

## Scope and prerequisites

**Prerequisites:** Held-out evaluation; model parameters versus external knowledge. Preparatory readings: [D03-L01 · Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](01-trajectory-evaluation-and-agent-benchmarks.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](03-eval-suites-ci-and-nat-profiler.md).

**Official study-guide objective references:** 3.4, 5.5. **Local course tags:** D3.8, D3.9, D3.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The adaptation ladder
2. LoRA
3. QLoRA
4. Catastrophic forgetting
5. Preference tuning and RL

## Problem and design context

When an agent underperforms, "fine-tune it" is the most expensive answer and often the wrong one. Many gaps are knowledge gaps (fixed by retrieval), instruction gaps (fixed by a better system prompt or tool description) or format gaps (fixed by guided decoding). Fine-tuning pays off for stable, high-volume behaviour that prompting cannot reach cheaply: a consistent tool-calling style, a domain dialect, a smaller model that must match a larger one, or preferences that are hard to write down. The exam probes this decision and then the mechanics: what LoRA rank and alpha do, what QLoRA changes, why forgetting happens and how to detect it, and why DPO does not need a reward model.

## The adaptation ladder

```text
cheapest / fastest to iterate                                             most expensive / slowest
 ─────────────────────────────────────────────────────────────────────────────────────────────►
 system prompt &      few-shot        guided/structured   retrieval      SFT (LoRA →      preference
 tool descriptions ─► examples  ───►  output (JSON    ──► (RAG, tool ──► full weights) ─► tuning
                     (in context)     schema, grammar)    lookups)                          (DPO / RLHF / RLVR)
 fixes: instructions  fixes: format,  fixes: parse         fixes: missing  fixes: style,      fixes: "which of two
 and tool choice      edge cases      failures             or fresh facts  skill, latency     acceptable outputs
                                                                          via smaller model  is better", reliability
```

Decision questions, in order:

1. **Is the gap knowledge or behaviour?** Missing or changing facts → retrieval / tools. Fine-tuning facts in is slow to update, hard to cite and prone to hallucinated variants.
2. **Can you state the desired behaviour?** If yes, write it in the prompt and tool descriptions first; add 2–5 few-shot examples for tricky formats. Measure on the golden set.
3. **Is it a format problem?** Use guided decoding (NIM supports JSON-schema, regex and grammar-guided generation) instead of training the model to emit valid JSON.
4. **Is the prompt now long, slow or still inconsistent at volume?** Few-shot examples cost tokens on every call; if you need dozens of them, or latency/cost demands a smaller model, SFT (usually LoRA) distils them into weights.
5. **Are there many acceptable outputs, with a preference among them?** Preference tuning (DPO or RL) on chosen/rejected pairs or rewards.
6. **Is success mechanically checkable (tests pass, answer verifiable, tool call valid)?** RL with verifiable rewards can optimise it directly.

Always keep the evaluation suite fixed across the ladder so each rung is judged on the same data — and include a *general capability* set to detect forgetting.

## LoRA

LoRA (Hu et al., 2021) freezes the pretrained weight `W ∈ R^{d×k}` and learns a low-rank update `ΔW = B·A` with `A ∈ R^{r×k}`, `B ∈ R^{d×r}`, `r ≪ min(d, k)`, scaled by `α / r`:

```text
h = W·x + (α/r) · B·(A·x)          B initialised to 0 → training starts exactly at the base model
trainable params per adapted matrix = r · (d + k)
```

| Hyper-parameter | What it controls | Practical guidance |
|---|---|---|
| **rank r** (NeMo Customizer: `adapter_dim`) | capacity of the update | 8–16 for style/format/tool-use; 32–64+ for harder new skills; raising r beyond need adds memory, not quality |
| **alpha α** | scale of the update (`α/r`) | commonly α = r or 2r; if you change r keep α/r in mind — the effective learning rate of the adapter changes with it |
| **target modules** | which projections get adapters | attention only (q, v or q, k, v, o) is cheapest; adding MLP projections usually improves quality for skill learning at ~2–3× the parameters |
| **dropout** (`adapter_dropout`) | regularisation of the adapter | 0.0–0.1; higher for small datasets |
| **learning rate** | step size | LoRA tolerates higher LRs than full fine-tuning (e.g. 1e-4 range vs 1e-5); too high → forgetting and instability |
| **epochs / steps** | exposure | small datasets overfit fast; watch validation loss and the held-out capability set |

Worked parameter count (Llama-3.1-8B-style shapes: hidden 4096, 32 layers, grouped-query attention with 1024-dim K/V projections, MLP intermediate 14336), r = 16:

```python
def lora_params(r, shapes, layers):            # shapes: list of (d_in, d_out) per adapted matrix
    return layers * sum(r * (d_in + d_out) for d_in, d_out in shapes)

attn = [(4096, 4096), (4096, 1024), (4096, 1024), (4096, 4096)]         # q, k, v, o
mlp  = [(4096, 14336), (4096, 14336), (14336, 4096)]                     # gate, up, down
lora_params(16, attn, 32)          # 13,631,488  (~0.17% of 8B)
lora_params(16, attn + mlp, 32)    # 41,943,040  (~0.5% of 8B)
```

Memory back-of-envelope for training (weights and optimizer states only; activations extra):

| Method | Base weights | Trainable-state memory | 8B model, rough total |
|---|---|---|---|
| Full fine-tuning, mixed precision + Adam | 2 B/param (bf16) | ~14 B/param more (grads, fp32 master, Adam m and v) | ≈ 16 B × 8e9 ≈ 128 GB → multi-GPU |
| LoRA | 2 B/param frozen (bf16) | ~16 B × adapter params (≈ 42M) | ≈ 16 GB + < 1 GB |
| QLoRA | ~0.5 B/param (4-bit NF4) | same as LoRA | ≈ 4–5 GB + < 1 GB |

## QLoRA

QLoRA (Dettmers et al., 2023) keeps the frozen base in **4-bit NormalFloat (NF4)**, uses **double quantization** (quantizing the quantization constants) and **paged optimizers** to absorb memory spikes, and backpropagates through the dequantized weights into bf16 LoRA adapters. It trades some training throughput (dequantization overhead) and a small quality risk for a ~4× smaller base-weight footprint — the reason a 65B model became fine-tunable on a single 48 GB GPU in the paper. Serve the adapter on top of the unquantized (or separately quantized) base, and evaluate that *serving* configuration.

## Catastrophic forgetting

Training on a narrow task shifts weights away from general capabilities: the model gets better at your tool-calling format and worse at reasoning, safety refusals or other languages. Mitigations: LoRA with modest rank and LR (Biderman et al., 2024 found LoRA "learns less and forgets less" than full fine-tuning), fewer epochs, mixing in general instruction data (replay), KL-regularised objectives in preference tuning, and — above all — **measuring** it with a held-out capability/safety set that runs alongside the task set. A gain on the task set with an unmeasured loss elsewhere is not a result.

## Preference tuning and RL

```text
 base model ──SFT──► instruct/agent model ──preference tuning──► aligned policy
               ▲                               ▲
     demonstrations (prompt → ideal)     RLHF: human prefs → reward model → PPO (+KL to reference)
                                         DPO: chosen/rejected pairs → closed-form loss, no reward model
                                         RLVR: programmatic reward (tests pass, answer checks) → PPO/GRPO
```

- **SFT** teaches the format and skill from demonstrations (including tool-call transcripts). It is the prerequisite for the others.
- **RLHF** (InstructGPT): train a reward model on human pairwise preferences, then optimise the policy with PPO against it, with a KL penalty to the SFT reference to prevent reward hacking and drift. Powerful, operationally heavy (four models in play), unstable to tune.
- **DPO** (Rafailov et al., 2023): optimise the policy directly on preference pairs `(x, y_w, y_l)` with a logistic loss on the log-probability ratios against a frozen reference; `β` controls how far the policy may move from the reference. No reward model, no sampling loop, supervised-style training — the default choice when you have chosen/rejected pairs.
- **RL with verifiable rewards (RLVR)**: the reward is computed by a checker — unit tests, exact answer match, schema validity, a successful tool call — rather than a learned reward model. GRPO (introduced with DeepSeekMath) is a popular algorithm here; it normalises rewards within a group of samples per prompt instead of training a value model. Ideal for agents whose success is mechanically checkable; vulnerable to reward hacking if the checker is incomplete.

For agents, preference pairs can come from your evaluators: run the agent several times per task, score the candidates (trajectory + outcome evaluators), keep best vs worst as chosen/rejected. Your evaluation suite therefore doubles as a data engine — and you must keep a separate holdout to evaluate the tuned model.

## Implementation walkthrough

A NeMo Customizer-style job specification (field names as documented in the NeMo microservices hyper-parameter reference; the exact request envelope depends on the platform version):

```json
{
  "config": "<customization config / base model target>",
  "dataset": {"name": "support-agent-tool-calls-v3"},
  "hyperparameters": {
    "training_type": "sft",
    "finetuning_type": "lora",
    "epochs": 3,
    "batch_size": 16,
    "learning_rate": 0.0001,
    "lora": {"adapter_dim": 16, "alpha": 32, "adapter_dropout": 0.05}
  }
}
```

DPO on top of the SFT model (Customizer's documented DPO jobs are full-weight: they require `finetuning_type: all_weights` and produce a full model, not an adapter):

```json
{
  "hyperparameters": {
    "training_type": "dpo",
    "finetuning_type": "all_weights",
    "epochs": 1,
    "learning_rate": 9e-6,
    "dpo": {"ref_policy_kl_penalty": 0.05}
  }
}
```

Evaluate before and after on: (1) the task golden set, (2) the adversarial set, (3) a general-capability holdout, (4) latency/tokens. Only ship if (1) improves beyond the CI and (2)–(4) do not regress beyond their margins.

## NVIDIA implementation

- **NeMo Customizer** (NeMo microservices) runs customization jobs. The hyper-parameter reference lists `training_type` values `sft` (default), `dpo` and `distillation` (knowledge distillation from a `teacher` model), and `finetuning_type` values `lora`, `lora_merged` and `all_weights`. LoRA options include `adapter_dim` (default 8), `alpha` (default 16), `adapter_dropout` and `target_modules`; DPO options include `ref_policy_kl_penalty` (default 0.05) plus preference/SFT loss weights; DPO jobs require a model that supports `all_weights` (full-weight DPO, no LoRA adapter). A LoRA job produces an adapter attached to the base model entity; full fine-tuning produces a new model entity with customized weights.
- **NIM for LLMs** serves LoRA adapters dynamically on one base model: adapters live in the directory given by `NIM_PEFT_SOURCE`, a request selects one by using the adapter's name as `model`, and mixed batches with different adapters are supported (limits such as `NIM_MAX_LORA_RANK`, `NIM_MAX_GPU_LORAS`, `NIM_MAX_CPU_LORAS`; `NIM_PEFT_REFRESH_INTERVAL` picks up new adapters without restart). This makes per-task or per-tenant LoRA cheap to deploy — and every adapter must be evaluated in its serving configuration.
- **NeMo Agent Toolkit finetuning harness** (experimental) trains agent workflows in situ: trajectory builders run evaluations and compute rewards, a trainer adapter submits to a backend. Documented backends include OpenPipe ART for GRPO and **DPO with NeMo Customizer**, where test-time-compute candidates are scored and turned into chosen/rejected pairs, then submitted as a Customizer DPO job; runs start with `nat finetune --config_file ...`.
- **NeMo Evaluator** provides the before/after evaluation jobs (benchmarks, agentic metrics, LLM-as-a-judge) that close the customize → evaluate loop in the microservices platform.
- **NeMo RL** is NVIDIA's open-source post-training library for SFT, DPO and GRPO-style RL at scale.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Prompt + tool-description edits | behaviour is statable; fast iteration | behaviour must hold across thousands of edge cases at low latency | hours; no training |
| Few-shot examples | format/edge cases a few examples fix | examples bloat every call or leak across tasks | + prompt tokens each call |
| RAG / tools | knowledge gaps, freshness, citations | the gap is style or skill | retrieval latency, index upkeep |
| Guided decoding | parse/format failures | semantic errors | small decode overhead |
| LoRA SFT | stable skill/style; distil a big-model prompt into a small model; many adapters on one base | knowledge that changes weekly; < a few hundred good examples | GPU hours; adapter swap at serve time |
| QLoRA | GPU memory is the constraint | maximum training throughput matters | slower steps, small quality risk |
| Full fine-tuning (`all_weights`) | large data, large shift, dedicated model | small data (forgetting), many variants to serve | highest compute and storage |
| DPO | chosen/rejected pairs available; simpler than RLHF | no preference signal; need online exploration | ~SFT cost |
| RLHF (reward model + PPO) | complex human preferences, large budgets | small team, need stability | highest; four models |
| RLVR (e.g. GRPO) | success is mechanically checkable | checker is incomplete (reward hacking) | many rollouts per prompt |

## Exam distinctions

- Fine-tuning to add fast-changing facts; retrieval is cheaper to update, citable and auditable.
- Fine-tuning to fix invalid JSON when guided decoding (JSON schema / grammar) solves it at inference time.
- "Higher LoRA rank is always better": rank beyond the task's needs adds memory and overfitting risk; alpha/r is the effective scale, so changing r without revisiting alpha changes the update magnitude.
- QLoRA does not quantize the adapters to 4 bits — the frozen base is 4-bit NF4; adapters train in higher precision.
- DPO does not train a separate reward model; RLHF does. DPO still needs a frozen reference policy (the KL-style anchor, `ref_policy_kl_penalty` in Customizer).
- RLVR is not RLHF with humans in the loop: the reward is programmatic.
- Declaring success from task-set gains alone — without a general-capability and safety holdout you cannot see catastrophic forgetting.
- Preference-tuning a model that has not been SFT'd on the target format first.

## Technical self-assessment

1. A support agent must call a 12-parameter internal API; with a detailed tool description and 6 few-shot examples, 93% of calls are valid, but each request carries 3,000 extra prompt tokens and latency is over budget. What next?
<details><summary>Answer</summary>First, guided decoding against the API's JSON schema to eliminate structural errors. If semantic argument errors and latency remain, LoRA SFT on (context → correct tool call) transcripts to distil the few-shot behaviour into weights, dropping the examples from the prompt; evaluate tool-call accuracy, a general holdout and latency before and after.</details>

2. You have 20k pairs of agent responses where reviewers marked one as better, and a small team. RLHF or DPO, and why?
<details><summary>Answer</summary>DPO: it trains directly on chosen/rejected pairs with a supervised-style loss against a frozen reference, with no reward model or PPO loop, so it is simpler and more stable. RLHF is justified when you need a reusable reward model or online exploration.</details>

3. You move from r = 8, α = 16 to r = 32 and keep α = 16. What happened to the adapter's effective scale, and what might you see?
<details><summary>Answer</summary>The scaling α/r dropped from 2 to 0.5, so the update is scaled down 4×; training may look slower or underfit at the same learning rate. Keep α/r constant (e.g. α = 64) or retune the LR when changing rank.</details>

## Applied exam analysis

**Existing course bank Q39 · D3.8.** A full fine-tuning job creates a complete checkpoint rather than a LoRA delta. An engineer places it in a NIM PEFT adapter directory. Which correction is appropriate?

- **A.** Rename the full checkpoint to a tenant adapter name
- **B.** Lower LoRA rank in the serving request
- **C.** Change only the Toolkit evaluator prompt
- **D.** A compatible full-checkpoint deployment

**Answer: D.** Full weights and PEFT adapters have different loading contracts. The resulting checkpoint still needs a supported NIM/model configuration.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **A:** Renaming does not change its artifact format.
- **B:** A full checkpoint is not converted into a low-rank delta by a request.
- **C:** Evaluation prompts do not repair model loading.

## References

- NeMo microservices — Customizer overview: https://docs.nvidia.com/nemo/microservices/latest/customizer/index.html
- NeMo microservices — Customizer hyper-parameter options: https://docs.nvidia.com/nemo/microservices/25.11.0/fine-tune/manage-customization-jobs/hyperparameters.html
- NeMo Agent Toolkit — DPO with NeMo Customizer (finetuning harness): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/finetuning/dpo_with_nemo_customizer.md
- NVIDIA NIM for LLMs — Parameter-efficient fine-tuning (serving LoRA adapters): https://docs.nvidia.com/nim/large-language-models/1.12.0/peft.html
- NVIDIA NIM for LLMs — Structured generation: https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html
- NeMo RL: https://github.com/NVIDIA-NeMo/RL
- Hu et al., *LoRA: Low-Rank Adaptation of Large Language Models* (2021): https://arxiv.org/abs/2106.09685
- Dettmers et al., *QLoRA: Efficient Finetuning of Quantized LLMs* (2023): https://arxiv.org/abs/2305.14314
- Biderman et al., *LoRA Learns Less and Forgets Less* (2024): https://arxiv.org/abs/2405.09673
- Ouyang et al., *Training language models to follow instructions with human feedback* (2022): https://arxiv.org/abs/2203.02155
- Rafailov et al., *Direct Preference Optimization* (2023): https://arxiv.org/abs/2305.18290
- Shao et al., *DeepSeekMath* (GRPO, 2024): https://arxiv.org/abs/2402.03300
- Lambert et al., *Tülu 3* (RL with verifiable rewards, 2024): https://arxiv.org/abs/2411.15124
