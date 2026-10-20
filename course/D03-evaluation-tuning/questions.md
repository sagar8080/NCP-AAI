---
id: bank-D03
title: "D3 Question Bank"
theme: "Evaluation and Tuning — intermediate to hard"
---

### Q1
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A long Toolkit evaluation was interrupted after 600 of 1,000 rows produced outputs. The remaining rows need workflow execution. Which resume option matches this task?

A. --skip_workflow for every row
B. NIM_SERVED_MODEL_NAME
C. --skip_completed_entries with partial output records
D. A higher profiler sampling rate

#### Explanation
The completed-entry option skips rows that already contain workflow results. Preserve record identifiers and the evaluated configuration to avoid mixing incompatible runs.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Unfinished rows have no workflow output to grade.
- **B:** A model alias is unrelated to evaluation progress.
- **D:** Sampling does not resume completed dataset entries.

### Q2
- domain: D3
- subtopic: D3.2
- objective: 3.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

An insurance team wants a nightly job that flags any claims-summary answer that falls below an "acceptable" quality bar, so reviewers can inspect those answers individually. There is only one agent version in production and no baseline answer to compare against. Which LLM-as-a-judge setup fits BEST?

A. Pointwise scoring against an anchored rubric, with a pass threshold calibrated on human labels
B. Pairwise comparison of each answer against a randomly chosen other answer from the same night
C. Pairwise comparison with position swapping, reporting the overall win rate of the production agent
D. An unanchored 1–100 score from the judge, with the bottom 10% of each night flagged

#### Explanation
The job needs an absolute decision about each single answer ("below the bar or not") with no comparison candidate. That is pointwise evaluation. An anchored rubric with a threshold calibrated against human labels makes the pass/fail line meaningful and stable across nights.

- **B:** Comparing against an unrelated answer to a different question says nothing about whether this answer meets the bar.
- **C:** Pairwise win rates rank two versions against each other. With one version and no baseline, there is nothing to compare, and a win rate cannot flag individual answers.
- **D:** A fixed bottom 10% always flags answers, even on a night when all of them are fine. An unanchored 1–100 scale is also poorly calibrated.

### Q3
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

Toolkit tracing shows model calls, but an expensive ordinary Python helper remains inside an opaque parent span. Which instrumentation is appropriate?

A. Change the NIM model name to the helper’s name
B. The profiler’s track_function decorator
C. Add a tool description mentioning the helper
D. Enable guided_json on the judge

#### Explanation
The profiler can instrument otherwise invisible helper functions. This separates helper work from model time and makes the critical path inspectable.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** A serving model identifier cannot instrument Python control flow.
- **C:** Descriptions guide selection, not runtime tracing.
- **D:** Output constraints do not create spans.

### Q4
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

Toolkit evaluation concurrency overloads a shared NIM even though one test case succeeds. Which Toolkit control directly reduces parallel evaluation entries?

A. NIM_MODEL_PROFILE set to the dataset name
B. max_tool_calls raised on every agent
C. The vector index’s top_k increased
D. eval.general.max_concurrency

#### Explanation
Entry concurrency controls how much evaluation work overlaps. Coordinate it with provider limits and distinguish evaluation traffic from production workload.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** A profile is not a dataset scheduling control.
- **B:** More tool work can increase load.
- **C:** More retrieval work does not bound evaluation concurrency.

### Q5
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

The team needs to search prompt and parameter candidates automatically in Toolkit, using correctness and latency objectives. Which command family performs the search?

A. nat optimize with explicit objectives
B. nat info components
C. nat validate
D. nat mcp serve

#### Explanation
The optimizer is separate from profiling and validation. Use repeated measurements and an untouched holdout after selection.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/optimizer.html).

- **B:** Discovery lists registered components; it does not optimize candidates.
- **C:** Validation checks configuration, not objective-driven search.
- **D:** MCP serving exposes tools rather than searching configurations.

### Q6
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

An IT-support retriever is tested on five queries, each with exactly one correct knowledge-base article. The correct article appears at these ranks: query 1 at rank 1, query 2 at rank 3, query 3 not in the top 10, query 4 at rank 2, query 5 at rank 4. What is the MRR@10?

A. About 0.52
B. Exactly 0.60
C. About 0.42
D. About 0.33

#### Explanation
The reciprocal ranks are 1, 1/3, 0 (not retrieved within the cutoff), 1/2 and 1/4. Their sum is 2.083, and 2.083 / 5 ≈ 0.42.

- **A:** 0.52 is the mean over only the four queries that found the article (2.083 / 4). A miss must count as 0, not be dropped.
- **B:** 0.60 is hit rate@3 (3 of 5 queries have the article in the top 3), not MRR.
- **D:** 0.33 does not match any correct aggregation of these ranks.

### Q7
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A tax-advisory agent passes the top 5 retrieved passages to its LLM. For one query, 4 passages in the corpus are relevant, and the top 5 contain 2 of them, at ranks 1 and 4. Which statement is correct?

A. Recall@5 = 0.40 and precision@5 = 0.50, so fewer than half of the passages the model sees are useful
B. Recall@5 = 0.50 and precision@5 = 0.40, so the answer can use at most half of the relevant evidence
C. Recall@5 = 1.0, because a relevant passage appears at rank 1
D. Recall@5 cannot be computed unless the passages have graded relevance labels

#### Explanation
Recall@5 = relevant retrieved / all relevant = 2 / 4 = 0.50. Precision@5 = relevant retrieved / retrieved = 2 / 5 = 0.40. Because only the top 5 reach the model, half of the relevant evidence never enters the context, which caps how complete the answer can be.

- **A:** The two values are swapped.
- **C:** Getting a relevant passage at rank 1 gives hit@1 = 1 (and reciprocal rank 1), not recall 1.0. Recall counts coverage of all relevant items.
- **D:** Recall uses binary relevance. Graded labels are needed for nDCG, not for recall.

### Q8
- domain: D3
- subtopic: D3.5
- objective: 3.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A team evaluates a code-generation agent on one task by sampling n = 10 independent solutions. Unit tests pass for c = 3 of them. Using the unbiased pass@k estimator from the HumanEval paper, pass@k = 1 − C(n−c, k) / C(n, k), what is pass@3 for this task?

A. Exactly 0.30
B. About 0.66
C. Exactly 0.90
D. About 0.71

#### Explanation
C(7, 3) = 35 and C(10, 3) = 120, so pass@3 = 1 − 35/120 ≈ 0.708. The estimator gives the probability that at least one of 3 samples, drawn without replacement from the 10 generated, passes.

