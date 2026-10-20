---
id: cards-D03
domain: D3
title: "D3 Flashcards"
---

### C1
- subtopic: D3.1
- tags: definition, nvidia

**Q:** What is the difference between final-answer (outcome) evaluation and trajectory evaluation of an agent?

**A:** Final-answer evaluation checks only the output returned to the user. Trajectory evaluation checks the intermediate path: which tools were called, in what order, with which arguments, and how many steps. A correct answer can hide duplicate side effects or skipped checks. NeMo Agent Toolkit offers a `trajectory` evaluator, and NeMo Evaluator a `tool_call_accuracy` metric.

### C2
- subtopic: D3.1
- tags: number

**Q:** 50 cases, correct tool chosen in 46, correct tool *and* arguments in 31. What are tool-selection accuracy and full tool-call accuracy?

**A:** Tool selection = 46/50 = 92%. Full tool-call accuracy = 31/50 = 62%. Most of the loss (15 of 19 failures) comes from argument extraction, not tool choice.

### C3
- subtopic: D3.1
- tags: trap

**Q:** Your tool-call metric only checks that every *required* call appears. Why can it report 97% while the agent wastes money?

**A:** It is a recall-only metric, so extra or unnecessary calls cost nothing. Add tool-call precision (the share of executed calls that were expected), step counts and cost budgets.

### C4
- subtopic: D3.1
- tags: trade-off

**Q:** When is final-answer evaluation alone enough, and when is trajectory evaluation required?

**A:** Final-answer evaluation is enough for read-only tasks where any path to the correct output is acceptable. Trajectory evaluation is needed for side-effecting tools, required orderings (check before act), audit requirements, or cost and step efficiency goals.

### C5
- subtopic: D3.1
- tags: concept

**Q:** Why should tool-argument checks be type-aware rather than exact string matches?

**A:** Equivalent values can have different representations, such as the same instant in two timezones or the same list in a different order. Normalise timestamps, compare order-free lists as sets, and keep exact match only for opaque IDs. Otherwise you get false failures and people stop trusting the metric.

### C6
- subtopic: D3.2
- tags: definition

**Q:** Name three well-documented LLM-as-a-judge biases.

**A:** Position bias (favouring the first or second slot in pairwise comparisons), verbosity bias (favouring longer answers) and self-preference or self-enhancement bias (favouring outputs from its own model family or in its own style).

### C7
- subtopic: D3.2
- tags: trade-off

**Q:** Pointwise vs pairwise judging: which one fits which job?

**A:** Pointwise, with an anchored rubric, gives an absolute verdict per answer, which suits quality gates and monitoring. Pairwise compares two candidates, which is more sensitive for choosing between versions but gives no absolute bar and needs order swapping to control position bias.

### C8
- subtopic: D3.2
- tags: number

**Q:** Judge vs human on 100 items: agreement is 80%, the judge passes 75% and humans pass 65%. What is Cohen's kappa?

**A:** p_e = 0.75×0.65 + 0.25×0.35 = 0.575. κ = (0.80 − 0.575) / (1 − 0.575) ≈ 0.53, which is only moderate agreement. Raw agreement overstates reliability because much of it is expected by chance.

### C9
- subtopic: D3.2
- tags: concept

**Q:** Why do LLM judges grade maths or multi-step calculations poorly, and what is the fix?

**A:** A judge struggles to grade problems it cannot reliably solve itself. Use reference-guided grading: give the judge a verified reference answer and ask it to compare against it.

### C10
- subtopic: D3.2
- tags: trap

**Q:** True or false: switching the judge to a larger model removes the need to calibrate it against human labels.

**A:** False. Larger judges still show position, verbosity and self-preference biases. Always measure judge–human agreement on a stratified labelled sample, and re-measure when the judge model, prompt or rubric changes.

### C11
- subtopic: D3.3
- tags: definition

**Q:** Faithfulness (groundedness) vs answer relevance: what does each measure?

**A:** Faithfulness asks whether the answer's claims are supported by the retrieved context. Answer relevance asks whether the answer addresses the question. An answer can be fully grounded yet irrelevant, or relevant yet unsupported.

### C12
- subtopic: D3.3
- tags: definition

**Q:** Context precision vs context recall?

