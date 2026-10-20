---
id: D03
domain: D3
title: "Evaluation and Tuning"
weight: 13
hours: 8
---
# D3 · Evaluation and Tuning

## Domain structure: Evaluation methodology and optimization

**Prerequisites:** Agent trajectories; retrieval candidates; inference cost and latency.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Measurement targets | Outcome; trajectory; tool accuracy; state changes; pass@k; pass^k | Choose a measure that can detect the stated failure. |
| Retrieval and answer quality | Recall@k; MRR; nDCG; context precision/recall; faithfulness | Distinguish candidate omission, poor ranking and unsupported generation. |
| Evaluation validity | Rubrics; judge bias; human calibration; slices; holdouts; CI regression | Explain what the evidence establishes and where overfitting or noise remains. |
| Adaptation and optimization | Prompting; LoRA/QLoRA; SFT; DPO/RLHF; test-time budgets; A/B tests | Choose the intervention from the error source and validate cost-quality-latency trade-offs. |

```mermaid
flowchart TD
  Suite["Versioned task + reference set"] --> Run["Candidate and baseline trajectories"]
  Run --> Outcome["Outcome / state correctness"]
  Run --> Path["Tool, order and policy checks"]
  Run --> Profile["Tokens, cost, critical-path latency"]
  Outcome --> Gate["Slice-specific release gates"]
  Path --> Gate
  Profile --> Gate
  Gate --> Diagnosis["Targeted intervention + held-out retest"]
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=6). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 3.1 | [D03-L01 · Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](lessons/01-trajectory-evaluation-and-agent-benchmarks.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](lessons/03-eval-suites-ci-and-nat-profiler.md) |
| 3.2 | [D03-L02 · LLM-as-a-Judge, RAG Metrics and Retrieval Metrics](lessons/02-llm-judges-rag-and-retrieval-metrics.md); [D03-L05 · Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets](lessons/05-latency-cost-quality-tuning-and-ab-testing.md) |
| 3.3 | [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](../D10-human-ai-oversight/lessons/02-handoff-clarification-override-feedback.md); [D08-L03 · Drift, Incident Response, Feedback Loops and Regression Evals](../D08-run-monitor-maintain/lessons/03-drift-incidents-maintenance.md) |
| 3.4 | [D03-L04 · Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer](lessons/04-prompting-vs-finetuning-peft-and-preference-tuning.md); [D03-L05 · Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets](lessons/05-latency-cost-quality-tuning-and-ab-testing.md) |
| 3.5 | [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](lessons/03-eval-suites-ci-and-nat-profiler.md); [D03-L05 · Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets](lessons/05-latency-cost-quality-tuning-and-ab-testing.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D3.1, D3.5 | [D03-L01 · Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](lessons/01-trajectory-evaluation-and-agent-benchmarks.md) |
| D3.2, D3.3, D3.4 | [D03-L02 · LLM-as-a-Judge, RAG Metrics and Retrieval Metrics](lessons/02-llm-judges-rag-and-retrieval-metrics.md) |
| D3.6, D3.7 | [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](lessons/03-eval-suites-ci-and-nat-profiler.md) |
| D3.8, D3.9, D3.10 | [D03-L04 · Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer](lessons/04-prompting-vs-finetuning-peft-and-preference-tuning.md) |
| D3.11, D3.12 | [D03-L05 · Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets](lessons/05-latency-cost-quality-tuning-and-ab-testing.md) |

## Learning objectives

- Distinguish outcome, trajectory and step-level evaluation and compute tool-call precision/recall, argument accuracy, order and redundancy against a golden trajectory (D3.1)
- Design an LLM judge (pointwise vs pairwise, rubric, position swap, different-family judge) and calibrate it against human labels with Cohen's kappa (D3.2)
- Use faithfulness/groundedness, answer relevance, context precision and context recall to tell retrieval failures from generation failures (D3.3)
- Choose recall@k, MRR or nDCG@k for a retrieval stage and explain what a reranker can and cannot change (D3.4)
- Interpret GAIA, SWE-bench, AgentBench and τ-bench results and choose pass@k or pass^k for a deployment (D3.5)
- Build a golden/adversarial/regression dataset portfolio and a tiered, paired, three-valued CI gate (D3.6, D3.12)
- Run `nat eval` with evaluators, `--reps`, `--endpoint`, `--skip_workflow`, and read the profiler's token, latency and bottleneck outputs (D3.7)
- Decide between prompting, few-shot, guided decoding, retrieval and fine-tuning; set LoRA/QLoRA rank, alpha and target modules and detect catastrophic forgetting (D3.8, D3.9)
- Order SFT → DPO / RLHF / RL with verifiable rewards and map them to NeMo Customizer training types and the NeMo Agent Toolkit finetuning harness (D3.10)
- Tune temperature, max tokens, model size and reasoning budget against a quality/latency/cost frontier, use `nat optimize`, and run statistically sound offline comparisons and online A/B tests (D3.11, D3.12)

## Lessons and reading order

1. [Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](lessons/01-trajectory-evaluation-and-agent-benchmarks.md) — 40 min
2. [LLM-as-a-Judge, RAG Metrics and Retrieval Metrics](lessons/02-llm-judges-rag-and-retrieval-metrics.md) — 45 min
3. [Golden Sets, Regression Suites in CI, and nat eval + Profiler](lessons/03-eval-suites-ci-and-nat-profiler.md) — 45 min
4. [Prompting vs Fine-Tuning, LoRA/QLoRA, and Preference Tuning with NeMo Customizer](lessons/04-prompting-vs-finetuning-peft-and-preference-tuning.md) — 45 min
5. [Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets](lessons/05-latency-cost-quality-tuning-and-ab-testing.md) — 40 min

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Agent Toolkit — Evaluate workflows: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/evaluate.md
- NeMo Agent Toolkit — Profiler: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/profiler.md
- NeMo Agent Toolkit — Optimizer: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/optimizer.md
- NeMo Agent Toolkit — DPO with NeMo Customizer: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/finetuning/dpo_with_nemo_customizer.md
- NeMo Agent Toolkit documentation: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NeMo microservices — About evaluating (NeMo Evaluator): https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html
- NeMo Evaluator — agentic metrics: https://docs.nvidia.com/nemo/microservices/26.3.1/evaluator/metrics/agentic.html
- NeMo microservices — Customizer: https://docs.nvidia.com/nemo/microservices/latest/customizer/index.html
- NeMo Customizer hyper-parameters: https://docs.nvidia.com/nemo/microservices/25.11.0/fine-tune/manage-customization-jobs/hyperparameters.html
- NVIDIA NIM for LLMs — LoRA/PEFT serving: https://docs.nvidia.com/nim/large-language-models/1.12.0/peft.html
- NVIDIA NIM for LLMs — Reasoning models: https://docs.nvidia.com/nim/large-language-models/1.13.0/reasoning-model.html
- τ-bench (pass^k): https://arxiv.org/abs/2406.12045 · GAIA: https://arxiv.org/abs/2311.12983 · SWE-bench: https://arxiv.org/abs/2310.06770 · AgentBench: https://arxiv.org/abs/2308.03688
- Judging LLM-as-a-Judge (MT-Bench): https://arxiv.org/abs/2306.05685 · RAGAS: https://arxiv.org/abs/2309.15217
- LoRA: https://arxiv.org/abs/2106.09685 · QLoRA: https://arxiv.org/abs/2305.14314 · DPO: https://arxiv.org/abs/2305.18290
