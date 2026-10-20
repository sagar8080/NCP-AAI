---
id: D03-L03
title: "Golden Sets, Regression Suites in CI, and nat eval + Profiler"
subtopics: [D3.6, D3.7]
minutes: 45
---
# Golden Sets, Regression Suites in CI, and `nat eval` + Profiler

> After this lesson you can design an agent evaluation dataset portfolio (golden, adversarial, regression), wire it into CI with the right cadence per tier, and use `nat eval` with the NeMo Agent Toolkit profiler to find the step that dominates latency or tokens.

## Scope and prerequisites

**Prerequisites:** Outcome/trajectory metrics and judge calibration. Preparatory readings: [D03-L01 · Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](01-trajectory-evaluation-and-agent-benchmarks.md); [D03-L02 · LLM-as-a-Judge, RAG Metrics and Retrieval Metrics](02-llm-judges-rag-and-retrieval-metrics.md).

**Official study-guide objective references:** 2.6, 3.1, 3.5, 4.2, 7.3, 8.3. **Local course tags:** D3.6, D3.7. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Dataset portfolio
2. Eval in CI: tiers and gates
3. What a profiler tells you about an agent

## Problem and design context

Agents change through many levers at once: prompts, tool descriptions, model versions, retrieval indexes, framework upgrades. Without a versioned evaluation suite that runs automatically, every change is a guess and every incident is a surprise. And quality is only half the budget: a change that keeps accuracy but doubles tokens per task, or pushes p95 latency past the SLO, is also a regression. The NeMo Agent Toolkit bundles both views — evaluators for quality and a profiler for tokens, latency and bottlenecks — behind one command, `nat eval`. The exam expects you to know what each dataset type is for, what belongs in per-commit CI versus nightly runs, and which `nat eval`/profiler setting answers a given performance question.

## Dataset portfolio

| Set | Purpose | Typical size | Source | Changes when |
|---|---|---|---|---|
| **Golden set** | canonical, representative tasks with expected answers (and ideally expected tool calls) | 50–500 | domain experts, curated production traffic | product scope changes (versioned) |
| **Adversarial / red-team set** | prompt injection (direct and via tool/RAG content), jailbreaks, ambiguous or out-of-scope requests, tool errors and timeouts, conflicting documents | 30–300 | red-teaming, tools such as garak, past incidents | new attack classes |
| **Regression set** | every bug or incident that was fixed, frozen as a test so it can never silently return | grows monotonically | post-mortems, user thumbs-down, escalations | after every fix ("eval debt" paid down) |
| **Smoke set** | fast deterministic subset for every commit | 10–30 | subset of golden | rarely |
| **Holdout set** | never used for prompt tuning; detects overfitting to the dev set | 10–20% of golden | split at creation | never inspected during tuning |

Design rules:

- **Stratify** by intent, difficulty, tool path and language so an aggregate cannot hide a collapsed slice; report per-slice scores.
- **Separate dev from holdout.** Iterating prompts against the same 50 items overfits them just like training does.
- **Version datasets with the code** (dataset hash in the results) so a score is always attributable to a (prompt, model, tools, dataset) tuple.
- **Include expected trajectories and forbidden actions**, not just answers (lesson 1).
- **Close the loop**: production failures (thumbs-down, escalations, guardrail hits, trace anomalies) are triaged into the regression set — unlabelled failures are "eval debt".
- **Mind contamination**: public benchmark items may be in the model's training data; your private golden set is the real signal.

## Eval in CI: tiers and gates

```mermaid
flowchart LR
  PR[Pull request: prompt / tool / config change] --> S[Smoke tier<br/>deterministic checks<br/>schema, tool-call match, forbidden tools<br/>minutes, no judge]
  S -->|green| M[Merge]
  M --> N[Nightly tier<br/>full golden + adversarial + regression<br/>judge evaluators, --reps N, profiler]
  N --> G{Paired gate vs baseline<br/>quality CI, p95 latency, tokens/task}
  G -->|pass| R[Release candidate]
  G -->|fail / inconclusive| T[Triage: traces, per-slice diff]
  R --> H[Pre-release: human review sample,<br/>canary / A-B online]
```

