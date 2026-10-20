# Experimentation · 22%

## Make a result interpretable

An experiment asks whether a specific change improves a defined outcome under stated constraints. Write the hypothesis, baseline, evaluation set, primary metric and cost/latency guardrails before testing. Freeze other variables where possible. Record model/tokenizer versions, prompts, retrieval settings, decoding parameters, software/hardware and seeds. A fixed seed helps reproducibility but does not guarantee identical output across all systems.

A bigger model with a different prompt, dataset and GPU is not an isolated model-size experiment. Compare like with like and document unavoidable differences. Use representative cases, important slices and enough observations to distinguish signal from noise.

## Data and training preparation

Extract permitted data, remove corrupt/duplicate records, preserve provenance, tokenize using the intended model tokenizer and make appropriate train/validation/test splits. Avoid overlapping documents or near-duplicate samples across splits. Long inputs require deliberate truncation/chunking rather than silent loss of relevant information. Human labels need clear instructions and quality checks.

Observe training and validation loss together. Divergence can indicate overfitting; poor results on both can signal weak data, unsuitable representation or optimization trouble. Tune on validation data. Reusing the test set to pick prompts, checkpoints or hyperparameters turns it into a development set.

## Choose the metric for the failure cost

| Metric | What it measures | Common trap |
|---|---|---|
| Accuracy | Fraction of correct predictions | Can hide minority-class failure |
| Precision | TP / (TP + FP) | High precision can coexist with missed positives |
| Recall | TP / (TP + FN) | High recall can coexist with many false alarms |
| F1 | 2PR / (P + R) | Does not encode every real-world error cost |
| MAE | Mean absolute numeric error | Same units as the target |
| MSE / RMSE | Squared error / its square root | Larger errors receive greater penalty |
| Perplexity | Exponentiated average token negative log-likelihood | Compare with matching tokenization/data; not a truth score |
| BLEU / ROUGE | Reference overlap, commonly used for translation / summarization | Overlap does not establish factual support |
| Human or model judging | Rubric-based quality evaluation | Judge bias, inconsistency and contamination |

For imbalanced tasks, inspect class-level precision/recall and confusion matrices. Macro averaging weights classes equally; micro aggregates counts; weighted averaging uses class support. A single aggregate can hide poor performance on rare classes.

Model judges can help scale assessment but need calibration against human-reviewed examples, stable rubrics and checks for order/verbosity bias. Evaluate correctness, usefulness, safety and factual support separately when they matter.

## Diagnose RAG in two stages

Retrieval evaluation asks whether the needed evidence was found. Generation evaluation asks whether the answer used it properly.

**Recall@k** is the fraction of relevant items found among the top k, relative to the relevant items in the reference set. **Precision@k** is the fraction of retrieved top-k items that are relevant. Ranking metrics such as MRR reward placing a relevant result early; nDCG accounts for graded relevance and ordering.

| Evidence in retrieved context? | Answer supported? | Investigate first |
|---|---|---|
| No | No | Ingestion, chunking, filters, embeddings, retrieval/reranking |
| Yes | No | Instructions, context assembly and generation |
| Yes | Yes, but incomplete | Coverage and omitted required facts |

Faithfulness/groundedness asks whether claims follow from supplied context. Answer relevance asks whether the response addresses the question. Factual correctness asks whether it agrees with reality or an appropriate reference. An answer can faithfully repeat a stale source and still be wrong.

## Prompt experiments and hallucination

Compare zero-shot and few-shot prompts on the same held-out inputs. Keep model, decoding and evaluation rubric fixed. Example selection can affect results; do not use evaluation answers as demonstrations. Prompt sensitivity and long-context failure deserve specific test cases.

Hallucinations are unsupported or incorrect generated claims. Mitigations include better evidence, clear source-use instructions, constrained/validated outputs, uncertainty handling and task-specific evaluation. Lowering temperature reduces sampling variation; it does not provide knowledge. Larger context alone does not make the model use every passage correctly.

## Alignment and human feedback

A common RLHF sequence is **supervised fine-tuning → human preference comparisons → reward model → policy optimization**. The reward model estimates preference, not objective truth. PPO is a policy optimization method used in some RLHF pipelines. DPO can optimize from preference pairs without a separately trained reward model and PPO-style loop.

Annotators need informed participation, clear guidelines, representative coverage and fair treatment. Use multiple raters or adjudication for ambiguous cases; disagreement can expose an unclear rubric. Watch reward hacking, preference bias and sycophancy: pleasing a judge is not the same as being correct.

## Worked decision

Prompt B raises mean quality from 7.8 to 8.0 but increases p95 latency by 40% and performs worse for one language. Repeat the comparison, inspect uncertainty and language slices, and check the latency constraint. The aggregate improvement alone does not justify rollout.

## Recall before looking

Why can a faithful RAG answer be incorrect? Why should you not tune a prompt against the test set? Which metric matters when missing a positive is especially costly?

<details>
<summary>Check your explanation</summary>

Faithfulness refers to the supplied evidence, which may be outdated or wrong. Repeated test-driven choices leak evaluation information into development. Recall measures missed-positive coverage; retain a precision/cost guardrail as well.