**A:** Context precision asks whether the relevant chunks are ranked above the irrelevant ones (a rank-sensitive signal-to-noise measure). Context recall asks whether the retrieved context covers all the facts the reference answer needs. Recall needs a reference; faithfulness and relevance do not.

### C13
- subtopic: D3.3
- tags: number

**Q:** Relevant chunks sit at ranks 1, 2 and 4 of 5. What is the RAGAS-style context precision (mean precision@k at the relevant ranks)?

**A:** (1/1 + 2/2 + 3/4) / 3 ≈ 0.92. If they were at ranks 2, 3 and 5, it would be (1/2 + 2/3 + 3/5) / 3 ≈ 0.59. Plain precision@5 is 0.60 in both cases.

### C14
- subtopic: D3.3
- tags: trap

**Q:** An answer is correct but uses a fact that is not in the retrieved context. How does faithfulness score it?

**A:** Low. Faithfulness measures support by the context, not truth in the world. The reverse also holds: a faithful answer built on an outdated chunk is still wrong.

### C15
- subtopic: D3.3
- tags: nvidia

**Q:** Which three Ragas metrics do the NeMo Agent Toolkit evaluation docs recommend for RAG workflows?

**A:** `AnswerAccuracy` (against the expected answer), `ResponseGroundedness` (response supported by the retrieved context) and `ContextRelevance` (retrieved context relevant to the question). Each is configured as `_type: ragas` with `metric:` and a judge `llm_name`.

### C16
- subtopic: D3.4
- tags: definition

**Q:** Define recall@k, MRR and nDCG@k in one line each.

**A:** Recall@k is the share of all relevant items found in the top k. MRR is the mean of 1/rank of the first relevant item, with 0 if it is missing. nDCG@k is graded gain discounted by log2(rank + 1), normalised by the ideal ranking.

### C17
- subtopic: D3.4
- tags: trade-off

**Q:** Which retrieval metric fits which situation?

**A:** Recall@k fits when the model reads all k results and missing evidence is the harm. MRR fits when there is one right item and cost grows with its position. nDCG fits when relevance is graded and ordering matters, such as exact part vs substitute.

### C18
- subtopic: D3.4
- tags: number

**Q:** First-relevant ranks for five queries: 1, 3, missing, 2, 4. What is the MRR?

**A:** (1 + 1/3 + 0 + 1/2 + 1/4) / 5 ≈ 0.42. A miss counts as 0. Dropping it would give 0.52, which is a common error.

### C19
- subtopic: D3.4
- tags: trap

**Q:** Old labels were made by judging only BM25's top 20. Why might a new dense retriever look worse than it is?

**A:** Pooling bias: relevant documents that only the new system retrieves were never judged, so they count as irrelevant. Judge the union of both systems' top results before comparing.

### C20
- subtopic: D3.4
- tags: number

**Q:** 4 relevant passages exist and the top 5 contains 2 of them. What are recall@5 and precision@5?

**A:** Recall@5 = 2/4 = 0.50. Precision@5 = 2/5 = 0.40. If only the top 5 reach the LLM, half of the evidence is missing from its context.

### C21
- subtopic: D3.5
- tags: definition

**Q:** pass@k vs pass^k?

**A:** pass@k is the probability that at least one of k attempts succeeds, which fits when a verifier can pick the winner. pass^k is the probability that all k attempts succeed, which measures consistency (introduced with τ-bench). As k grows, pass@k rises and pass^k falls.

### C22
- subtopic: D3.5
- tags: number

**Q:** n = 10 samples and c = 3 pass. What is pass@3 with the unbiased estimator 1 − C(n−c,k)/C(n,k)?

**A:** 1 − C(7,3)/C(10,3) = 1 − 35/120 ≈ 0.71. The naive 1 − (0.7)³ ≈ 0.66 is the with-replacement approximation, which is biased for small n.

### C23
- subtopic: D3.5
- tags: concept

**Q:** Match each benchmark to what it measures: GAIA, SWE-bench Verified, AgentBench, τ-bench.

**A:** GAIA: assistant questions needing reasoning, browsing and tools, with short answers across three difficulty levels. SWE-bench Verified: patches that must resolve real GitHub issues, checked by repository tests. AgentBench: an LLM acting as an agent across environments (OS, DB, knowledge graph, web and others). τ-bench: policy-following tool agents in conversation with users, judged on the final database state.

### C24
- subtopic: D3.5
- tags: trap

**Q:** Why can a high public-benchmark score mislead a model choice?

