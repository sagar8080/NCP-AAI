# NCA-GENL · Memory cheatsheet

Read this after the domain notes. Cover the right side of each table and explain it aloud. Return to a reading whenever you can recognize a term but cannot explain the decision it changes.

## Acronym key

| Term | Expansion |
|---|---|
| LLM / NLP / RAG | Large language model / natural language processing / retrieval-augmented generation |
| SFT / PEFT / LoRA | Supervised fine-tuning / parameter-efficient fine-tuning / low-rank adaptation |
| RLHF / PPO / DPO | Reinforcement learning from human feedback / proximal policy optimization / direct preference optimization |
| Q / K / V | Query / key / value |
| KV cache | Key–value cache |
| TP / FP / FN / TN | True positive / false positive / false negative / true negative |
| MAE / MSE / RMSE | Mean absolute error / mean squared error / root mean squared error |
| TF-IDF / PCA / EDA | Term frequency–inverse document frequency / principal component analysis / exploratory data analysis |
| MRR / nDCG | Mean reciprocal rank / normalized discounted cumulative gain |
| p95 / TTFT / SLO | 95th percentile / time to first token / service-level objective |
| PII | Personally identifiable information |

## Weight order: 30 → 24 → 22 → 14 → 10

**Core → Software → Experimentation → Data → Trust.** The first three account for 76%. These are official domain weights; no individual topic weights are published here.

## Core ML and AI · 30%

| Cue | Retrieve from memory |
|---|---|
| Learning paradigms | Supervised = supplied labels; unsupervised = structure; self-supervised = targets from data; RL = reward |
| Split discipline | Train learns; validation selects; test assesses. Fit preprocessing inside training folds |
| Bad on both train/validation | Underfitting, data/representation or optimization issue |
| Good train, poor validation | Overfitting or distribution mismatch |
| Attention | Q asks; K matches; V contributes. softmax(QKᵀ / √dₖ)V |
| Architectures | Encoder represents; decoder generates causally; encoder–decoder transforms input to output |
| Token versus embedding | Token ID is discrete; embedding is a vector representation |
| Cosine | Dot product divided by both norms; equals dot product for unit vectors |
| Updated/private facts | RAG; first ensure the relevant authorized evidence is retrieved |
| Format/instruction issue | Prompting/examples plus validation |
| Repeated behavior adaptation | Fine-tuning/PEFT; not a live factual database |
| Zero/one/few-shot | 0/1/several examples in context; no weight update |
| Temperature / top-k / top-p | Diversity / candidate count / cumulative probability mass |
| Generative families | GAN competes; VAE latent distribution; diffusion denoises |
| Paper reading | Task, baseline, data, metric, compute, limitations |

**RAG:** clean → chunk → embed → index; query → retrieve → rerank if useful → context → generate → verify.

## Software Development · 24%

| Cue | Retrieve from memory |
|---|---|
| NumPy / spaCy | Arrays / linguistic NLP pipeline |
| scikit-learn / Keras / PyTorch | Traditional ML / high-level neural networks / tensors and neural training |
| Transformers / vector DB | Pretrained models and tokenizers / similarity storage and search |
| CUDA | GPU compute/programming platform |
| TensorRT / TensorRT-LLM | Inference optimization / LLM inference optimization |
| Triton / NIM | Model serving / packaged inference microservices |
| NeMo / NeMo Guardrails | Model training/customization / application behavior constraints |
| ONNX | Model interchange; compatibility still needs checking |
| LoRA | Frozen base + trainable low-rank updates |
| QLoRA | Quantized base + adapter training |
| Prompt tuning | Learns soft prompts; differs from ordinary text prompting |
| Prefill / decode | Process input prompt / generate successive tokens |
| KV cache | Save repeated attention work; consumes memory |
| Batching | Often helps throughput; waiting can hurt latency |
| Quantization | Lower precision/memory; measure quality and supported performance |
| Memory estimate | Parameters × bytes gives weights only; add caches/buffers/state |
| Data / tensor / pipeline parallelism | Split batches / computation within model / model stages |
| Production | Validate, timeout, bounded retry, observe, version, rollback |

**Tool map:** optimize → TensorRT; serve → Triton; packaged inference → NIM; customize → NeMo.

## Experimentation · 22%