- **A:** 0.30 is the per-sample success rate c/n, which is pass@1.
- **B:** 1 − (0.7)³ ≈ 0.657 is the with-replacement approximation. It is biased for small n, which is why the paper introduced the combinatorial form.
- **C:** 3 × 0.30 adds per-sample probabilities as if the events were mutually exclusive.

### Q9
- domain: D3
- subtopic: D3.5
- objective: 3.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A platform team wants to screen candidate base models for general "LLM-as-agent" ability across very different interactive environments before building a specialised agent. It wants one suite that covers an operating-system shell, a SQL database, a knowledge graph and web-shopping tasks. Which benchmark matches this intent BEST?

A. AgentBench
B. SWE-bench Verified
C. GAIA
D. HumanEval

#### Explanation
AgentBench evaluates LLMs acting as agents across several distinct environments, including an OS shell, databases, knowledge graphs, games and web shopping or browsing. That breadth is exactly what a cross-environment screen needs.

- **B:** SWE-bench Verified measures resolving real GitHub issues in Python repositories. It covers one environment only.
- **C:** GAIA poses assistant-style questions that need reasoning, browsing and tool use, with short reference answers. It does not provide OS, SQL or knowledge-graph environments.
- **D:** HumanEval measures single-function code generation and involves no interactive environment.

### Q10
- domain: D3
- subtopic: D3.6
- objective: 3.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A CI runner can call a staging Toolkit API but cannot access its private retrieval database. It must evaluate the deployed workflow rather than reconstruct it locally. Which execution path fits?

A. Run nat run locally with the same YAML only
B. Scrape /v1/metrics instead of sending test cases
C. nat eval against the staging endpoint
D. Run list-model-profiles on the CI runner

#### Explanation
Toolkit supports endpoint-based evaluation. Confirm that the server exposes the workflow/evaluation capabilities needed by the chosen evaluators.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Local construction still requires access to private workflow dependencies.
- **B:** Serving metrics do not execute or grade the task suite.
- **D:** Profile discovery does not evaluate the deployed agent.

### Q11
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A team runs `nat eval` on a 5,000-entry dataset against a shared, overloaded LLM endpoint. After about 3,000 entries, requests start timing out. The toolkit prints a workflow-interrupted warning and saves the partial workflow output. The team wants to finish the remaining entries without re-running the ones that already have answers. What should it do?

A. Re-run `nat eval` with `--skip_workflow`, passing the partial output file as the dataset
B. Re-run `nat eval` with `--skip_completed_entries` and the partial output as the dataset
C. Re-run `nat eval` with `--reps=2`, so failed entries get a second attempt
D. Re-run `nat eval` with `--endpoint` pointing to the same overloaded service

#### Explanation
The NeMo Agent Toolkit evaluation docs describe this "pick up where you left off" case. Copy the saved `workflow_output.json` and pass it with `--dataset` and `--skip_completed_entries`. Entries that already have a generated answer are skipped, and only the missing ones run through the workflow before evaluation.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** `--skip_workflow` runs no workflow at all. The 2,000 entries without generated answers would never be produced.
- **C:** `--reps` repeats the whole evaluation. It would re-run all 5,000 entries, and each repetition would still hit the timeouts.
- **D:** `--endpoint` sends workflow execution to a remote `nat serve` deployment. It does not skip completed entries, and pointing it at the overloaded service fixes nothing.

### Q12
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A NeMo Agent Toolkit workflow calls a plain Python helper, `normalize_addresses()`, which is not registered as a toolkit function. The helper sometimes takes several seconds. The team wants its start, end, inputs and outputs to appear in the profiler data collected during `nat eval`, next to the LLM and tool events. What is the MOST direct approach?

A. Register the helper as a separate `nat serve` endpoint and evaluate it with `--endpoint`
B. Add the helper name to `workflow_output_step_filter` so that its calls are copied into `workflow_output.json`
C. Enable `concurrency_spike_analysis` in the profiler section so that slow functions are surfaced automatically
D. Decorate the helper with the profiler's `@track_function` decorator

#### Explanation
The profiler docs describe `@track_function` for exactly this case: it wraps any Python function (sync, async, generator or method) and emits span start, chunk and end events with serialised inputs and outputs into the intermediate-step stream that the profiler reads during `nat eval`.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Serving the helper as its own workflow separates it from the traces you want it to appear in, and adds network overhead.
- **B:** That filter selects which intermediate-step *types* (for example `LLM_END`, `TOOL_END`) go into the output file. It cannot instrument a function that emits no events.
- **C:** Concurrency-spike analysis reports on events that already exist. It does not instrument uninstrumented code.

### Q13
- domain: D3
- subtopic: D3.8
- objective: 3.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A retail company is deciding where fine-tuning (for example LoRA) is a sensible choice for its shopping assistant. Fine-tuning is a reasonable approach for each of the following needs EXCEPT one. Which one?

A. Making a small model reliably follow a house output format that prompting only achieves about 85% of the time, when 20,000 labelled examples exist
B. Teaching a consistent brand tone that reviewers can recognise but cannot fully describe in instructions
C. Keeping the assistant current on prices and stock levels that change several times a day
D. Cutting per-call prompt length by removing a long block of stable few-shot examples the model can learn from data

#### Explanation
Prices and stock change several times a day. Weights trained on them go stale immediately, and retraining that often is impractical. Volatile facts belong in retrieval or tool calls at runtime. Fine-tuning suits stable behaviour, format and style, not fast-changing knowledge.

- **A:** Reliable formatting learned from plenty of labelled examples is a classic PEFT use case.
- **B:** A style that is hard to specify but easy to demonstrate is well suited to supervised fine-tuning on approved examples.
- **D:** Replacing a long, stable few-shot prefix with learned behaviour is a legitimate cost and latency reason to fine-tune.

### Q14
- domain: D3
- subtopic: D3.8
- objective: 3.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A supported NeMo Customizer job produces a LoRA adapter. The team wants to test it with a NIM base model. What serving property must be checked first?

A. Exact base-model, adapter-format, and profile compatibility
B. Only whether the adapter filename ends in .json
C. Only whether Customizer training loss decreased
D. Whether the Toolkit router has three branches

#### Explanation
A customization artifact is not automatically deployable by every NIM. Confirm base checkpoint, format, and profile support before interpreting deployment evaluation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **B:** Filename extensions do not establish model compatibility.
- **C:** Training convergence does not establish a supported serving path.
- **D:** Router topology does not validate model artifacts.

### Q15
- domain: D3
- subtopic: D3.9
- objective: 3.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

