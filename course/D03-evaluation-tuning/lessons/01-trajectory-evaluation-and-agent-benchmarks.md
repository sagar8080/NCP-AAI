---
id: D03-L01
title: "Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k"
subtopics: [D3.1, D3.5]
minutes: 40
---
# Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k

> After this lesson you can decide, for a given agent, whether to score the outcome, the trajectory or both, which public benchmark (GAIA, SWE-bench, AgentBench, τ-bench) actually measures the capability you care about, and whether to report pass@k or pass^k.

## Scope and prerequisites

**Prerequisites:** Agent trajectories, tool IDs and durable outcomes. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](../../D01-agent-architecture/lessons/01-react-loop-and-tool-design.md); [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](../../D01-agent-architecture/lessons/05-graph-orchestration-and-durable-agents.md).

**Official study-guide objective references:** 2.6, 3.1. **Local course tags:** D3.1, D3.5. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Three layers of agent evaluation
2. Reference-based trajectory metrics
3. Reference-free trajectory evaluation
4. Agent benchmarks — what each actually measures
5. pass@k vs pass^k

## Problem and design context

A chat model produces one output; an agent produces a *path*: a sequence of thoughts, tool calls, observations and a final answer or final state change. Two agents can end at the same correct answer while one of them called the right tools in the right order and the other skipped a lookup and guessed. The guesser looks identical on final-answer accuracy today and fails the day the underlying data changes. The same path view explains cost: an agent that loops through five redundant searches may be "correct" and still blow the token budget.

The exam tests this distinction constantly: a scenario describes an agent that "gets the right answer but…" and asks which evaluation would catch the problem, or it describes a benchmark result and asks whether it supports a deployment decision. The second half of the lesson covers the benchmarks and the reliability metrics that the scenario questions lean on.

## Three layers of agent evaluation

```text
                    ┌─────────────────────────────────────────────────────────┐
 input ─► agent ─►  │ step 1: LLM → tool_call(lookup_invoice, id=INV-7)       │ ◄─ step-level / trajectory
                    │ step 2: observation {amount:120, currency:USD}          │    (tool choice, args, order,
                    │ step 3: LLM → tool_call(convert, 120, USD→EUR)          │     redundancy, cost, latency)
                    │ step 4: observation {amount:108}                        │
                    └───────────────────────────────┬─────────────────────────┘
                                                    ▼
                                    final answer "108 EUR"  /  final DB state   ◄─ outcome
                                                    ▼
                                    user/business result (ticket resolved)      ◄─ online / task success
```