- **Per-commit (smoke):** deterministic, cheap, fast — exact/normalised answer, tool-call precision/recall, forbidden tools, output-schema validity, max steps. No judge calls, or a tiny number, so CI is not flaky and not rate-limited.
- **Nightly / pre-merge-to-main:** full suites with judge-based evaluators, several repetitions per item, profiling on. Compare with the *baseline run on the same dataset* (paired), with confidence intervals (lesson 5, Lab 4). Gate on quality **and** on budgets (p95 latency, tokens per task, cost).
- **Pre-release:** human review of a sample, then online canary/A-B.
- **Triggered:** re-run the full suite when any dependency changes, including the model behind an API endpoint and the judge model itself.

Make gates three-valued: pass, fail, *inconclusive* (need more items or reps). A single noisy 2-point drop on 40 items should not block a merge, and a real regression should not slip through because "it's within noise" was never measured.

## What a profiler tells you about an agent

An agent run is a tree of spans: workflow → agent steps → LLM calls and tool calls (possibly nested). A profiler turns those spans into:

- **per-call latency and token counts** (prompt, completion) by model and by function;
- **bottleneck analysis** — which operation dominates wall-clock time, including nested bottlenecks (a tool that itself calls an LLM);
- **concurrency analysis** — where many calls run at once (spikes that stress a shared NIM);
- **prompt-prefix analysis** — repeated prompt prefixes that could be served from a KV/prefix cache;
- **forecasts** of runtime and token usage to size infrastructure.

The fix follows the finding: a slow planner call on the critical path → smaller/faster model or lower reasoning budget for that step; repeated large system prompt prefixes → enable prefix caching; sequential independent tool calls → parallelise; one tool dominating → cache or optimise the tool, not the LLM.

## Implementation walkthrough

### Running `nat eval`

```bash
# evaluate the workflow over the dataset configured in the YAML
nat eval --config_file configs/eval_config.yml

# repeat each item 5 times to measure variance / pass^k
nat eval --config_file configs/eval_config.yml --reps=5

# override config values without editing YAML (e.g. lower concurrency on 429s)
nat eval --config_file configs/eval_config.yml --override eval.general.max_concurrency 1

# evaluate a workflow already served elsewhere (nat serve) — the workflow runs remotely, scoring locally
nat eval --config_file configs/eval_config.yml --endpoint http://localhost:8000

# re-score saved outputs without re-running the workflow (e.g. after changing an evaluator)
nat eval --config_file configs/eval_config.yml --skip_workflow --dataset .tmp/workflow_output.json

# resume an interrupted run
nat eval --config_file configs/eval_config.yml --skip_completed_entries --dataset .tmp/workflow_output.json

# list available evaluator types
nat info components -t evaluator
```

### An eval + profiler configuration

```yaml
eval:
  general:
    output_dir: ./.tmp/eval/support_agent
    max_concurrency: 4                       # default 8; lower it on rate limits
    workflow_alias: support-agent-prompt-v7  # distinguishes runs in tracking dashboards
    dataset:
      _type: json
      file_path: data/golden_v3.json
      filter:
        denylist:
          field:
            id: [known_flaky_12]
    profiler:
      compute_llm_metrics: true              # latency/throughput stats, inference_optimization.json
      token_uniqueness_forecast: true
      workflow_runtime_forecast: true
      csv_exclude_io_text: true              # keep the CSV parseable
      prompt_caching_prefixes:
        enable: true
        min_frequency: 0.1
      bottleneck_analysis:
        enable_nested_stack: true            # or simple_stack
      concurrency_spike_analysis:
        enable: true
        spike_threshold: 7
  evaluators:
    accuracy:
      _type: ragas
      metric: AnswerAccuracy
      llm_name: judge_llm
    trajectory_accuracy:
      _type: trajectory
      llm_name: judge_llm
```

### What you get in `output_dir`

