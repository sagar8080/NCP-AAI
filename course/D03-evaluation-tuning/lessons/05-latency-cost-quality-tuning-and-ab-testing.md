---
id: D03-L05
title: "Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets"
subtopics: [D3.11, D3.12]
minutes: 40
---
# Latency/Cost/Quality Tuning, A/B Tests and Significance on Small Eval Sets

> After this lesson you can tune an agent's inference knobs (temperature, max tokens, model size, reasoning budget, step limits) against a quality/latency/cost frontier, use `nat optimize` to search that space, and decide whether a measured difference — offline on 50 items or online in an A/B test — is real.

## Scope and prerequisites

**Prerequisites:** Evaluation slices, uncertainty and inference budgets. Preparatory readings: [D03-L02 · LLM-as-a-Judge, RAG Metrics and Retrieval Metrics](02-llm-judges-rag-and-retrieval-metrics.md); [D03-L03 · Golden Sets, Regression Suites in CI, and nat eval + Profiler](03-eval-suites-ci-and-nat-profiler.md).

**Official study-guide objective references:** 2.6, 3.2, 3.4, 3.5. **Local course tags:** D3.11, D3.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The knobs and what they trade
2. Cost and latency models for an agent
3. The frontier, not a single score
4. Statistics for small offline eval sets
5. Online A/B testing for agents

## Problem and design context

Every agent ships with a budget: a p95 latency SLO, a cost per task, a quality bar. The knobs that move one of them move the others: a reasoning mode improves hard multi-step tasks and multiplies tokens; a smaller model halves latency and loses on edge cases; `max_tokens` caps cost and can truncate a tool call mid-JSON. Then, when you have a candidate, you need to know if it is actually better. Agent eval sets are small (tens to hundreds of items) and agents are stochastic, so naive comparisons of two averages are mostly noise. The exam asks both halves: which knob fixes the stated constraint, and which statistical procedure supports the decision.

## The knobs and what they trade

| Knob | Quality effect | Latency effect | Cost effect | Agent-specific gotchas |
|---|---|---|---|---|
| **temperature / top_p** | higher → more diverse, less consistent; lower → deterministic, can get stuck repeating a failing action | none directly | none directly | tool calling, extraction and judges: 0 or low. Self-consistency / best-of-n needs > 0 to produce different candidates. Higher temperature lowers pass^k |
| **max_tokens** | too low truncates answers, JSON and tool arguments; reasoning models need room for thinking tokens | caps worst-case generation time | caps worst-case completion cost | set per step: a router needs ~10 tokens, a planner hundreds; always detect `finish_reason == "length"` |
| **model size / family** | larger → better planning, recovery, long-context use | larger → higher TTFT and inter-token latency | larger → higher $/token or more GPUs | route per step: small model for classification/extraction, large for planning/synthesis (cascade on low confidence) |
| **reasoning on/off, thinking budget** | helps multi-step math, planning, code; little gain on lookups | many extra tokens before the answer | proportional to thinking tokens | enable for planner/verification steps only; turn off for routing and formatting steps |
| **prompt length** (system prompt, few-shot, retrieved context) | more context can help or distract | TTFT grows with prompt tokens | prompt tokens billed every step | the system prompt is repeated at every agent step — compact it, or rely on prefix caching |
| **max iterations / step budget** | too low stops before success; too high lets loops run | bounds worst case | bounds worst case | measure the steps-per-task distribution first; set the cap above p95 of successful runs |
| **retrieval depth k, reranker** | more recall, more noise | retrieval + longer prompt | more prompt tokens | tune k with recall@k and faithfulness together |
| **parallel tool calls** | none | removes sequential waits | none | only for independent calls |

## Cost and latency models for an agent

```text
cost/task    = Σ_steps ( prompt_tokens_s × price_in + completion_tokens_s × price_out ) + tool costs
latency/task = Σ_(critical path) ( queue + TTFT_s + completion_tokens_s × ITL_s + tool_latency_s )
```