| Cue | Retrieve from memory |
|---|---|
| Fair comparison | Same representative held-out data, rubric and relevant settings; record changes |
| Precision | TP / (TP + FP): of predicted positives, how many correct? |
| Recall | TP / (TP + FN): of actual positives, how many found? |
| F1 | 2PR / (P + R) |
| Accuracy trap | Majority-only prediction can look strong on imbalance |
| Macro / micro / weighted | Equal class weight / pooled counts / class-support weighting |
| Perplexity | Token prediction uncertainty; compare compatible setups, not truth |
| BLEU / ROUGE | Reference overlap; insufficient for factual correctness |
| Recall@k / precision@k | Relevant items found / fraction of retrieved items relevant |
| MRR / nDCG | Early relevant rank / relevance-weighted ranking quality |
| Faithfulness / relevance / correctness | Supported by context / addresses question / agrees with reality |
| Evidence missing | Fix retrieval/data/context coverage first |
| Evidence present, answer unsupported | Fix context assembly/instructions/generation first |
| RLHF | SFT → preferences → reward model → policy optimization |
| DPO | Preference-pair optimization without separate reward-model/PPO loop |
| Human labels | Clear rubric, quality checks, disagreement review, responsible participation |

**Stop mixing metrics:** fluency ≠ correctness; grounding ≠ fresh facts; p95 latency ≠ mean latency.

## Data Analysis · 14%

| Cue | Retrieve from memory |
|---|---|
| Mean / median | Extreme-value sensitive / more robust center |
| MAE / MSE / RMSE | Absolute error / squared error / square-root squared error |
| R² | 1 − SSE/SST; can be negative; not classification accuracy |
| Preprocessing | Training-only fitting; inspect missingness, duplicates and outliers |
| Text cleaning | Preserve task meaning and pretrained-tokenizer expectations |
| Correlation | Association, not causality; can miss nonlinear dependence |
| Trend / categories / distribution | Line / bar / histogram |
| Group spread / relationship / errors | Box / scatter / confusion-matrix heatmap |
| cuDF / cuML / cuGraph / CuPy | GPU dataframes / ML / graphs / arrays |
| GPU speedup | Profile whole workload including transfer and fallback |

## Trustworthy AI · 10%

| Cue | Retrieve from memory |
|---|---|
| Bias sources | Sampling, labels, proxies, training objective and feedback |
| Fairness | Choose a relevant criterion; inspect group slices and tradeoffs |
| Privacy | Purpose, permission, minimization, access, secure logs and retention |
| Deletion | Source + chunks + vectors + caches; weights are a separate issue |
| Injection | Untrusted user/document content tries to become instructions |
| Defense | Separate instructions/data; enforce permissions; validate; monitor; escalate |
| Transparency | Disclose role, intended use, evidence and limits |
| Accountability | Owners, versions, records and incident handling |
| Sustainability | Sufficient model, measured resource use |

## Additional distinctions from the expanded readings

| Cue | Retrieve from memory |
|---|---|
| Parameters / hyperparameters | Learned weights/structure / configuration choices |
| Logistic regression | Classification probabilities despite its name |
| Bag-of-words / TF-IDF / embeddings | Term counts / corpus-weighted terms / learned dense representations |
| Standardization | Subtract training mean; divide by training standard deviation |
| Batch / epoch | Samples per update / pass over training data |
| Dropout | Training regularization; normally disabled during evaluation |
| Bi-encoder / cross-encoder | Separate embeddings for fast retrieval / jointly score candidate pairs |
| Extractive / abstractive summary | Select source passages / generate paraphrased content |
| Calibration | Predicted probabilities match observed frequencies |
| Ablation / A/B test | Isolate component contribution / compare alternatives on assigned traffic |
| Data / concept drift | Inputs change / input-to-outcome relationship changes |
| Equal opportunity / demographic parity | Comparable true-positive rates / positive-selection rates |

**Worked arithmetic:** TP 15, FP 10, FN 5 → precision 60%, recall 75%, F1 ≈ 66.7%. Errors 1, 1, 4 → MAE 2, MSE 6, RMSE ≈ 2.45. Top-5 finds 3 of 4 relevant passages → precision@5 60%, recall@5 75%.

## Ten last-minute distinctions

1. RAG changes available evidence; fine-tuning changes parameters.
2. Few-shot examples are context; LoRA adapters are trained parameters.
3. Encoder embeddings represent text; an autoregressive decoder generates text.
4. Good training accuracy does not establish generalization.
5. Validation selects; test is not a tuning target.
6. Recall favors finding positives; precision favors avoiding false positives.
7. A supported answer can still quote an outdated source.
8. Lower temperature does not eliminate hallucination.
9. Weight memory is not total runtime or training memory.
10. Guardrails and private hosting still need independent access/data controls.

## Exam reading rhythm

Find the requested outcome and its deciding constraint: fresh facts, latency, missed positives, privacy or supported output. Reject options that improve a different quantity. If two answers sound plausible, explain which one addresses the actual failure mechanism with the stated resources.

## Sources

[Official NVIDIA blueprint](https://www.nvidia.com/en-us/learn/certification/generative-ai-llm-associate/), checked October 6, 2026. Mechanism references and explanations are in [Core](core.md), [Software](software.md), [Experimentation](experimentation.md), [Data](data.md) and [Trust](trust.md). Supplementary topic inventory: [alelapi/nca-genl-prep](https://github.com/alelapi/nca-genl-prep).