One supported NIM base deployment must evaluate separate tenant LoRA adapters without repeatedly rebuilding the image. Which serving pattern fits?

A. Merge all tenant deltas into the base before every request
B. Supported multi-LoRA serving with explicit adapter selection
C. Put adapter IDs in the NIM readiness URL
D. Register adapters as Triton ensemble input tensors without a backend

#### Explanation
Multi-LoRA serving can share the base while selecting compatible adapters. Validate routing, isolation, and quality for each adapter rather than assuming shared weights imply equivalent behavior.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **A:** Merging defeats independent adapter selection and risks cross-tenant behavior.
- **C:** Health checks do not choose generation adapters.
- **D:** Tensor names alone do not implement adapter loading.

### Q16
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A Toolkit RAG evaluator needs separate weights for answer coverage and other rubric criteria. Which registered evaluator should the team investigate?

A. NIM /v1/models
B. Triton’s sequence batcher
C. NeMo Guardrails dialog routing alone
D. The tunable_rag_evaluator scoring configuration

#### Explanation
The tunable RAG evaluator provides configurable judge criteria and weighting. Calibrate the chosen rubric against reviewed cases and keep the grading model/version fixed for comparisons.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Model discovery does not define weighted RAG grading.
- **B:** Request scheduling does not grade answer coverage.
- **C:** Dialog routing is not the requested RAG evaluation rubric.

### Q17
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A Toolkit evaluation finished all workflow entries yesterday. Today only the judge rubric changes. Which mode avoids paying for the workflow again?

A. --skip_workflow with saved workflow outputs
B. nat run with a lower temperature
C. nat eval with --skip_completed_entries alone on scored rows
D. nat serve against a new NIM profile

#### Explanation
Skip-workflow evaluation reuses recorded outputs while executing evaluators. The saved records must include the fields required by the new evaluator.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **B:** This runs the workflow again.
- **C:** Skipping completed entries is not the request to rescore every saved output.
- **D:** Serving a workflow does not rescore its saved results.

### Q18
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A Toolkit profiler reports that repeated prompts share long prefixes. The team wants to reduce NIM prefill work without changing task logic. Which pair of tools and mechanisms fits?

A. Use Toolkit prefix analysis to modify model weights automatically
B. Enable an MCP server as the KV-cache store
C. Toolkit prefix analysis plus supported serving-cache reuse
D. Use the NIM model artifact cache as a per-user answer cache

#### Explanation
Toolkit identifies workflow patterns; the serving backend implements supported inference optimizations. Measure benefit under actual replica routing and prompt ordering.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Profiling observes opportunities; it is not training.
- **B:** MCP serving does not implement inference-cache reuse.
- **D:** Downloaded weights and inference state are different cache types.

### Q19
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A procurement agent passes 40 of the 50 cases in its evaluation set (80%). A manager wants to put "accuracy: 80%" in a launch memo. Using a normal-approximation 95% confidence interval, which statement is BEST?

A. The interval is about 78%–82%, so 80% is accurate to within two points
B. The interval is roughly 69%–91%, so the set is too small to state accuracy precisely
C. A confidence interval does not apply because the evaluation is deterministic at temperature 0
D. The interval is about 60%–100%, so the result is essentially uninformative

#### Explanation
The standard error is √(0.8 × 0.2 / 50) ≈ 0.057, and 1.96 × 0.057 ≈ 0.111. That gives about 80% ± 11 points, or roughly 69%–91%. A 50-case set supports "roughly 70–90%", not a point estimate to the nearest point. The memo should report the interval, or the set should grow.

- **A:** A ±2-point interval would need about 1,500 cases at this pass rate.
- **C:** The uncertainty comes from sampling 50 cases out of the space of real requests, not only from decoding randomness. Temperature 0 does not remove it.
- **D:** The interval is wide but not that wide. The calculation above gives about ±11 points.

### Q20
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: B, E

A bank is planning an online A/B test of two versions of its mortgage-advice agent. Customers often return over several days to continue the same application. The primary metric is completed applications. Which TWO design choices are MOST appropriate? (Choose two.)

A. Randomise each request independently, so every message has a 50% chance of reaching either version
B. Randomise at the customer (or application) level, so each customer sees one version throughout
C. Use completed applications as the only metric, because extra metrics raise the false-positive rate
D. Stop the test the first day the primary metric shows p < 0.05, to limit exposure to the weaker version
E. Define guardrail metrics in advance, such as escalation rate, complaint rate and p95 latency, that can block a launch even if the primary metric improves

#### Explanation
Multi-session journeys must stay in one arm, or the experience mixes both versions and the effect is diluted and hard to interpret. So randomise by customer or application. Guardrail metrics, fixed before the test, stop a version that raises completions while harming customers or service quality.

- **A:** Request-level randomisation mixes both versions within one application, which contaminates the comparison.
- **C:** Guardrail metrics are not extra hypothesis tests for "winning". They are safety constraints, and leaving them out is a design gap.
- **D:** Stopping at the first significant day ("peeking") inflates the false-positive rate. Use a fixed horizon or a proper sequential design.

### Q21
- domain: D3
- subtopic: D3.1
- objective: 3.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

An enterprise has four agent projects and limited evaluation budget. For which project is trajectory evaluation (checking the sequence of steps and tool calls) LEAST necessary, compared with final-output evaluation?

A. A payroll agent that can call `adjust_salary` and `issue_payment`, where duplicate or out-of-order calls cause financial loss even if the final summary is correct
B. A research agent whose token cost is 5× budget because it repeats searches, although its answers are usually right
C. A compliance agent that must call `check_sanctions_list` before `open_account`, where auditors require evidence the check happened
D. A read-only unit-conversion assistant with one deterministic calculator tool, where any path that produces the correct number is acceptable

#### Explanation
Trajectory evaluation earns its cost when the path matters: side effects, required ordering, auditability or efficiency. A read-only assistant with one deterministic tool, where any path is acceptable, is fully judged by its final output.

- **A:** Side-effecting calls can do damage even when the final answer looks right. Only the trajectory reveals duplicates and ordering errors.
- **B:** Wasted steps show up only in the trajectory (or in cost and step metrics). Final-answer accuracy hides them.
- **C:** A required ordering constraint plus an audit requirement makes the path itself the thing being evaluated.

### Q22
- domain: D3
- subtopic: D3.1
- objective: 3.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A pharmacy-refill agent is scored by a tool-call check that passes a case if every required reference call (for example `get_prescription` and `check_refills_left`) appears in the trajectory with correct arguments. The score is 97%. Traces show the agent often also calls `get_insurance_details` and `search_drug_interactions` when they are not needed. Some of those calls hit a paid third-party API, and one of them sometimes times out and aborts the run. Which TWO changes make the evaluation reflect these problems? (Choose two.)