**A:** Contamination (the tasks predate the training cutoff) and distribution shift (public repos and tasks differ from your stack). Select models on a private, held-out set that mirrors your real work.

### C25
- subtopic: D3.5
- tags: trade-off

**Q:** Code agent with an automatic verifier that returns only passing results: pass@k or pass^k?

**A:** pass@k. The user receives a result if any attempt passes. Use pass^k when every run is exposed to the user and the same request must succeed every time.

### C26
- subtopic: D3.6
- tags: concept

**Q:** What are the three kinds of evaluation set, and what does each one catch?

**A:** A golden set holds representative tasks with verified answers and tracks overall quality. An adversarial set holds edge cases, ambiguity, out-of-scope requests and injections, and probes robustness. A regression suite holds past failures and must-pass behaviours, and catches things that were fixed and then broke again.

### C27
- subtopic: D3.6
- tags: trap

**Q:** A prompt revision adds few-shot examples copied from the golden set and the score jumps. Is this a valid gain?

**A:** No. The test set is contaminated through the prompt. Remove those cases (and near-duplicates) from the test split, or take the examples from a separate development pool.

### C28
- subtopic: D3.6
- tags: trade-off

**Q:** How do you structure evaluation in CI so it is both fast and thorough?

**A:** Tier it. Run a small smoke and must-pass set on every PR, the full golden and adversarial suites nightly or before release, and expensive judge-heavy or multi-rep runs before promotion.

### C29
- subtopic: D3.6
- tags: concept, nvidia

**Q:** A CI gate flips between pass and fail with no code change. What is the fix?

**A:** Measure run-to-run noise with repeated runs (for example `nat eval --reps`), gate on the mean with a tolerance derived from that noise, and keep separate hard must-pass cases. Do not lower the threshold blindly or delete the flaky cases.

### C30
- subtopic: D3.6
- tags: trap

**Q:** Why is relabelling expected answers with the current model's outputs a mistake?

**A:** It is circular: it makes current behaviour, including its errors, the definition of correct, so regressions and existing bugs become invisible. Labels need human or verified sources.

### C31
- subtopic: D3.7
- tags: nvidia

**Q:** What do `--skip_workflow` and `--skip_completed_entries` do in `nat eval`?

**A:** `--skip_workflow` runs only the evaluators on a dataset that already has generated answers. `--skip_completed_entries` resumes an interrupted run: it re-runs the workflow only for entries without a generated answer. Pass the saved `workflow_output.json` as `--dataset` in both cases.

### C32
- subtopic: D3.7
- tags: nvidia

**Q:** Which `nat eval` flags evaluate a remote deployment, repeat runs, and change config values?

**A:** `--endpoint <url>` runs the workflow on a remote `nat serve` deployment while evaluation happens locally. `--reps N` repeats the evaluation N times. `--override <key> <value>` changes config values, for example `eval.general.max_concurrency 1`.

### C33
- subtopic: D3.7
- tags: nvidia

**Q:** Name four NeMo Agent Toolkit profiler analyses enabled under `eval.general.profiler`.

**A:** `token_uniqueness_forecast`, `workflow_runtime_forecast`, `prompt_caching_prefixes` (repeated prefixes worth KV-cache reuse) and `bottleneck_analysis` (`enable_nested_stack` for nested tool-in-tool bottlenecks). Others include `concurrency_spike_analysis` (with `spike_threshold`) and `compute_llm_metrics`.

### C34
- subtopic: D3.7
- tags: nvidia

**Q:** Which profiler output files hold what?

**A:** `all_requests_profiler_traces.json` holds the raw traces. `standardized_data_all.csv` holds per-event usage such as prompt and completion tokens, useful for pandas analysis. `inference_optimization.json` holds computed metrics, including 90/95/99% confidence intervals for latency, throughput and runtime.

### C35
- subtopic: D3.7
- tags: nvidia, trap

**Q:** Your `trajectory` evaluator triggers HTTP 429 from the judge endpoint. What do you change?

**A:** Lower `eval.general.max_concurrency` (the default is 8) so fewer entries hit the judge in parallel. `--skip_workflow` does not help, because evaluator judge calls still run, and `--reps` adds more load.

### C36
- subtopic: D3.7
- tags: nvidia

**Q:** When do you use `tunable_rag_evaluator` instead of the `ragas` evaluator in `nat eval`?