Because the prompt grows with each observation, prompt tokens usually dominate multi-step agents: 8 steps × 6k prompt tokens is 48k input tokens for one answer. Reducing the number of steps (better tool descriptions, plan-then-execute, parallel calls) often beats switching models.

## The frontier, not a single score

```text
 quality ▲
         │                  ● large + reasoning        points on the upper-left envelope are
         │            ●  large, no reasoning            Pareto-optimal: nothing else is both
         │      ● router: small→large on low confidence  better AND cheaper
         │   ● small + few-shot
         │ ● small
         └──────────────────────────────────────────► cost or p95 latency
```

Choose the cheapest configuration that meets the quality bar with confidence, subject to the latency SLO — not the highest score. Multi-objective search produces this frontier; the business constraint picks the point.

## Statistics for small offline eval sets

- **Report intervals, not points.** A pass rate of 0.80 on 50 items has a 95% interval of roughly ±0.11. Bootstrap (resample items) or a Wilson interval for proportions.
- **Pair the comparison.** Run baseline and candidate on the *same* items and analyse per-item differences. Item difficulty varies far more than the systems do; pairing removes it. For binary outcomes use **McNemar's test** — only items where the two disagree (discordant pairs) carry information. For continuous scores, bootstrap the mean paired difference or use a paired permutation / sign test.
- **Repeat runs.** With stochastic agents, average several runs per item (`nat eval --reps`) before comparing; otherwise sampling noise inside each item adds to the variance.
- **Decide the margin and sample size before looking.** Non-inferiority ("no worse than 3 points") is the usual question for a cheaper/faster candidate; superiority for a quality change. Power: detecting a 5-point change on a 70% pass rate needs hundreds of paired items unless the systems' errors are strongly correlated — which pairing exploits.
- **Multiple comparisons.** Testing 10 prompt variants against the baseline at α = 0.05 gives a good chance of at least one false "win"; correct (e.g. Bonferroni) or confirm the winner on a fresh holdout.
- **Three outcomes.** Pass, fail, inconclusive — and "inconclusive" means get more items or reps, not "ship".

## Online A/B testing for agents

Offline evals miss real traffic distribution and user behaviour. Online:

- **Randomise at the right unit** — user or conversation, not request, so a conversation never switches variants mid-flow and carry-over effects are contained.
- **Pre-register metrics.** Primary: task success (resolved without escalation, goal completed). Guardrails: escalation rate, thumbs-down, guardrail/policy violations, p95 latency, cost per task, tool error rate. A win on the primary with a guardrail breach is not a win.
- **Size the test** for the minimum detectable effect you care about; do not stop the moment the p-value dips below 0.05 ("peeking" inflates false positives) — use a fixed horizon or a sequential method designed for continuous monitoring.
- **Segment carefully.** Novelty effects, weekday cycles and traffic mix matter; run at least one full business cycle.
- **Stage it.** Shadow (candidate runs on copied traffic, no user impact, compare offline) → canary (small %, guardrail watch) → A/B (powered comparison) → full rollout; keep prompt, model and tool versions pinned together per variant.
- **Interleaving / side-by-side** preference collection is more sensitive than separate-arm metrics for ranking-like outputs, but harder to implement for multi-turn agents.

## Implementation walkthrough

Per-step knob settings in a NeMo Agent Toolkit config (two LLM entries, different roles):

```yaml
llms:
  router_llm:
    _type: nim
    model_name: <small instruct model>
    temperature: 0.0
    max_tokens: 16
  planner_llm:
    _type: nim
    model_name: <larger reasoning-capable model>
    temperature: 0.0
    max_tokens: 2048          # leave room if reasoning is enabled for this step
```