A. Add tool-call precision (share of executed calls that were expected) alongside the current recall-style check, and report an F1 or both values
B. Raise the pass threshold from 97% to 99%, since a stricter recall-only gate will also penalise unnecessary calls
C. Replace the tool-call check with an answer-accuracy judge on the final message
D. Track per-run efficiency metrics, such as number of tool calls and cost, against a budget, and fail cases that exceed it
E. Add the extra tools to the reference trajectory, so the agent is no longer penalised for calling them

#### Explanation
The current check measures only recall of required calls, so extra calls cost nothing. Adding precision, the share of executed calls that were expected, penalises unnecessary calls directly. Step-count and cost budgets catch the same problem from the resource side and link it to the paid API and timeout risk.

- **B:** A recall-only metric cannot see extra calls, whatever the threshold.
- **C:** Final-answer judging ignores the trajectory completely, which removes the information you need.
- **E:** This declares the unwanted behaviour correct. It hides the problem instead of measuring it.

### Q23
- domain: D3
- subtopic: D3.1
- objective: 3.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit evaluation has reference tool trajectories and final answers. The team wants an LLM-based assessment of intermediate tool use, not just final-answer similarity. Which evaluator role fits?

A. Toolkit trajectory evaluation
B. The NIM readiness probe
C. A Triton performance run without labels
D. The embedding endpoint’s similarity score alone

#### Explanation
A trajectory evaluator uses intermediate workflow information. Pair it with deterministic checks for consequential tool effects; a judge score alone is insufficient.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **B:** Readiness does not grade a workflow trajectory.
- **C:** Serving throughput is not an agent decision-quality score.
- **D:** Semantic similarity does not inspect tool sequences.

### Q24
- domain: D3
- subtopic: D3.2
- objective: 3.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

Two Toolkit evaluators must use the same NIM judge deployment with different rubrics. Which configuration separates model connectivity from grading criteria?

A. Store each rubric in a NIM GPU profile
B. Use the NIM liveness response as the score
C. Separate evaluator rubrics referencing one named judge LLM
D. Set the vector database’s distance function to the rubric name

#### Explanation
Toolkit separates LLM provider definitions from evaluators. The shared endpoint is a dependency; each evaluator owns its scoring prompt and criteria.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Serving profiles describe execution compatibility, not grading objectives.
- **B:** Liveness is not task evaluation.
- **D:** Vector search settings do not configure an LLM judge.

### Q25
- domain: D3
- subtopic: D3.2
- objective: 3.3
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A support agent has many thumbs-down ratings but no reason labels. The team must distinguish wrong retrieval from wrong tool execution and test improvements. Which feedback design is most useful?

A. Optimize directly for the raw thumbs-down count without inspecting cases
B. Collect a short error category and optional correction linked to the run, review a representative sample, and create held-out regression cases
C. Treat every negative rating as proof the generator needs fine-tuning
D. Ask only satisfied users for more detailed feedback to reduce annotation cost

#### Explanation
Structured feedback tied to execution evidence supports diagnosis and targeted improvement. Reviewed representative cases and an untouched evaluation split reduce selection bias and overfitting.

- **A:** A raw aggregate does not identify the failing subsystem or sampling bias.
- **C:** User dissatisfaction can arise from retrieval, tools, UX, or policy rather than model weights.
- **D:** Selecting only satisfied users removes important failure evidence.

### Q26
- domain: D3
- subtopic: D3.2
- objective: 3.2
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C, E

A legal-services firm will use an LLM judge as a release gate for its contract-review agent. The gate must be defensible to the firm's quality committee. Which THREE practices BEST support that? (Choose three.)