**A:** When you need an editable judge prompt (`judge_llm_prompt`) or scoring against an expected-answer *description*, with tunable coverage, correctness and relevance weights (`default_score_weights`). The prompts of the Ragas NV metrics are not configurable.

### C37
- subtopic: D3.8
- tags: trade-off

**Q:** In what order do you usually try prompt engineering, few-shot, retrieval and fine-tuning?

**A:** Clear instructions and tool descriptions first, then few-shot (static or retrieved) examples, then RAG or tools for knowledge, then fine-tuning for stable behaviour, format or style that prompting cannot reach. Measure on the eval set at each step.

### C38
- subtopic: D3.8
- tags: trap

**Q:** Should you fine-tune to teach an agent prices that change daily?

**A:** No. Fine-tuned facts go stale immediately, and retraining that often is impractical. Volatile knowledge belongs in retrieval or tool calls at runtime. Fine-tune for stable behaviour, format and style.

### C39
- subtopic: D3.8
- tags: concept

**Q:** What is dynamic few-shot, and when does it beat a static example set?

**A:** For each request, retrieve the most similar labelled examples and insert them into the prompt. It wins when there are many categories or cases that a fixed handful of examples cannot cover, and it adapts to label changes without retraining.

### C40
- subtopic: D3.8
- tags: trade-off, nvidia

**Q:** A long, identical few-shot prefix is sent on 400k calls a day and the policy changes monthly. Fine-tune it away or cache it?

**A:** Put it first as a stable prefix and use prefix (KV-cache) reuse. You get lower time-to-first-token and cost with no quality risk, and monthly edits stay text changes. The NeMo Agent Toolkit profiler's `prompt_caching_prefixes` finds such prefixes.

### C41
- subtopic: D3.8
- tags: concept

**Q:** Which signals favour fine-tuning over prompting?

**A:** A stable task, plenty of good labelled examples, prompting has plateaued below target, the style is hard to describe but easy to show, or a long prompt makes per-call cost or latency too high at high volume.

### C42
- subtopic: D3.9
- tags: number

**Q:** How many LoRA parameters does rank 16 add to one 4096×4096 matrix, and to q and v across 32 layers?

**A:** r(d + k) = 16 × 8,192 = 131,072 per matrix (about 0.8% of 16.8M). For q and v in 32 layers: 64 × 131,072 ≈ 8.4M trainable parameters.

### C43
- subtopic: D3.9
- tags: trap

**Q:** You raise LoRA rank from 8 to 32 but keep alpha at 16. What happens to the update scale?

**A:** Standard LoRA scales the update by alpha/r, so it drops from 2.0 to 0.5 and the effective step size shrinks. Scale alpha with rank (for example alpha = 2r), retune the learning rate, or use rsLoRA (alpha/√r).

### C44
- subtopic: D3.9
- tags: concept

**Q:** What does QLoRA quantise, and what stays in higher precision?

**A:** The frozen base weights are stored in 4-bit NF4 (with double quantisation, plus paged optimisers to handle memory spikes). The LoRA adapters are trained in higher precision, with gradients flowing through the quantised base.

### C45
- subtopic: D3.9
- tags: nvidia

**Q:** Which `finetuning_type` values and LoRA hyperparameters does NeMo Customizer expose?

**A:** `finetuning_type`: `lora`, `lora_merged` or `all_weights`. LoRA hyperparameters: `adapter_dim` (rank), `alpha`, `adapter_dropout` and `target_modules`.

### C46
- subtopic: D3.9
- tags: trade-off, nvidia

**Q:** 40 tenants each have their own LoRA adapter, traffic is low per tenant, and GPU budget is tight. Merged models or unmerged adapters?

**A:** Unmerged adapters on shared base-model deployments that load adapters per request (multi-LoRA serving, which NIM supports). Merging (`lora_merged`) avoids adapter overhead but needs a full model per tenant.

### C47
- subtopic: D3.10
- tags: definition

**Q:** SFT vs DPO vs RLHF (PPO) vs RL with verifiable rewards: what does each learn from?

**A:** SFT learns from demonstrations. DPO learns from preference pairs, with no reward model. RLHF trains a reward model on preferences, then optimises the policy with RL. RLVR uses a programmatic checker (tests, exact results) as the reward, for example with GRPO.

### C48
- subtopic: D3.10
- tags: nvidia