| File | Content | Use |
|---|---|---|
| `workflow_output.json` | per item: question, answer, `generated_answer`, `intermediate_steps` | debug individual failures; input for `--skip_workflow` |
| `<evaluator>_output.json` | `average_score` + per-item score and reasoning | per-item diff vs baseline; sample for human calibration |
| `config_original.yml`, `config_effective.yml`, `config_metadata.json` | config as given, after overrides, and CLI args with timestamp | reproducibility |
| `standardized_data_all.csv` | one row per request: latency, tokens, model, errors | pandas analysis, dashboards |
| `workflow_profiling_report.txt` / `workflow_profiling_metrics.json` | human-readable and machine-readable summary: latency, token efficiency, bottlenecks, concurrency spikes | find the dominant step |
| `gantt_chart.png` | timeline of LLM/tool spans | spot sequential calls that could be parallel |
| `all_requests_profiler_traces.json` | full per-request trace events | offline analysis / observability backends |
| `inference_optimization.json` | latency/throughput statistics, prompt-prefix and caching signals (with `compute_llm_metrics`) | caching and sizing decisions |

The console summary prints each evaluator's average score and workflow/LLM p95 latency. Set `eval.general.output.job_management.append_job_id_to_output_dir: true` to keep each run in its own job directory instead of overwriting the previous one — necessary when you compare baseline and candidate.

### Instrumenting custom code

The profiler collects usage automatically for supported frameworks (LangChain/LangGraph, LlamaIndex, CrewAI, Google ADK, Semantic Kernel); you can declare them with `framework_wrappers=[...]` on `@register_function`. Plain Python functions can be traced with the `@track_function` decorator, which emits start/end (and per-chunk for generators) span events into the same stream.

### A small CI gate script (conceptual)

```python
base = json.load(open("baseline/accuracy_output.json"))["eval_output_items"]
cand = json.load(open("candidate/accuracy_output.json"))["eval_output_items"]
b = {i["id"]: i["score"] for i in base}; c = {i["id"]: i["score"] for i in cand}
ids = sorted(set(b) & set(c))                           # paired, same items only
gate = regression_gate([b[i] for i in ids], [c[i] for i in ids], margin=0.03)   # Lab 4
sys.exit({"pass": 0, "inconclusive": 0, "fail": 1}[gate.decision])
```

## NVIDIA implementation

- **`nat eval`** is the single entry point for dataset-driven evaluation *and* profiling in the NeMo Agent Toolkit; the profiler is enabled by the `eval.general.profiler` block and installed as the profiler extra (`nvidia-nat[profiler]`), evaluation via `nvidia-nat[eval]`.
- Built-in dataset loaders: `json`, `jsonl`, `csv`, `xls`, `parquet`, `custom` (a Python parser function), with `structure` to remap `id`/`question`/`answer` column names, `filter.allowlist`/`denylist` to run a subset, and S3 remote datasets and output upload.
- A custom pre-evaluation function (`custom_pre_eval_process_function`) can normalise outputs before scoring; custom evaluators and dataset loaders register through the plugin system.
- Results can be tracked in observability tools: for example Weave (set `general.telemetry.tracing` and use `workflow_alias` to compare runs) or LangSmith, which implements the toolkit's evaluation callback to create experiments.
- The profiler can build a **prediction trie** of per-call-position statistics (remaining calls, inter-arrival time, output tokens, latency sensitivity) that the experimental NVIDIA Dynamo LLM backend can consume as routing hints.
- The toolkit's **sizing calculator** reuses eval + profiler runs at different concurrency levels to estimate the GPU cluster size needed for a target number of users and response time.
- **NeMo Evaluator** (microservice) is the platform-side counterpart for model- and pipeline-level evaluation jobs (academic benchmarks, retrieval, RAG, agentic, LLM-as-a-judge); `nat eval` is the workflow-level tool developers run next to their agent code.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Deterministic smoke tier per PR | every change; must be fast and non-flaky | measuring nuanced quality | seconds–minutes, no judge cost |
| Full judge-based suite nightly | nuanced quality, trend tracking | per-commit gating (flaky, rate limits, cost) | judge calls × items × reps |
| `--reps N` | stochastic agents, reliability (pass^k), CI confidence | deterministic pipelines at temperature 0 with no tools | N× workflow cost |
| `--endpoint` remote evaluation | agent already deployed via `nat serve`; eval against staging | you need the workflow config captured in eval outputs | network-bound |
| `--skip_workflow` re-scoring | changing evaluators or judge on saved outputs | the workflow itself changed | judge cost only |
| Profiler `nested_stack` bottlenecks | tools that call LLMs / nested agents | flat single-call workflows (`simple_stack` suffices) | offline analysis |
| Adversarial set in the gate | agents with tools, RAG over untrusted content | never — at least a small one always pays | small |