A. Measure judge–human agreement (for example Cohen's kappa) on a stratified, lawyer-labelled sample before using the gate, and repeat it when the judge model or prompt changes
B. Use the same model as agent and judge, so the judge shares the agent's legal knowledge and style
C. Freeze and version the judge model, prompt, rubric and decoding settings together with each evaluation result
D. Tell the judge which answer came from the new release, so it can focus its scrutiny on the changes
E. In pairwise comparisons, evaluate both orderings and count only consistent preferences

#### Explanation
A defensible gate needs evidence that the judge agrees with experts (A), reproducibility of the grading setup over time (C), and control of known judge biases such as position bias (E).

- **B:** Using the same model introduces self-preference bias: judges tend to favour outputs in their own style.
- **D:** Revealing which answer is new invites confirmation bias. Judging should be blind to the source.

### Q27
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Evaluator deployment must test the retrieval stage independently of answer generation. Which input pairing makes that possible?

A. Only final generated answers against the NIM health endpoint
B. GPU telemetry against model parameter counts
C. Only a toxicity classifier on generated text
D. Queries, reference relevance labels, and retriever outputs

#### Explanation
NeMo Evaluator distinguishes retriever and RAG evaluations. Retrieval evaluation needs the ranked document output and reference relevance; generation adds separate quality dimensions.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **A:** Neither supplies the retrieved ranking and relevance labels.
- **B:** These measure resources, not retrieval relevance.
- **C:** Safety classification cannot establish document retrieval quality.

### Q28
- domain: D3
- subtopic: D3.3
- objective: 3.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C

An energy trader's market-rules assistant is evaluated with faithfulness (claims supported by the retrieved context) and answer accuracy (agreement with a reference answer). Which TWO statements about these metrics are correct? (Choose two.)

A. An answer that is factually correct from the model's own knowledge but absent from the retrieved context still scores high on faithfulness
B. An answer can be fully faithful yet wrong, if the retrieved context itself is outdated or wrong
C. Faithfulness is typically computed by splitting the answer into claims and checking each claim against the retrieved context
D. Faithfulness needs a human-written reference answer for each question, so it cannot run on unlabelled production traffic
E. High answer accuracy guarantees high faithfulness, because a correct answer must have come from the context

#### Explanation
Faithfulness measures support by the context, not truth in the world. A faithful answer built on a stale rule is still wrong (B). The usual implementation breaks the response into atomic claims and checks each one against the retrieved chunks (C).

- **A:** Claims not found in the context are unsupported and lower faithfulness, however true they are.
- **D:** Faithfulness is reference-free. It needs the question, the context and the answer, so it can run on production traffic.
- **E:** A correct answer can come from the model's parametric knowledge while the context lacks it, so answer accuracy is high and faithfulness low.

### Q29
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A B2B parts catalogue labels search results with graded relevance: 3 = exact part, 2 = compatible substitute, 1 = related accessory, 0 = irrelevant. For one query, the system's top 3 results have relevances [1, 3, 2]. The best possible top 3 is [3, 2, 1]. Using DCG@3 = Σ rel_i / log2(i + 1), what is nDCG@3?

A. 1.00, because the same three items appear in both lists
B. 0.67, because only one of the three positions matches the ideal order
C. About 0.82
D. About 0.61

#### Explanation
DCG = 1/log2(2) + 3/log2(3) + 2/log2(4) = 1 + 1.893 + 1.0 = 3.893. The ideal DCG = 3/1 + 2/1.585 + 1/2 = 3 + 1.262 + 0.5 = 4.762. nDCG = 3.893 / 4.762 ≈ 0.82. Placing the exact part second instead of first costs about 18% of the achievable gain, which is the kind of graded, position-sensitive signal nDCG exists to capture.

- **A:** nDCG depends on order, not just on which items appear. The ideal order scores higher.
- **B:** nDCG is not a count of matching positions. That is a different, ad-hoc measure.
- **D:** About 0.61 comes from a miscalculated discount, not from the stated formula.

### Q30
- domain: D3
- subtopic: D3.4
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A legal-research team built relevance labels two years ago by having lawyers judge the top 20 results from its old BM25 retriever. Unjudged documents are counted as irrelevant. A new dense retriever scores lower recall@20 than BM25 on these labels. However, when lawyers spot-check it, many of its top results are relevant documents that were never judged. What should the team do BEFORE deciding between retrievers?

A. Judge the previously unjudged documents in both systems' top 20 (pooling), then recompute metrics on the extended labels
B. Keep the current labels, because recall@20 was computed correctly on them and the new retriever is therefore worse
C. Switch from recall@20 to MRR, which does not require complete relevance labels
D. Use the dense retriever's top 20 as the new ground truth, since spot checks show it finds relevant documents

#### Explanation
The labels are biased toward BM25: only documents BM25 surfaced were ever judged. A system that finds different relevant documents is penalised because unjudged documents count as irrelevant. Pooling, which judges the union of both systems' top results, removes that bias so the comparison is fair.

- **B:** The metric is arithmetically correct but measured on biased labels, so it cannot support the conclusion.
- **C:** MRR also treats unjudged documents as irrelevant, so it inherits the same bias.
- **D:** Using one system's output as ground truth makes the evaluation circular and biased the other way.

### Q31
- domain: D3
- subtopic: D3.5
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A software vendor selects a model for its internal code-fix agent because the model posts a high SWE-bench Verified score. On a pilot with 60 bug tickets from the vendor's private monorepo, whose build system and frameworks do not appear in public repositories, the agent resolves far fewer issues than the public score suggests. The public issues predate the model's training cutoff. What is the BEST next step?

A. Report the public score to stakeholders, since SWE-bench Verified has been validated by human annotators
B. Build a private held-out set of internal tickets with test-based checks and select on it
C. Switch to a model with a higher HumanEval score, because HumanEval measures coding more directly
D. Increase the number of attempts per ticket until the pilot matches the public score

#### Explanation
Two factors separate public and private results: possible contamination (the public issues predate the training cutoff) and distribution shift (a private build system and frameworks). Only a private, held-out set that mirrors the real work, with test-based verification, predicts how the agent will perform on the vendor's code.

- **A:** Human validation ensures the tasks are well posed. It does not remove contamination or make the tasks representative of this monorepo.
- **C:** HumanEval covers self-contained functions and is even further from repository-level bug fixing.
- **D:** More attempts only help when a reliable verifier picks the successful one, and matching a target score by retrying says nothing about single-run reliability.

### Q32
- domain: D3
- subtopic: D3.5
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A data-engineering agent generates transformation scripts. In deployment, each request allows up to 5 attempts in a sandbox. Every attempt is automatically checked against a comprehensive hidden test suite, and only a passing script is ever returned to the user. The team must report the metric that best predicts how often users get a working script. Which metric is MOST appropriate?

A. pass^5, because production requires consistent behaviour across attempts
B. pass@1, because users only ever see one script
C. pass@5, because a reliable verifier selects any passing attempt out of 5
D. Mean test pass rate across all attempts, because it reflects partial correctness

#### Explanation
When a trustworthy automatic verifier filters attempts, a user gets a working script if any of the 5 attempts passes. That is exactly what pass@5 measures. pass^k is the right lens when every run is exposed to the user and consistency matters, which is not the case here.

- **A:** pass^5 requires all 5 attempts to succeed. That would understate delivered success, because failed attempts are never shown to users.
- **B:** Users see one script, but it is the first one to pass. pass@1 would understate success.
- **D:** Partial test pass rates do not predict whether a working script is delivered, since the verifier returns only full passes.

### Q33
- domain: D3
- subtopic: D3.6
- objective: 3.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A fintech team's CI gate runs its KYC agent once over 200 golden cases and fails the build if the pass rate drops below 90%. With no code changes at all, the pass rate varies between 87% and 93% across runs, so builds fail at random and developers have started re-running CI until it goes green. What is the BEST fix?

A. Lower the threshold to 85% so that the gate never fails because of noise
B. Set temperature to 0 and treat the gate as exact, because deterministic decoding removes all run-to-run variance in agent outputs
C. Remove the cases that flip between runs, because unstable cases make the metric noisy
D. Run several reps per case, gate on the mean with a noise-based tolerance, and keep must-pass cases for critical behaviour

#### Explanation
The gate is flaky because a single run sits inside the noise band. Repetitions (for example `nat eval --reps`) estimate the mean and its variance. A threshold set from that measured noise separates real regressions from chance, and hard must-pass cases protect critical behaviour regardless of the averages.

- **A:** A lower threshold stops false alarms but also lets real 5-point regressions through.
- **B:** Temperature 0 reduces variance but does not guarantee identical outputs (batching, hardware and tool responses all vary), and it hides variance users will still see.
- **C:** Flipping cases are often the borderline behaviours most worth tracking. Removing them makes the suite blind exactly where the agent is fragile.

### Q34
- domain: D3
- subtopic: D3.6
- objective: 3.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A telecom support agent's regression suite has grown to 1,400 cases over 18 months. The team wants it to keep catching real regressions as prompts, models and tools change. Which TWO practices help MOST? (Choose two.)

A. Relabel expected answers with the current production model's outputs every month, so that the labels stay consistent with the system
B. Turn each confirmed production failure into a test case tagged with its root cause, after human review of the expected behaviour
C. Delete cases that every release has passed for six months, because they no longer add information
D. Keep the suite fully private to the evaluation team so developers cannot see any failing examples
E. Version the dataset and record which dataset version, prompt, model and tool versions produced every score

#### Explanation
Production failures are the most valuable regression cases, and a root-cause tag lets you report by failure category (B). Versioning the data together with the full system configuration makes scores comparable and lets you trace a change in score to its cause (E).

- **A:** Using the model's own outputs as labels is circular. It makes current behaviour the definition of correct and bakes in its errors.
- **C:** Cases that always pass are exactly what catches a silent regression. Keep them, perhaps in a cheaper tier.
- **D:** A held-out test split is good practice, but hiding all failures from developers prevents them from diagnosing regressions. Separate dev and test splits instead.

### Q35
- domain: D3
- subtopic: D3.6
- objective: 3.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

To build a golden set quickly, a manufacturer had an LLM read each maintenance manual and write question–answer pairs from single paragraphs. Its agent scores 95% on this set, but technicians report frequent failures on real questions, which are terse, use shop-floor slang and often need facts from two manuals. Which TWO changes BEST make the golden set predictive? (Choose two.)

A. Add questions sampled from real technician queries (anonymised), with answers verified by experienced technicians
B. Have the same LLM generate five times as many questions from the same paragraphs
C. Raise the pass threshold on the synthetic set to 98%
D. Add multi-hop cases that need information from more than one manual and slices for slang and terse phrasing, and report scores per slice
E. Replace the reference answers with the agent's own current answers where technicians did not complain

#### Explanation
Paragraph-level synthetic questions share vocabulary with their source text and need only single-hop retrieval, so they are easier than real traffic. Real queries with expert-verified answers (A), plus targeted multi-hop and phrasing slices reported separately (D), close the distribution gap.

- **B:** More of the same synthetic distribution tightens confidence around the wrong number.
- **C:** A stricter threshold on an unrepresentative set does not make it more predictive.
- **E:** "No complaint" is not verification, and using the agent's own outputs as labels is circular.

### Q36
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NeMo Agent Toolkit RAG workflow answers questions about grant eligibility. The team's dataset holds a *description* of what a good answer must contain rather than one exact answer, for example "must state the income cap and the residency rule". Reviewers want completeness weighted more than wording, and they need to edit the judge's instructions. The built-in `ragas` metrics they tried do not let them change the judge prompt. Which evaluator should they configure?

A. `tunable_rag_evaluator`, with a custom `judge_llm_prompt` and `default_score_weights` favouring coverage
B. `trajectory`, because it lets the judge see the retrieved documents
C. `ragas` with `metric: AnswerAccuracy` and a larger `max_tokens` on the judge LLM
D. A profiler configuration with `compute_llm_metrics: true`, which reports answer-quality metrics

#### Explanation
The toolkit's tunable RAG evaluator is designed for this case. It scores against an expected-answer description, takes a configurable judge prompt, and its default scoring combines coverage, correctness and relevance. Those three are weighted equally unless you set `default_score_weights`, so coverage can be weighted highest. The docs note that the prompts of the Ragas NV metrics are not configurable and point to this evaluator or a custom one instead.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **B:** The trajectory evaluator judges the sequence of intermediate steps and tool use, not answer completeness against a description.
- **C:** More judge tokens does not make the Ragas prompt editable or add coverage weighting. The docs recommend very few output tokens for these metrics.
- **D:** `compute_llm_metrics` computes performance metrics such as latency and throughput, not answer quality.

### Q37
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

After adding a `trajectory` evaluator to its `nat eval` configuration, a team's nightly run on 2,000 entries starts failing with HTTP 429 (Too Many Requests) from the shared judge-LLM endpoint. The endpoint's rate limit cannot be raised this quarter. The run has a six-hour window and currently finishes in under two hours when it succeeds. What is the BEST change?

A. Remove the trajectory evaluator and rely on answer accuracy until the rate limit can be raised
B. Lower `eval.general.max_concurrency` (for example with `--override`) so fewer entries are processed in parallel
C. Run the evaluation with `--reps=3`, so that entries failing with 429 succeed on a later repetition
D. Switch to `--skip_workflow`, which removes the judge calls made by the trajectory evaluator

#### Explanation
The trajectory evaluator makes judge calls for each entry, and entries run in parallel (default concurrency 8). The toolkit docs recommend reducing `max_concurrency` when rate limiting appears. The run has enough time headroom (under 2 hours in a 6-hour window) to absorb the slower pace.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Dropping the evaluator loses the trajectory signal when a simple throttle solves the problem within the time budget.
- **C:** Repetitions multiply the load on the rate-limited endpoint and make 429s more frequent.
- **D:** `--skip_workflow` skips running the *agent*. The evaluators, including the trajectory judge, still make their calls.

### Q38
- domain: D3
- subtopic: D3.7
- objective: 3.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team is enabling the NeMo Agent Toolkit profiler through the `profiler` section of its `nat eval` configuration and briefs stakeholders on what it will produce. Which of the following is NOT a capability of the profiler?

A. Forecasting expected workflow runtime and inter-query token uniqueness from the collected runs
B. Identifying frequently repeated prompt prefixes that could be pre-populated in a KV cache
C. Automatically rewriting the workflow's prompts to cut tokens and saving the best one to the config
D. Reporting latency and throughput confidence intervals and flagging spikes in concurrent function calls

#### Explanation
The profiler measures and forecasts. It produces token-uniqueness and runtime forecasts, prompt-prefix analysis, bottleneck and concurrency-spike analysis, and latency/throughput statistics in `inference_optimization.json`. It does not change prompts. Searching over prompts and parameters is the job of the separate optimizer (`nat optimize`), which writes its results to an output directory rather than silently editing the workflow.

NVIDIA implementation reference: [Toolkit profiling](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** `workflow_runtime_forecast` and `token_uniqueness_forecast` are documented profiler options.
- **B:** `prompt_caching_prefixes` finds common prefixes for KV-cache reuse.
- **D:** The profiler reports 90/95/99% confidence intervals for latency and throughput, and `concurrency_spike_analysis` flags spikes above a threshold.

### Q39
- domain: D3
- subtopic: D3.8
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A full fine-tuning job creates a complete checkpoint rather than a LoRA delta. An engineer places it in a NIM PEFT adapter directory. Which correction is appropriate?

A. Rename the full checkpoint to a tenant adapter name
B. Lower LoRA rank in the serving request
C. Change only the Toolkit evaluator prompt
D. A compatible full-checkpoint deployment

#### Explanation
Full weights and PEFT adapters have different loading contracts. The resulting checkpoint still needs a supported NIM/model configuration.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/peft.html).

- **A:** Renaming does not change its artifact format.
- **B:** A full checkpoint is not converted into a low-rank delta by a request.
- **C:** Evaluation prompts do not repair model loading.

### Q40
- domain: D3
- subtopic: D3.8
- objective: 3.4
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A luxury retailer's product-description agent must write in a distinctive house voice. The brand team has 6,000 approved descriptions but cannot write down rules for the voice beyond "you know it when you see it". With the best prompt and 10 examples, blind reviewers accept 58% of drafts. The voice guide has not changed in four years, and descriptions are generated in large batches overnight. Which approach is MOST appropriate?

A. Supervised fine-tuning (for example LoRA) on the approved descriptions, measured against a held-out set with blind brand review
B. Add more adjectives and tone instructions to the system prompt until acceptance improves
C. Retrieve the 10 most similar approved descriptions for each product and use them as examples
D. Apply DPO immediately, using the approved descriptions as both chosen and rejected responses

#### Explanation
The target is a stable, hard-to-describe style with thousands of examples. That is exactly what supervised fine-tuning learns well, and prompting has already hit its limit at 58%. Overnight batch generation removes any latency concern, and the stable guide means the adapter will not go stale quickly.

- **B:** The voice cannot be put into words, so more instructions are unlikely to capture it. Prompting has already plateaued.
- **C:** Dynamic examples help coverage, but a style problem with 6,000 samples is better learned than imitated from 10 examples in the prompt.
- **D:** DPO needs contrasting preferred and dispreferred responses. Using the same text as both carries no preference signal.

### Q41
- domain: D3
- subtopic: D3.9
- objective: 3.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C, E

A team is planning parameter-efficient fine-tuning of a 70B model for structured-data extraction. Which THREE statements about LoRA and QLoRA are accurate? (Choose three.)

A. QLoRA trains the adapters in 4-bit precision, which is why it needs so little memory
B. QLoRA keeps the frozen base weights in a 4-bit format (NF4) and back-propagates through them into higher-precision LoRA adapters
C. Applying LoRA to all linear layers, including the MLP projections, rather than only query and value, often recovers quality closer to full fine-tuning
D. A LoRA adapter can be served on any base model with the same hidden size, even one from a different model family
E. Because the base weights stay frozen, LoRA usually forgets less than full fine-tuning, but forgetting still needs to be measured on general and tool-use regression sets

#### Explanation
QLoRA quantises the frozen base to 4-bit NF4 and trains LoRA adapters in higher precision, back-propagating through the quantised weights (B). The QLoRA work found that adapting all linear layers was needed to match 16-bit fine-tuning quality (C). Freezing the base limits, but does not remove, forgetting, so regression evaluation is still required (E).

- **A:** The adapters are trained in higher precision (for example BF16). Only the frozen base is 4-bit.
- **D:** An adapter is tied to the exact base weights it was trained against. Matching dimensions do not make it compatible with a different model.

### Q42
- domain: D3
- subtopic: D3.9
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A SaaS company trains a separate LoRA adapter for each of 40 enterprise tenants on the same base model with NeMo Customizer. Traffic per tenant is small and bursty, and GPU budget allows only a few base-model replicas. Which output and serving strategy fits BEST?

A. Produce merged full-weight models (for example the `lora_merged` fine-tuning type) and deploy one model per tenant
B. Keep adapters unmerged and serve them on shared base deployments with per-request adapter loading (multi-LoRA)
C. Retrain a single all-tenant adapter on the union of the data, and route each request to its tenant through the system prompt
D. Run full-parameter fine-tuning per tenant for the best quality, then quantise each model to fit the GPUs

#### Explanation
Unmerged adapters are small and can share one base model in memory, so a few base replicas serve all 40 tenants and each request picks its tenant's adapter. That matches low, bursty traffic per tenant and a tight GPU budget.

NVIDIA implementation reference: [Toolkit evaluation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Merging removes adapter-switching overhead, but 40 full-size models would need far more GPU memory than a few shared replicas.
- **C:** One adapter blurs tenant-specific behaviour and can leak one tenant's patterns into another's responses. A system prompt does not isolate the learned weights.
- **D:** 40 full fine-tunes means 40 full models to train, store and serve, and quantising them does not solve the replica count problem.

### Q43
- domain: D3
- subtopic: D3.10
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

After a DPO run in NeMo Customizer on 20,000 preference pairs, a support model wins 71% of pairwise comparisons against the SFT baseline on the preference dimension. However, it now produces repetitive phrasing, occasionally malformed tool calls and worse scores on a general-capability regression set. Reward-hacking tools were not involved; the training data looks clean. Which adjustment is MOST likely to keep the preference gain while limiting the drift?

A. Lower `ref_policy_kl_penalty`, so the policy can move further toward the preferred responses
B. Train for more epochs, so the model settles on the preferred style and stops producing malformed outputs
C. Increase `ref_policy_kl_penalty`, keeping the policy closer to the reference model, and re-check the regression set
D. Remove the rejected responses and retrain with SFT on the chosen responses only

#### Explanation
The KL penalty (β in DPO terms) controls how far the trained policy may move from the reference model. The symptoms are drift, degraded formatting and lost general ability, which point to too much movement. A stronger penalty keeps the policy nearer the SFT reference. Validate on the regression set and the preference win rate together.

NVIDIA implementation reference: [Toolkit evaluation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** A weaker penalty allows even more divergence and would make the drift worse.
- **B:** More epochs on the same objective usually increases over-optimisation and drift.
- **D:** SFT on chosen responses only gives up the preference contrast and does not directly address drift.

### Q44
- domain: D3
- subtopic: D3.10
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A team has chosen and rejected responses and wants to customize a supported model without operating a separate learned reward model. Which NeMo customization approach is relevant?

A. Direct Preference Optimization
B. NIM guided_choice applied to every training row
C. Triton dynamic batching of the preference files
D. A retrieval rail over the preferences

#### Explanation
DPO uses preference pairs to optimize a policy relative to a reference. Confirm the supported model and recipe, then evaluate held-out quality and safety.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/finetuning/dpo_with_nemo_customizer.html).

- **B:** Guided output selection is inference control, not preference optimization.
- **C:** Batching does not define a training objective.
- **D:** A rail screens content; it does not update model parameters.

### Q45
- domain: D3
- subtopic: D3.10
- objective: 3.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, D

A bank's advice assistant was DPO-trained on 15,000 preference pairs collected from reviewers. It now writes answers roughly twice as long as before with little extra content, and pairwise judge win rates rose sharply. An audit finds the chosen response was the longer of the two in 82% of pairs. Which TWO actions BEST address the problem? (Choose two.)

A. Train for more epochs, so the model learns the content preferences behind the length correlation
B. Keep the data and simply add "be concise" to the system prompt at inference time
C. Rebalance or filter the preference pairs so that length no longer predicts which response is chosen, and re-train
D. Evaluate with length-controlled comparisons and a human-calibrated rubric that penalises padding, rather than raw judge win rate
E. Switch the reward signal to judge win rate against the old model, so that training reflects the evaluation metric directly

#### Explanation
The preference data carries a length shortcut, and DPO learned it. Removing the length correlation from the pairs fixes the training signal (C). Length-controlled, human-calibrated evaluation stops a verbosity-biased judge from reporting the change as a win (D).

- **A:** More epochs strengthens whatever the data rewards, including the length shortcut.
- **B:** A prompt instruction fights the trained preference and usually works only partly. The biased signal remains.
- **E:** Raw judge win rate has verbosity bias, so optimising against it reinforces the same shortcut.

### Q46
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

An optimization report recommends fewer redundant tool calls, but the operator changes only TensorRT-LLM batching. Why can the report’s main opportunity remain unresolved?

A. TensorRT-LLM always chooses the agent’s tools
B. NeMo Agent Toolkit cannot observe model calls
C. Dynamic batching removes repeated API side effects
D. Tool count belongs to orchestration, not inference batching

#### Explanation
Separate workflow optimization from inference optimization. Improve the component responsible for redundant calls, then measure the full task.

NVIDIA implementation reference: [Official component documentation](https://nvidia.github.io/TensorRT-LLM/).

- **A:** The inference runtime does not own external tool policy.
- **B:** Toolkit can profile model and function execution.
- **C:** Serving batches cannot deduplicate business operations.

### Q47
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NeMo Agent Toolkit workflow's LLM `temperature`, `max_tokens` and its system prompt all need tuning. The team cares about answer correctness (from an existing evaluator) and wants to penalise latency with a smaller weight. Scores vary noticeably between identical runs. Which approach fits BEST?

A. Run `nat eval --reps=5` by hand on a grid of 60 configurations and compare the summary tables in a spreadsheet
B. `nat optimize` with correctness maximised, latency minimised at lower weight, prompt optimisation on and `reps_per_param_set` > 1
C. Use `nat finetune` to learn the best temperature and prompt through reinforcement learning on collected trajectories
D. Enable `workflow_runtime_forecast` in the profiler, which then recommends the temperature and `max_tokens` values that minimise runtime

#### Explanation
The toolkit optimizer searches numeric parameters with Optuna and evolves prompts with a genetic algorithm. It combines several `eval_metrics`, each with a `direction` and `weight`, and repeats each parameter set `reps_per_param_set` times to smooth out noisy scores. This matches the requirements.

NVIDIA implementation reference: [Toolkit evaluation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Manual grids across 60 configs are slow and error-prone, and they cannot evolve prompt text or combine weighted objectives automatically.
- **C:** `nat finetune` updates model weights from trajectories. It does not search sampling parameters or prompts.
- **D:** The runtime forecast predicts runtime. It does not recommend parameter values or consider correctness.

### Q48
- domain: D3
- subtopic: D3.11
- objective: 3.4
- type: single
- difficulty: hard
- focus: foundation
- answer: C

The profiler shows that a typical request to an order-status agent takes 10 s end to end: 3 s of LLM generation across all steps, 6 s for three *independent* back-end lookups that currently run one after another (about 2 s each), and 1 s of other overhead. Requests arrive at low concurrency. Which change would reduce this request's end-to-end latency the LEAST?

A. Execute the three independent lookups in parallel
B. Cache lookup results for repeat queries within a short TTL, where logs show a 60% hit rate
C. Increase the inference server's maximum batch size to raise aggregate throughput
D. Move the LLM steps to a model variant that generates tokens twice as fast at equal quality

#### Explanation
At low concurrency there is little to batch, and batch size affects aggregate throughput, not the latency of one request (larger batches can even add per-request latency). The other options attack actual components of the 10 s: parallel lookups save about 4 s, caching saves about 3.6 s on average (0.6 × 6 s), and a 2× faster LLM saves about 1.5 s.

- **A:** Parallel lookups cut the 6 s block to about 2 s, the largest saving.
- **B:** At a 60% hit rate, caching removes about 3.6 s on average.
- **D:** Halving the 3 s of generation saves about 1.5 s. That is smaller than A or B, but still a real reduction.

### Q49
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NIM image upgrade changes the selected backend/profile. Which recorded deployment information is needed to reproduce an evaluation beyond the public model alias?

A. Actual image/model/profile and evaluation identities
B. Only NIM_SERVED_MODEL_NAME
C. Only the application’s route URL
D. Only the number of GPU nodes

#### Explanation
NIM aliases are useful client contracts but insufficient provenance. Pin and record the actual serving artifacts alongside workflow and dataset versions.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **B:** A stable alias can refer to different deployed artifacts.
- **C:** The same URL can serve a different release.
- **D:** Node count does not identify the executed model/configuration.

### Q50
- domain: D3
- subtopic: D3.12
- objective: 3.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A team's offline evaluation has 150 tasks. The current agent succeeds on about 80%. The team wants to detect a true improvement to 85% with 80% power at two-sided α = 0.05, comparing two independent groups of tasks. Using the standard two-proportion sample-size formula, roughly how many tasks per arm are needed, and what follows?

A. About 150 per arm, so the current set is sufficient if runs use temperature 0
B. About 100 per arm, since a 5-point difference is large relative to 80%
C. About 300 per arm, so doubling the set would be enough
D. About 900 per arm: the set is underpowered; grow it or use a paired design on the same tasks

#### Explanation
n ≈ (1.96 + 0.84)² × (0.80 × 0.20 + 0.85 × 0.15) / 0.05² = 7.84 × 0.2875 / 0.0025 ≈ 900 per arm. With 150 tasks, most real 5-point gains would go undetected. Growing the set helps, and running both versions on the same tasks with a paired analysis usually needs far fewer tasks, because task-level difficulty cancels out.

- **A:** Temperature 0 does not remove the sampling uncertainty that comes from which tasks are in the set.
- **B:** About 100 per arm is far too few. A 5-point gap at an 80% baseline is small relative to the binomial variance.
- **C:** About 300 per arm is still roughly a third of the required size.