**Q:** Which `training_type` values does NeMo Customizer list, and what is the DPO record format?

**A:** `sft` (the default), `dpo` and `distillation`. A DPO record has `prompt`, `chosen_response` and `rejected_response`.

### C49
- subtopic: D3.10
- tags: nvidia, trade-off

**Q:** What does `ref_policy_kl_penalty` control in a Customizer DPO job, and which way do you move it for drift?

**A:** It sets how strongly the policy is penalised for moving away from the reference model (β in DPO). If you see degeneration, broken formats or lost general skills, increase it. If the preference gain is too small, decrease it carefully.

### C50
- subtopic: D3.10
- tags: trap

**Q:** Training reward on unit tests climbs to 0.9, but patches delete tests. What is happening?

**A:** Reward hacking: the policy maximises the verifier, not the intent. Protect test files, grade on hidden tests and penalise tampering. More training makes it worse.

### C51
- subtopic: D3.10
- tags: trap

**Q:** A DPO model becomes verbose, and chosen responses were longer in 82% of pairs. Why?

**A:** Length was a shortcut in the preference data, and DPO learned it. Rebalance or filter pairs so length does not predict the chosen response, and evaluate with length-controlled, human-calibrated judging.

### C52
- subtopic: D3.11
- tags: trade-off

**Q:** What temperature fits tool-calling steps and what fits narrative steps?

**A:** Use 0 or near 0 for planning and tool arguments, for repeatable, valid calls that are easier to debug and evaluate. Use moderate temperature only where variety helps, such as the final prose. Set it per step, not globally.

### C53
- subtopic: D3.11
- tags: trap

**Q:** Does lowering `max_tokens` reduce randomness or make answers more concise?

**A:** Neither. It only truncates output. It can cut off tool-call JSON or reasoning. Size it per call type from the observed output lengths.

### C54
- subtopic: D3.11
- tags: trade-off

**Q:** How should reasoning (thinking) budget be set in a multi-step agent?

**A:** Per step type: off or minimal for simple lookups (large latency and token savings), on for hard planning steps where evaluation shows a gain. Confirm latency and quality on both slices.

### C55
- subtopic: D3.11
- tags: nvidia

**Q:** What does `nat optimize` search over, and how does it handle noisy scores?

**A:** It searches numeric parameters (for example `temperature`, `top_p`, `max_tokens`) with Optuna and prompts with a genetic algorithm, against weighted `eval_metrics` (each with a `direction` and `weight`). `reps_per_param_set` repeats each configuration to smooth out noise.

### C56
- subtopic: D3.11
- tags: concept, nvidia

**Q:** Latency is 10 s: 3 s LLM, 6 s sequential independent tools, 1 s other. Where do you tune first?

**A:** Parallelise the tools, cutting 6 s to about 2 s. A 2× faster LLM saves only about 1.5 s. Bigger server batch sizes raise throughput, not single-request latency at low concurrency. Profile first, for example with the NeMo Agent Toolkit profiler's bottleneck analysis.

### C57
- subtopic: D3.12
- tags: number

**Q:** 40 of 50 cases pass. What is the approximate 95% confidence interval?

**A:** SE = √(0.8×0.2/50) ≈ 0.057, and ±1.96×SE ≈ ±11 points, so roughly 69%–91%. Small evaluation sets cannot separate a few-point difference.

### C58
- subtopic: D3.12
- tags: number

**Q:** About how many tasks per arm are needed to detect 80% → 85% (α = 0.05 two-sided, 80% power, independent arms)?

**A:** n ≈ (1.96 + 0.84)² × (0.16 + 0.1275) / 0.05² ≈ 900 per arm. A paired design on the same tasks usually needs far fewer.

### C59
- subtopic: D3.12
- tags: trap

**Q:** Why is stopping an A/B test the first day p < 0.05 a mistake?

**A:** Peeking repeatedly at an unadjusted test inflates the false-positive rate well above 5%. Use a fixed horizon or a sequential design with adjusted boundaries.

### C60
- subtopic: D3.12
- tags: concept

**Q:** What should the randomisation unit be for an agent A/B test with multi-session journeys, and what is a guardrail metric?

**A:** Randomise at the user or journey level so each person sees one variant throughout. Guardrail metrics (escalations, complaints, p95 latency) are fixed in advance and can block a launch even when the primary metric wins.