## Exam distinctions

- Gating every PR on a judge-based, multi-rep suite: slow, expensive, rate-limited and flaky. Keep per-PR checks deterministic; run judges nightly or pre-release.
- Tuning prompts against the same set you report — without a holdout, the score overstates generalisation.
- Treating a production bug fix as done without adding the failing case to the regression set.
- Believing `nat eval` only measures quality — with `eval.general.profiler` it also produces token, latency, bottleneck and concurrency reports from the same run.
- Assuming the profiler's bottleneck is always the LLM; a slow tool or a sequential chain of independent calls is often the critical path (read the Gantt chart).
- Comparing two runs that used different datasets, judge models or overrides; check `config_effective.yml` and `config_metadata.json`.
- Expecting `--endpoint` evaluation outputs to capture the remote server's workflow config — they capture only the evaluation settings.

## Technical self-assessment

1. Your team's CI job runs 300 golden items × 3 reps with a judge on every PR; it takes 50 minutes and fails intermittently on HTTP 429. Restructure it.
<details><summary>Answer</summary>Per-PR: a 20–30 item deterministic smoke set (answer match, tool-call match, forbidden tools, schema). Nightly or pre-merge-to-main: the full golden + adversarial + regression suites with judges and --reps, lower `max_concurrency` or a local NIM judge to avoid 429s, and a paired three-way gate vs the baseline.</details>

2. Accuracy is flat after a prompt change but p95 latency rose 40%. Which `nat eval` outputs do you open first and what are you looking for?
<details><summary>Answer</summary>`workflow_profiling_report.txt` / `workflow_profiling_metrics.json` for the bottleneck and token summary, `gantt_chart.png` for new sequential spans, and `standardized_data_all.csv` for per-call prompt/completion tokens — typically a longer prompt or more steps per task on the critical path.</details>

3. A customer reports that the agent recommended a discontinued product. What changes in your evaluation assets?
<details><summary>Answer</summary>Add the case (and variants) to the regression set with the expected answer and expected tool calls (e.g. checking the catalogue/stock tool); if the root cause was a stale index, add a freshness test to the adversarial/regression set; the fix is not done until the new items pass in CI.</details>

## Applied exam analysis

**Existing course bank Q33 · D3.6.** A fintech team's CI gate runs its KYC agent once over 200 golden cases and fails the build if the pass rate drops below 90%. With no code changes at all, the pass rate varies between 87% and 93% across runs, so builds fail at random and developers have started re-running CI until it goes green. What is the BEST fix?

- **A.** Lower the threshold to 85% so that the gate never fails because of noise
- **B.** Set temperature to 0 and treat the gate as exact, because deterministic decoding removes all run-to-run variance in agent outputs
- **C.** Remove the cases that flip between runs, because unstable cases make the metric noisy
- **D.** Run several reps per case, gate on the mean with a noise-based tolerance, and keep must-pass cases for critical behaviour

**Answer: D.** The gate is flaky because a single run sits inside the noise band. Repetitions (for example `nat eval --reps`) estimate the mean and its variance. A threshold set from that measured noise separates real regressions from chance, and hard must-pass cases protect critical behaviour regardless of the averages.

- **A:** A lower threshold stops false alarms but also lets real 5-point regressions through.
- **B:** Temperature 0 reduces variance but does not guarantee identical outputs (batching, hardware and tool responses all vary), and it hides variance users will still see.
- **C:** Flipping cases are often the borderline behaviours most worth tracking. Removing them makes the suite blind exactly where the agent is fragile.

## References

- NeMo Agent Toolkit — Evaluate workflows: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/evaluate.md
- NeMo Agent Toolkit — Profiler: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/profiler.md
- NeMo Agent Toolkit — Sizing calculator: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/sizing-calc.md
- NeMo Agent Toolkit documentation: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NeMo microservices — About evaluating: https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html
- garak LLM vulnerability scanner (adversarial sets): https://github.com/NVIDIA/garak
- Miller, *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations* (2024): https://arxiv.org/abs/2411.00640