Searching the space with `nat optimize` (config keys from the toolkit's optimizer guide):

```yaml
llms:
  planner_llm:
    _type: nim
    model_name: <model>
    temperature: 0.0
    optimizable_params: [temperature, max_tokens]
    search_space:
      temperature: {low: 0.0, high: 0.6, step: 0.2}
      max_tokens:  {low: 256, high: 2304, step: 512}

optimizer:
  output_path: optimizer_results
  numeric:
    enabled: true
    n_trials: 40
  prompt:
    enabled: false
  reps_per_param_set: 3                     # repeat each trial: agents are stochastic
  eval_metrics:                             # evaluator_name = an evaluator defined under eval.evaluators
    accuracy: {evaluator_name: accuracy, direction: maximize, weight: 0.7}
    latency:  {evaluator_name: latency,  direction: minimize, weight: 0.3}
```

```bash
nat optimize --config_file configs/optimize.yml
```

The optimizer uses Optuna for numeric/categorical parameters and a genetic algorithm with LLM-driven mutation for prompts, combines objectives by `multi_objective_combination_mode` (`harmonic` default, `sum`, `chebyshev`), and writes `best_params.json` plus Pareto-front plots when you optimise two or more metrics. Treat its winner as a candidate: confirm it with a paired comparison on a holdout set (the optimizer's own scores are selected-maximum estimates and are optimistic).

Paired comparison on a small set:

```python
from math import comb
def mcnemar_exact_p(base, cand):                     # lists of bools, same items
    b = sum(x and not y for x, y in zip(base, cand))  # base passed, candidate failed
    c = sum(y and not x for x, y in zip(base, cand))
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2**n)

# 60 items: candidate fixes 9 items, breaks 2 -> p ≈ 0.065: suggestive, not significant at 0.05
```

## NVIDIA implementation

- **Reasoning toggles on Nemotron.** In NIM, the Llama Nemotron reasoning models are switched by the system prompt: `detailed thinking on` / `detailed thinking off` for Llama 3.3 Nemotron Super 49B v1 and Llama 3.1 Nemotron Ultra 253B v1 (the NIM docs recommend temperature 0.6 / top_p 0.95 with thinking on, and greedy decoding with it off); Llama 3.3 Nemotron Super 49B v1.5 reasons by default and `/no_think` disables it. This lets one deployed model serve both cheap and deliberate steps.
- **`nat optimize`** (config-optimizer extra) searches `optimizable_params` with a `search_space` on LLM configs (defaults exist for `nim` `temperature`, `top_p` and `max_tokens`), evaluates each trial with your `nat eval` evaluators, and reports the best parameters and Pareto plots.
- **`nat eval` + profiler** supplies the latency and token measurements (per-call tokens, p95 workflow and LLM latency, bottlenecks, prompt-prefix reuse) that tell you *which* step's knob to turn (lesson 3).
- **NeMo Agent Toolkit test-time compute** strategies (search → editing → scoring → selection, e.g. multi-plan generation with a judge-based selector) trade extra inference for quality at chosen steps — the same frontier, approached from the "spend more compute" side.
- **NIM** serves multiple model sizes behind the same OpenAI-compatible API, and multiple LoRA adapters on one base, so routing and per-step model choice are configuration changes rather than new integrations.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Lower temperature (0–0.2) | tool calls, extraction, judges, reproducible evals | you need diverse candidates (self-consistency, best-of-n) | none |
| Per-step max_tokens caps | bounding cost/latency tails | reasoning steps that need long thinking | lowers tail |
| Smaller model for simple steps / cascade | routing, classification, formatting | planning/recovery steps where errors compound | large savings |
| Reasoning on for selected steps | multi-step planning, math, code verification | lookups, routing, chit-chat | many extra tokens, higher latency |
| `nat optimize` search | many interacting knobs; multi-objective | tiny eval set (will overfit) | trials × reps × dataset |
| Paired bootstrap / McNemar offline | comparing two configs on the same items | independent samples | cheap |
| Online A/B test | final decision on real traffic, user-level outcomes | safety-critical changes without shadow/canary first | weeks of traffic |
| Shadow deployment | candidate may be risky; want real inputs with no user impact | need user-behaviour outcomes | double inference |

## Exam distinctions

- Raising temperature to "make the agent more creative" in a tool-calling loop — it lowers consistency (pass^k) and argument accuracy.
- Setting a global low `max_tokens` to cut cost and silently truncating tool-call JSON or reasoning; cap per step and monitor truncations.
- Turning reasoning on for every step. Enable it where the task is multi-step reasoning; routing and formatting steps pay the tokens for nothing.
- Declaring a winner because accuracy went from 0.78 to 0.82 on 50 items — well within noise; use paired tests and intervals.
- Comparing two configs evaluated on different item sets, or averaging away per-item pairing.
- Stopping an online A/B test as soon as p < 0.05 (peeking), or randomising per request in a multi-turn agent.
- Optimising a single metric: a prompt that raises accuracy 2 points and doubles tokens per task may be a net loss — look at the frontier and the budgets.
- Trusting the optimizer's best-trial score as the expected production score; confirm on a holdout.

## Technical self-assessment

1. Your agent meets quality but misses the p95 latency SLO by 35%. The profiler shows 6 LLM calls per task; the router and the final formatter each take 1.5 s on the large model with reasoning enabled. What do you change first?
<details><summary>Answer</summary>Move routing and formatting to a smaller model (or the same model with reasoning off) with tight per-step `max_tokens`; keep reasoning only on the planning step. Then re-run `nat eval` with the profiler and a paired quality check to confirm no regression.</details>

2. On 80 paired items, the candidate fixes 7 items the baseline failed and breaks 1 that the baseline passed. Is this significant at α = 0.05?
<details><summary>Answer</summary>McNemar exact: n = 8 discordant, min = 1, p = 2 × (C(8,0)+C(8,1)) / 2^8 = 2 × 9/256 ≈ 0.07. Not significant at 0.05 — promising; add items or reps, or confirm online.</details>

3. An online test of a new agent prompt shows +4% task success but +18% escalations to humans. What do you do?
<details><summary>Answer</summary>Do not ship: escalation rate is a pre-registered guardrail metric and it regressed. Investigate the slices where escalations rose (traces), fix, and re-test; the primary metric alone does not decide.</details>

## Applied exam analysis

**Existing course bank Q46 · D3.11.** An optimization report recommends fewer redundant tool calls, but the operator changes only TensorRT-LLM batching. Why can the report’s main opportunity remain unresolved?

- **A.** TensorRT-LLM always chooses the agent’s tools
- **B.** NeMo Agent Toolkit cannot observe model calls
- **C.** Dynamic batching removes repeated API side effects
- **D.** Tool count belongs to orchestration, not inference batching

**Answer: D.** Separate workflow optimization from inference optimization. Improve the component responsible for redundant calls, then measure the full task.

NVIDIA implementation reference: [Official component documentation](https://nvidia.github.io/TensorRT-LLM/).

- **A:** The inference runtime does not own external tool policy.
- **B:** Toolkit can profile model and function execution.
- **C:** Serving batches cannot deduplicate business operations.

## References

- NeMo Agent Toolkit — Optimizer (`nat optimize`): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/optimizer.md
- NeMo Agent Toolkit — Test-time compute: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/test-time-compute.md
- NeMo Agent Toolkit — Profiler: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/profiler.md
- NVIDIA NIM for LLMs — Reasoning models: https://docs.nvidia.com/nim/large-language-models/1.13.0/reasoning-model.html
- Miller, *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations* (2024): https://arxiv.org/abs/2411.00640
- Kohavi, Tang & Xu, *Trustworthy Online Controlled Experiments* (Cambridge University Press, 2020): https://experimentguide.com/
- Dror et al., *The Hitchhiker's Guide to Testing Statistical Significance in NLP* (ACL 2018): https://aclanthology.org/P18-1128/
- Optuna: https://optuna.org/