1. **Outcome (final-answer / end-state) evaluation** — was the task accomplished? Techniques: exact match after normalisation (GAIA), execution-based checks (SWE-bench runs the repository's tests), state-based checks (τ-bench compares the final database state with the annotated goal state), or an LLM judge comparing the answer with a reference.
2. **Trajectory evaluation** — was the *process* acceptable? Did the agent select the right tools, pass correct arguments, respect dependencies (look up before convert), avoid redundant or dangerous calls, and stay within a step budget?
3. **Step-level (component) evaluation** — isolate one decision: given this exact context, does the router pick the right tool? Does the planner produce a valid plan? This is how you debug and how you build fast unit-style tests.

Outcome evaluation answers "does it work?", trajectory evaluation answers "does it work *for the right reasons, at acceptable cost*?", and step-level evaluation answers "which component broke?".

## Reference-based trajectory metrics

Given a golden trajectory `G` (the expected tool calls) and a predicted trajectory `P`:

| Metric | Definition | Catches |
|---|---|---|
| Tool selection precision | matched calls / calls in P | unnecessary or wrong tools, duplicates |
| Tool selection recall | matched calls / calls in G | skipped required tools ("guessed instead of looked up") |
| Argument accuracy | matched calls whose arguments equal the gold args (after normalisation) | right tool, wrong parameters (the most common real failure) |
| Order / dependency score | e.g. longest common subsequence of tool names / len(G) | calling `convert` before `lookup` |
| Redundancy | repeated identical `(tool, args)` calls | loops, retry storms |
| Efficiency | len(G) / len(P), tokens, wall-clock | wasteful paths that are still correct |

Match semantics matter. Libraries such as LangChain's `agentevals` expose them as **strict** (same calls, same order), **unordered** (same calls, any order), **subset** (P only uses calls from G — no extras) and **superset** (P contains at least G — extras allowed). Choose per task: independent calls (`get_weather`, `get_calendar`) should be unordered; dependent calls need order; safety-sensitive tools should be checked with subset semantics so that an extra `delete_record` fails the test.

**Tool-call accuracy** as used in the exam blueprint is the umbrella for these: correct tool name plus correct arguments per step. It is deterministic and cheap — no judge needed — as long as you have a reference.

## Reference-free trajectory evaluation

Many tasks have more than one valid path (research agents, open-ended assistants). Here a judge LLM receives the question, the available tools and the full trajectory and grades whether the path was reasonable, efficient and grounded. It needs no golden path but inherits judge biases (lesson 2) and costs one long-context judge call per sample.

## Agent benchmarks — what each actually measures

| Benchmark | What the agent does | How success is scored | Use it to judge… |
|---|---|---|---|
| **GAIA** (Mialon et al., 2023) | 466 real-world assistant questions needing browsing, file reading, multimodality and multi-step tool use; three difficulty levels | Short factual answer, quasi-exact match | general tool-using assistant capability |
| **SWE-bench** (Jimenez et al., 2023) | Resolve real GitHub issues from 12 Python repositories by editing the codebase | Execution-based: the repo's tests that the reference fix made pass must pass, and previously passing tests must still pass | coding agents; *Verified* (500 human-validated tasks) and *Lite* (300) subsets reduce noise and cost |
| **AgentBench** (Liu et al., 2023) | 8 environments: OS shell, database, knowledge graph, digital card game, lateral-thinking puzzles, household (ALFWorld), web shopping, web browsing | Environment-specific success rates | breadth of LLM-as-agent skill across interactive environments |
| **τ-bench** (Yao et al., 2024) | Tool-agent-*user* conversations in retail and airline domains with domain policies; the user is simulated by an LLM | Final database state vs annotated goal state (plus required outputs); introduces **pass^k** | policy-following customer-facing agents and their *consistency* |

Key reading skills: a GAIA score says little about policy compliance; a SWE-bench score is only comparable across identical harnesses (scaffold, number of attempts, whether the agent could see tests); τ-bench is the one designed for "must work every time" deployments.

## pass@k vs pass^k

Run each task `n` times, observe `c` successes.

- **pass@k** — probability that *at least one* of `k` attempts succeeds. Unbiased estimator (Chen et al., 2021, the Codex paper): `pass@k = 1 − C(n−c, k) / C(n, k)`. It **rises** with k. It is the right metric when you can generate k candidates and a verifier (unit tests, a checker) picks a passing one.
- **pass^k** — probability that *all* `k` attempts succeed; estimated as `C(c, k) / C(n, k)` (τ-bench). It **falls** with k. It is the right metric when every user interaction must succeed and there is no verifier to pick the good sample.

At k = 1 both equal c/n. A task with 80% per-run success has pass^8 ≈ 0.8^8 ≈ 0.17 — the τ-bench authors used exactly this to show that agents with respectable pass@1 are far less reliable than their headline number suggests.

## Implementation walkthrough

A golden trajectory record, the format your regression suite stores (NeMo Agent Toolkit's `workflow_output.json` likewise carries `intermediate_steps` and an `expected_intermediate_steps` field per item):

```json
{
  "id": "inv-007-eur",
  "question": "What is the total of invoice INV-7 in EUR?",
  "answer": "108",
  "expected_tool_calls": [
    {"tool": "lookup_invoice",   "args": {"invoice_id": "INV-7"}},
    {"tool": "convert_currency", "args": {"amount": 120, "from_currency": "USD", "to_currency": "EUR"}}
  ],
  "match_mode": "strict",
  "forbidden_tools": ["refund_invoice"]
}
```

A deterministic scorer (the core of Lab 1):

```python
def tool_call_prf(pred, gold, match_args=True):
    unmatched, tp = list(gold), 0
    for p in pred:                                   # each gold call can be matched once:
        for i, g in enumerate(unmatched):            # a duplicate call is a false positive
            if (args_match(p, g) if match_args else p.tool == g.tool):
                tp += 1; del unmatched[i]; break
    precision, recall = tp / len(pred), tp / len(gold)
    return precision, recall, (2 * precision * recall / (precision + recall) if tp else 0.0)

def order_score(pred, gold):                         # LCS of tool names / len(gold)
    ...

report = evaluate_trajectory(pred, gold)             # answer, P/R/F1, order, redundancy, reasons
assert report.passed, report.reasons
```

Estimating reliability from repeated runs:

```python
from math import comb
def pass_at_k(n, c, k):  return 1.0 if n - c < k else 1 - comb(n - c, k) / comb(n, k)
def pass_hat_k(n, c, k): return comb(c, k) / comb(n, k)

# 8 runs, 6 successes
pass_at_k(8, 6, 1), pass_at_k(8, 6, 4), pass_hat_k(8, 6, 4)   # 0.75, 1.0, ≈0.21
```

Practical rules:

- Store *both* outcome and trajectory expectations for each golden item; report them as separate columns. A drop in trajectory recall with unchanged accuracy is an early warning.
- Normalise arguments before comparing (case, whitespace, `"120"` vs `120.0`), but never normalise away values (`0.9` vs `0.90` as strings is a format difference; `USD` vs `EUR` is a real error).
- Score `forbidden_tools` separately and treat any hit as a hard failure regardless of the final answer.
- Run each item several times (`nat eval --reps=N`) and report pass^k for customer-facing flows.

## NVIDIA implementation

**NeMo Agent Toolkit (`nat eval`).** `nat eval --config_file <cfg>` runs the workflow over the dataset in `eval.general.dataset` (types `json`, `jsonl`, `csv`, `xls`, `parquet`, `custom`) and applies the evaluators listed under `eval.evaluators`. Built-in evaluator types include `ragas`, `trajectory`, `tunable_rag_evaluator` and the LangSmith/openevals-backed `langsmith`, `langsmith_custom`, `langsmith_judge`. The **`trajectory`** evaluator uses the workflow's intermediate steps plus the list of available tools and asks a judge LLM (referenced by `llm_name`) for a 0–1 score; it is built on LangChain/LangGraph agent trajectory evaluation, and the docs recommend `max_tokens: 1024` for its judge. Because it is judge-based it is reference-free — pair it with a deterministic tool-call check when you have golden calls.

```yaml
eval:
  general:
    output_dir: ./.tmp/eval/invoice_agent
    dataset:
      _type: json
      file_path: data/golden_invoices.json
  evaluators:
    trajectory_accuracy:
      _type: trajectory
      llm_name: judge_llm          # defined under llms:, a different family from the agent model
```

Each run writes `workflow_output.json` with `question`, `answer`, `generated_answer` and `intermediate_steps` per item; which step types are kept is controlled by `eval.general.output.workflow_output_step_filter` (default `[LLM_END, TOOL_END]`). `--reps=N` repeats the evaluation N times — the raw material for pass^k. The toolkit's examples also show a SWE-bench setup that loads the dataset from a Hugging Face parquet file with `structure: {disable: true}` and `id_key: instance_id`, and uses `filter.allowlist` to iterate on a couple of instances.

**NeMo Evaluator microservice.** Its agentic evaluation offers `tool_call_accuracy` (did the agent invoke the right tools with correct arguments at each step — no judge LLM needed), `topic_adherence` and `agent_goal_accuracy` (judge-based), `answer_accuracy` (judge plus reference) and a trajectory evaluation that judges the whole action sequence. The split mirrors this lesson: deterministic tool-call checks where you have references, judges where you do not.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Final-answer exact match | short factual answers, one canonical form (GAIA-style) | free-form answers, many valid phrasings | ~free, deterministic |
| Execution / state-based outcome check | code (tests), transactional agents (DB end state) | no executable oracle exists | environment setup cost; very reliable signal |
| Reference-based trajectory match (strict/unordered/subset/superset) | known correct tool sequence; regression tests; safety (forbidden tools) | many equally valid paths | cheap, deterministic, brittle to legitimate path changes |
| Judge-scored trajectory (`nat eval` `trajectory`) | open-ended tasks, no golden path | you need exact reproducibility or cheap CI on every commit | 1 long judge call per item; judge bias |
| Step-level unit evals (router/planner in isolation) | debugging a known weak component; fast CI | measuring end-to-end user value | cheapest per test, narrow |
| pass@k | best-of-k with a verifier (tests, validators) | single-shot user-facing actions | k× inference |
| pass^k | customer-facing, irreversible or policy-bound actions | exploratory generation where one hit suffices | n runs per task to estimate |

## Exam distinctions

- "The agent's answers are 95% correct, so the trajectory is fine." Right-answer-wrong-path (guessing instead of calling the tool) is invisible to outcome metrics.
- Treating a duplicated correct tool call as a second true positive — it is a false positive (lower precision), and a loop signal.
- Using strict ordered matching for independent parallel calls; the agent is penalised for a valid order. Use unordered/superset semantics there.
- Reading a high pass@k as reliability. pass@k assumes something picks the good attempt; for a support agent the relevant number is pass^k, which falls with k.
- Assuming the `nat eval` `trajectory` evaluator compares against a golden tool list. It is judge-based (needs `llm_name`) and scores the observed steps against the available tools.
- Comparing SWE-bench numbers across different scaffolds or subsets (Full vs Lite vs Verified) as if they were the same benchmark.
- Using GAIA to justify a policy-following customer-service deployment; τ-bench (user simulation + domain policy + end-state check) is the matching benchmark.

## Technical self-assessment

1. A travel agent books the correct flight in 97% of test runs, but traces show it calls `search_flights` 4–6 times per booking where 1 suffices. Which metrics expose this and which evaluation layer are they in?
<details><summary>Answer</summary>Trajectory-level metrics: tool-call precision (duplicates are false positives), redundant-step count, and efficiency (gold length / actual length, tokens per task). Outcome accuracy cannot see it. It is both a cost and a latency problem, and a possible loop signal.</details>

2. An agent has pass@1 = 0.8 on a task set measured with 10 runs per task. Product wants every customer to get a correct refund decision on each of their 3 interactions. Which metric do you report and roughly what value do you expect if failures are independent?
<details><summary>Answer</summary>pass^3 (all three succeed), estimated per task as C(c,3)/C(10,3). With independent 80% per-run success it is about 0.8³ ≈ 0.51 — far below the headline 0.8. pass@3 (~0.99) would be the wrong number because nothing selects the good attempt.</details>

3. You want CI to fail if the agent ever calls `delete_customer` on read-only questions, even when the final answer is right. Which match semantics or check do you use?
<details><summary>Answer</summary>A deterministic reference-based check: subset semantics (predicted calls must come from the allowed set) or an explicit forbidden-tools list, scored as a hard failure independent of final-answer accuracy. A judge-based trajectory score is too soft for a safety invariant.</details>

## Applied exam analysis

**Existing course bank Q21 · D3.1.** An enterprise has four agent projects and limited evaluation budget. For which project is trajectory evaluation (checking the sequence of steps and tool calls) LEAST necessary, compared with final-output evaluation?

- **A.** A payroll agent that can call `adjust_salary` and `issue_payment`, where duplicate or out-of-order calls cause financial loss even if the final summary is correct
- **B.** A research agent whose token cost is 5× budget because it repeats searches, although its answers are usually right
- **C.** A compliance agent that must call `check_sanctions_list` before `open_account`, where auditors require evidence the check happened
- **D.** A read-only unit-conversion assistant with one deterministic calculator tool, where any path that produces the correct number is acceptable

**Answer: D.** Trajectory evaluation earns its cost when the path matters: side effects, required ordering, auditability or efficiency. A read-only assistant with one deterministic tool, where any path is acceptable, is fully judged by its final output.

- **A:** Side-effecting calls can do damage even when the final answer looks right. Only the trajectory reveals duplicates and ordering errors.
- **B:** Wasted steps show up only in the trajectory (or in cost and step metrics). Final-answer accuracy hides them.
- **C:** A required ordering constraint plus an audit requirement makes the path itself the thing being evaluated.

## References

- NeMo Agent Toolkit — Evaluate workflows (`nat eval`, evaluators, dataset formats): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/evaluate.md
- NeMo Evaluator — agentic evaluation metrics: https://docs.nvidia.com/nemo/microservices/26.3.1/evaluator/metrics/agentic.html
- NeMo microservices — About evaluating: https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html
- Mialon et al., *GAIA: a benchmark for General AI Assistants* (2023): https://arxiv.org/abs/2311.12983
- Jimenez et al., *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* (2023): https://arxiv.org/abs/2310.06770
- Liu et al., *AgentBench: Evaluating LLMs as Agents* (2023): https://arxiv.org/abs/2308.03688
- Yao et al., *τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains* (2024): https://arxiv.org/abs/2406.12045
- Chen et al., *Evaluating Large Language Models Trained on Code* (pass@k estimator, 2021): https://arxiv.org/abs/2107.03374
- LangChain agentevals (trajectory match modes): https://github.com/langchain-ai/agentevals