</details>

## Training controls and experiment records

Learning rate, batch size, number of epochs, regularization and checkpoint selection can change both quality and resource use. A learning-rate schedule changes update size across training. Gradient accumulation combines gradient contributions across smaller microbatches to approximate a larger update batch; it can reduce per-microbatch memory demand without making all other memory costs disappear. Mixed precision uses appropriate numerical formats to improve efficiency, while retaining sufficient stability.

Training data teaches the model; development data guides these choices. A checkpoint chosen for minimal training loss may have worse generalization than an earlier checkpoint. Keep a run record with dataset/version, split rules, settings, metric results and artifacts. Record failed runs too: an undocumented failure can be repeated or hidden by selective reporting.

Data collection for pretraining emphasizes breadth/quality; supervised tuning needs examples matched to the task; preference optimization needs comparisons with useful discrimination. More low-quality or duplicated data can reinforce unwanted behavior instead of improving it.

## Worked metric calculations

An illustrative detector evaluates 100 messages: 20 truly need escalation. It correctly flags 15 of those and incorrectly flags 10 others.

- TP = 15, FN = 5, FP = 10, TN = 70.
- Accuracy = (15 + 70) / 100 = **85%**.
- Precision = 15 / (15 + 10) = **60%**.
- Recall = 15 / (15 + 5) = **75%**.
- F1 = 2 × 0.60 × 0.75 / (0.60 + 0.75) ≈ **66.7%**.

The system finds three quarters of required escalations, but four out of ten flagged messages are unnecessary escalations. Whether that is acceptable depends on the costs of missed cases and wasted review time. Moving a decision threshold can trade precision against recall; select it using validation data and report the resulting operating point.

ROC curves plot true-positive rate against false-positive rate across thresholds. Precision–recall curves focus on positive-prediction quality and coverage, often useful under strong imbalance. AUC summarizes a curve, not performance at the one threshold deployed. A model can rank well and still produce poorly calibrated probabilities. Calibration asks whether cases assigned a probability near 0.8 succeed approximately 80% of the time.

For a RAG example, suppose four passages are labeled relevant and top-5 retrieval finds three of them plus two irrelevant passages. Precision@5 is **3/5 = 60%** and recall@5 is **3/4 = 75%**. If the first relevant passage is at rank 2, reciprocal rank is **1/2**; MRR averages that value across queries. These measures assess retrieval, not whether the final answer is true.

## Match generation evaluation to the task

Exact match is useful when only one normalized answer is acceptable, but it can reject equivalent wording. Token overlap can miss meaning, factual mistakes or important omissions. Semantic similarity can reward a plausible paraphrase that reverses a crucial condition. Human review or a calibrated judge should use task-specific criteria rather than a single vague "good answer" score.

For a summary, check coverage of important points, invented facts, contradictory claims and compression. For structured extraction, check field-level accuracy, required-field presence, schema validity and whether values are supported. For a chatbot, include multi-turn consistency and refusal/escalation behavior. For code or mathematical tasks, runnable checks or verified calculations can provide stronger evidence than prose judgments where feasible.

Perplexity depends on the tokenization and evaluation distribution. In a compatible setup, lower perplexity means better assigning probability to observed tokens; it does not establish safer responses, better instruction following or correct citations. Do not compare it blindly across unrelated model/tokenizer setups.

## Offline tests, A/B tests and ablations

Offline evaluation uses an established set of examples without exposing users to every candidate. Online A/B testing assigns eligible traffic to alternatives and compares a defined outcome. Choose the assignment unit to avoid contamination: assigning by user/session may be preferable when one user has multiple dependent interactions. Account for seasonality, concurrent product changes and important user segments.

An ablation removes or changes one component to investigate its contribution, such as retrieval with versus without reranking. If removing reranking reduces cost with no meaningful quality loss on representative inputs, the simpler pipeline may be preferable. A narrow evaluation set cannot establish that the component is unnecessary for every future task.

Repeatedly checking results and stopping when a favorable difference appears can bias conclusions. Agree on the comparison method and interpret effect size and uncertainty together. Offline gains still need operational checks before deployment.

## Human preference collection in practice

Show annotators the prompt, relevant evidence and candidate answers with an explicit rubric. Rotate or randomize answer presentation to reduce position bias. Include quality-control examples and adjudicate disagreements; some disagreements reflect legitimate preference differences rather than careless annotators.

Keep preference for style separate from factual support when possible. A reward model may favor length or confident language unless the data/rubric discourages it. Optimization can amplify these shortcuts. Continue evaluating downstream behavior rather than assuming reward improvement is the final objective.

**Changed constraint:** a preference judge rates an unsupported answer above a cautious one. Add evidence-based correctness criteria, inspect the preference labels and assess the reward/judge behavior. Training harder against a flawed reward can intensify the problem.

## Primary references

[scikit-learn evaluation metrics](https://scikit-learn.org/stable/modules/model_evaluation.html), [Hugging Face RLHF explanation](https://huggingface.co/blog/rlhf), [DPO paper](https://arxiv.org/abs/2305.18290), [LM Evaluation Harness](https://github.com/EleutherAI/lm-evaluation-harness).
