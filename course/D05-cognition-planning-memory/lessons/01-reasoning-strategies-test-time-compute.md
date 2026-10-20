---
id: D05-L01
title: "Reasoning Strategies, Self-Consistency and Test-Time Compute"
subtopics: [D5.1, D5.2, D5.3]
minutes: 40
---
# Reasoning Strategies, Self-Consistency and Test-Time Compute

> After this lesson you can decide, for a given agent step, whether to spend extra inference compute on it, and how: a single chain-of-thought, N-sample voting, a tree search with a scorer, or a reasoning model with a thinking budget.

## Scope and prerequisites

**Prerequisites:** Autoregressive generation, sampling and evaluation. Preparatory readings: [D01-L02 · Plan-and-Execute, ReWOO and Reflection Loops](../../D01-agent-architecture/lessons/02-planning-and-reflection-patterns.md).

**Official study-guide objective references:** 5.2. **Local course tags:** D5.1, D5.2, D5.3. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Chain-of-Thought (CoT)
2. Self-consistency and majority voting
3. Tree-of-Thoughts (ToT)
4. Graph-of-Thoughts (GoT)
5. Test-time compute scaling
6. Reasoning models vs standard models

## Problem and design context

Every agent step is an LLM call, and every LLM call can be made "smarter" by spending more tokens at inference time. The exam does not ask you to recite paper titles. It asks you to make a cost-aware engineering choice: *this* step is a routing decision that must return in 300 ms, *that* step is a multi-constraint scheduling problem where one wrong answer costs a customer refund. Chain-of-thought (CoT), self-consistency, Tree-of-Thoughts (ToT), Graph-of-Thoughts (GoT) and reasoning models are all ways of buying accuracy with latency and tokens. The skill is knowing which purchase pays off, and recognising when it does not (more samples on a problem with no verifiable answer, or a thinking model on a lookup step).

## Chain-of-Thought (CoT)

CoT prompting asks the model to produce intermediate reasoning steps before the answer (Wei et al., 2022). "Zero-shot CoT" is the one-line version ("Let's think step by step", Kojima et al., 2022). Mechanically, CoT works because the model conditions each later token on its own earlier tokens: writing down partial results is a form of scratch memory. It is a *single linear path*. If step 2 is wrong, every later step inherits the error. There is no mechanism for backtracking.

CoT pays off on multi-step arithmetic, logic and multi-hop questions. It pays off little on pure recall ("What is the capital of X?") or on classification, and it always costs output tokens, which are the slow, expensive tokens (decode is sequential).

## Self-consistency and majority voting

Self-consistency (Wang et al., 2022) samples *N* independent CoT paths at temperature > 0 and returns the most common **final answer** (not the most common reasoning). The intuition: there are many ways to reason to a correct answer but wrong paths tend to scatter across different wrong answers.

Three details the exam likes:

1. **It needs a comparable final answer.** Voting works when answers can be normalised and compared: a number, a label, a tool name, a yes/no, a SQL result set. For free-text essays there is nothing to vote on; you need a judge or a "universal self-consistency" step where an LLM picks the most consistent response.
2. **It needs diversity.** Five samples at temperature 0 are (near-)identical: you paid 5× for one vote. Use temperature ~0.6–1.0.
3. **The agreement ratio is a free confidence signal.** If 9/10 samples agree, confidence is high; if the top answer gets 3/10, you should escalate, ask a clarifying question, or route to a stronger model. This links directly to planning under uncertainty (lesson 2).

Cost is linear in N (N× output tokens) but *latency is not*, if you issue the N requests in parallel: wall-clock is roughly the slowest sample. Adaptive variants stop sampling once one answer has an unbeatable lead (e.g. 3 of the first 3 agree), saving most of the budget on easy questions.

## Tree-of-Thoughts (ToT)

ToT (Yao et al., 2023) turns reasoning into search. The state is a partial solution ("thought"). At each depth the model **proposes** k next thoughts, an **evaluator** scores each state (an LLM value prompt such as "sure/likely/impossible", or a programmatic heuristic), and a search algorithm (BFS with beam width *b*, or DFS with pruning and backtracking) keeps the promising frontier. ToT's win comes from two things CoT lacks: *lookahead* via the evaluator and *backtracking* when a branch dead-ends.

ToT pays off when (a) the problem decomposes into discrete steps, (b) intermediate states can be evaluated better than chance, and (c) early mistakes are fatal (puzzles like Game of 24, constrained planning, crosswords). It is wasteful when there is no useful intermediate evaluator: then you are doing expensive random search.

## Graph-of-Thoughts (GoT)

GoT (Besta et al., 2023) generalises the tree to an arbitrary graph: thoughts can be **aggregated** (merge several partial results into one, e.g. merging sorted sub-lists or combining partial summaries) and **refined** in loops. Use it when the task is naturally divide-and-merge: sort/merge, summarise-and-merge across documents, set operations. If you see "combine partial solutions from independent branches", think GoT; if you see "explore alternatives and backtrack", think ToT.

```text
 CoT                Self-consistency          ToT (BFS, beam b=2)            GoT
 q                  q                         q                              q
 |                / | \                    /  |  \                       /   |   \
 s1             p1  p2  p3                a   b   c   <- propose        a    b    c
 |              |   |   |                 v=.9 .2 .7  <- evaluate        \   |   /
 s2             A   B   A                 /\       /\  <- keep top-b      aggregate(a,b,c)
 |               \  |  /                 a1 a2   c1 c2                        |
 answer          vote -> A               ...  best leaf                   refine -> answer
```

## Test-time compute scaling

"Test-time compute" (TTC) is the umbrella for spending more inference compute per query instead of training a bigger model: longer reasoning traces, more samples, search, verification and refinement loops. Snell et al. (2024) showed that allocating test-time compute *adaptively by problem difficulty* can beat a much larger model on easy-to-medium problems, while hard problems still benefit more from a stronger base model. Practical consequences:

* Scale TTC **per step**, not per workflow. Budget it where errors are costly and verifiable.
* There are two broad axes: **sequential** (longer thinking, self-refinement: one path gets deeper) and **parallel** (N samples, best-of-N with a verifier: more paths). Parallel is latency-friendly; sequential improves quality on problems where later reasoning depends on earlier reasoning. Snell et al. found sequential revision works best on easier problems (right approach, small slips), while harder problems benefit from shifting a larger share of the budget to parallel sampling or verifier-guided search over diverse approaches.
* Returns diminish. Accuracy vs N curves flatten; the verifier/voter becomes the bottleneck. Best-of-N is only as good as its scorer: a weak judge picks confident-but-wrong answers.

## Reasoning models vs standard models

A *reasoning model* (DeepSeek-R1, Nemotron reasoning models, OpenAI o-series) is trained (usually with RL on verifiable rewards) to generate a long internal reasoning trace before its answer, typically wrapped in `<think>…</think>`. This is TTC baked into the model. Key operating controls:

* **On/off toggle.** Hybrid models let you disable reasoning per request, so one deployment serves both a fast path and a deliberate path.
* **Thinking budget.** A cap on reasoning tokens that trades accuracy for bounded latency and cost.
* **Sampling.** Reasoning mode generally wants temperature > 0 (vendors recommend moderate values); non-reasoning mode often uses greedy decoding.
* **Trace handling.** The trace is not the answer. Strip it before showing users or passing downstream; do not parse tool calls from inside it; do not store it verbatim in long-term memory; do not feed a whole prior trace back into the next turn's context (context bloat).

In an agent, a reasoning model is best placed at **planning, hard decisions, and verification**; a fast non-reasoning model (or the same hybrid model with reasoning off) handles routing, extraction, formatting, and simple tool calls. Using thinking-on for every step of a 15-step ReAct loop multiplies latency with little gain.

## Implementation walkthrough

### Self-consistency with an agreement threshold

```python
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

def self_consistency(llm, question: str, n: int = 5, temperature: float = 0.7,
                     min_agreement: float = 0.6):
    msgs = [{"role": "system", "content": "Think step by step. End with 'ANSWER: <value>'."},
            {"role": "user", "content": question}]
    with ThreadPoolExecutor(max_workers=n) as pool:          # parallel: latency ~= slowest sample
        replies = list(pool.map(lambda _: llm.chat(msgs, temperature=temperature), range(n)))
    answers = [normalise(extract_answer(r.content)) for r in replies]
    votes = Counter(a for a in answers if a is not None)
    if not votes:
        return None, 0.0
    answer, count = votes.most_common(1)[0]
    agreement = count / n
    if agreement < min_agreement:
        return None, agreement          # caller escalates / asks a clarifying question
    return answer, agreement
```

Note `normalise`: "42", "42.0" and "forty-two" must count as one vote. Unparseable samples are dropped from the tally but still count in the denominator (they cost tokens and lower confidence).

### ToT BFS skeleton

```python
def tot_bfs(root, propose, score, is_goal, beam: int = 3, depth: int = 3):
    frontier = [root]
    for _ in range(depth):
        candidates = [child for s in frontier for child in propose(s)]   # k thoughts per state
        for c in candidates:
            if is_goal(c):
                return c
        candidates.sort(key=score, reverse=True)                         # evaluator = lookahead
        frontier = candidates[:beam]                                     # prune = bounded cost
        if not frontier:
            return None
    return None
```

Cost is roughly `depth × beam × k` proposals plus the same number of evaluations. When `score` is an LLM call, this is often 10–100× a single CoT; when it is a cheap program (a unit test, a constraint checker, a calculator) ToT gets much cheaper and much more reliable. Lab 1 builds both.

### Toggling reasoning on a Nemotron model

```python
# Hybrid Nemotron models: reasoning controlled via the system prompt.
fast = [{"role": "system", "content": "/no_think"}, {"role": "user", "content": "Route: 'reset my password'"}]
slow = [{"role": "system", "content": "/think"},    {"role": "user", "content": plan_request}]

# NIM thinking-budget control (supported models only), sent as an NVIDIA extension field
reply = llm.chat(slow, temperature=0.6, top_p=0.95, max_tokens=4096,
                 extra_body={"nvext": {"max_thinking_tokens": 1024}})
```

## NVIDIA implementation

**Nemotron reasoning toggles.** NVIDIA's Llama-Nemotron v1 models (for example Llama-3.3-Nemotron-Super-49B-v1) switch reasoning with the system prompt `detailed thinking on` / `detailed thinking off`; the model card recommends temperature 0.6 and top-p 0.95 with reasoning on, and greedy decoding with reasoning off. Newer Nemotron models (Llama-Nemotron v1.5 and the NVIDIA-Nemotron family such as NVIDIA-Nemotron-Nano-9B-v2) use `/think` and `/no_think`; Nano-9B-v2's model card notes these can also be placed in user messages for turn-level control. Some newer Nemotron configurations in NVIDIA examples instead pass `chat_template_kwargs: {enable_thinking: false}`.

**Thinking budget in NIM.** NIM for LLMs documents a *thinking budget control* feature: the request carries `nvext.max_thinking_tokens`, and when the budget is reached the server forces the end-of-thinking string (default `</think>`) so the model moves on to its answer. It is enabled on the server with `NIM_ENABLE_BUDGET_CONTROL=1`, and the NIM 1.12 docs list it as supported on NVIDIA-Nemotron-Nano-9B-v2 only. Check the support matrix for your NIM version before relying on it.

**NeMo Agent Toolkit (NAT).**

* LLM configs for Nemotron models accept a gated `thinking: true|false` field (the `ThinkingMixin`); the toolkit translates it into the right system prompt for the model generation (`detailed thinking on/off` for Llama-Nemotron v1.0/v1.1, `/think` / `/no_think` for newer ones). You express intent; the toolkit handles the model-specific string.
* `_type: reasoning_agent` wraps another agent (`augmented_fn`, e.g. a ReAct agent): a reasoning LLM (one that emits `<think>` tags) writes a step-by-step plan up front, then passes it to the wrapped agent. The docs note its limitation: it plans once and does not revisit the plan mid-execution.
* The **test-time compute** package (`nat.experimental.test_time_compute`) codifies TTC as four composable strategy stages: **Search → Editing → Scoring → Selection**, passing `TTCItem` records between them. Built-ins include search strategies such as `single_shot_multi_plan` and `multi_llm_generation`, editing such as `iterative_plan_refinement`, scorers such as `llm_based_plan_scoring`, and selectors such as `best_of_n_selection`, `threshold_selection` and `llm_judge_selection` (these are the registered `_type` values; the docs' overview table calls some of them `…_scorer` / `…_selector`). Pre-built functions wire them together: `execute_score_select_function` runs a function *k* times, scores and selects (best-of-N over an agent), and `plan_select_execute_function` generates candidate plans, selects one and feeds it to a downstream agent.

```yaml
# NAT: run the ReAct agent 3 times and let an LLM merge/select (from the TTC docs)
ttc_strategies:
  selection_strategy:
    _type: llm_based_agent_output_merging
    selection_llm: nim_llm

workflow:
  _type: execute_score_select_function
  selector: selection_strategy
  augmented_fn: react_agent_executor
  num_executions: 3
```

Use the NAT profiler (`nat eval` with profiling enabled, D3.7) to measure what each TTC strategy actually costs in tokens and latency before rolling it out.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Direct answer (no CoT) | Lookup, routing, extraction, formatting | Multi-step math/logic | 1× tokens; lowest latency |
| Chain-of-Thought | Multi-step reasoning, one pass is usually right | Hard real-time steps; answer must be terse | 1 call, 2–10× output tokens |
| Self-consistency (N votes) | Short, comparable answers (number, label, choice); you want a confidence signal | Open-ended text with nothing to vote on; temperature must be 0 | N× tokens; latency ≈ 1 call if parallel |
| Best-of-N + verifier | A reliable scorer exists (tests, schema checks, reward model) | Scorer is weak or biased | N× generation + N× scoring |
| Tree-of-Thoughts | Discrete steps, intermediate states scorable, early errors fatal | No meaningful intermediate evaluator | depth × beam × k calls; high latency |
| Graph-of-Thoughts | Divide, solve, aggregate/merge (sort, multi-doc synthesis) | Linear problems | Many calls; complex orchestration |
| Reasoning model, thinking on | Planning, hard decisions, verification | Every step of a long loop; strict latency SLO | Long traces; cap with a thinking budget |
| Hybrid model, thinking off | Fast path steps in the same deployment | Hard multi-constraint steps | Like a standard model |

## Exam distinctions

* **"Self-consistency at temperature 0."** Greedy sampling produces the same path N times. Voting needs diversity.
* **"Self-consistency votes on reasoning."** It votes on the *normalised final answer*. Different reasoning paths that reach the same answer are the whole point.
* **"More samples always help."** Accuracy curves plateau, and best-of-N with a weak scorer can *select* confident wrong answers. No verifiable answer means no voting.
* **"ToT is just CoT with more tokens."** ToT's distinctive parts are the evaluator (lookahead) and backtracking/pruning. Without a useful evaluator it degenerates to expensive random search.
* **"Put the reasoning model everywhere."** Use a thinking-on model for planning and verification steps; use thinking-off or a small model for routing and formatting. A thinking budget bounds cost; it does not make every step cheap.
* **"The `<think>` trace is the answer / is safe to store."** Strip it before output parsing, tool-call parsing, and long-term memory writes.
* **"Self-consistency latency is N×."** Token cost is N×; wall-clock can stay near 1× if the samples run in parallel (subject to rate limits and GPU batching).
* **"Reasoning on/off needs two deployments."** Hybrid Nemotron models switch per request through the system prompt (or a chat-template flag), so one NIM serves both paths.

## Technical self-assessment

1. A support agent classifies tickets into 12 categories with a 400 ms p95 budget. Accuracy is 91%; the team proposes 7-sample self-consistency with a reasoning model. What do you recommend?
<details><summary>Answer</summary>
Not that combination. Classification into fixed labels *is* votable, but a reasoning model × 7 blows the 400 ms SLO. Options: parallel self-consistency with a fast non-reasoning model (latency ≈ 1 call) and use the agreement ratio to send only low-agreement tickets to a slower path (reasoning on) or a human. Spend test-time compute adaptively, only on the uncertain cases.
</details>

2. Why does ToT beat CoT on Game of 24 but not on "summarise this contract"?
<details><summary>Answer</summary>
Game of 24 has discrete steps, early mistakes are fatal, and intermediate states can be scored cheaply (can the remaining numbers still reach 24?). A summary has no crisp intermediate states and no reliable evaluator for partial summaries, so tree search mostly adds cost. Merging partial summaries is closer to GoT-style aggregation.
</details>

3. In NeMo Agent Toolkit, which TTC stage would a "keep only candidates scoring ≥ 7" filter belong to, and which pre-built function runs an agent k times and picks one output?
<details><summary>Answer</summary>
Selection (`threshold_selection`); scoring comes before it and assigns the numbers. `execute_score_select_function` runs the augmented function `num_executions` times, scores, and selects.
</details>

## Applied exam analysis

**Existing course bank Q21 · D5.1.** A logistics team built a Tree-of-Thoughts planner for warehouse-network redesign. The same LLM that proposes partial plans also rates each one from 1 to 10. After a month the ToT planner costs twelve times as much as Chain-of-Thought and produces no better final plans. An analysis shows that the LLM's ratings of partial plans barely correlate with the final plans' true cost. What should the team do NEXT?

- **A.** Increase the branching factor from three to eight so more candidate plans are explored
- **B.** Increase the search depth so each branch is expanded further before pruning
- **C.** Replace the self-rating with a grounded evaluator for partial plans (for example a cost and capacity calculator), or drop ToT if no such evaluator can be built
- **D.** Switch to Graph-of-Thoughts so branches can be merged and refined

**Answer: C.** Tree search is only as good as its state evaluation. If partial-plan scores do not track true quality, pruning is effectively random and the extra branches are wasted. The fix is a better evaluator; without one, a cheaper strategy is the rational choice.

- **A:** More branches ranked by a meaningless score cost more and are pruned no better.
- **B:** Deeper expansion multiplies calls without fixing the pruning signal.
- **D:** Graph-of-Thoughts still depends on scoring thoughts to decide what to merge and refine; the same weak evaluator would undermine it.

## References

* Wei et al., *Chain-of-Thought Prompting Elicits Reasoning in Large Language Models* — https://arxiv.org/abs/2201.11903
* Kojima et al., *Large Language Models are Zero-Shot Reasoners* — https://arxiv.org/abs/2205.11916
* Wang et al., *Self-Consistency Improves Chain of Thought Reasoning* — https://arxiv.org/abs/2203.11171
* Yao et al., *Tree of Thoughts: Deliberate Problem Solving with LLMs* — https://arxiv.org/abs/2305.10601
* Besta et al., *Graph of Thoughts* — https://arxiv.org/abs/2308.09687
* Snell et al., *Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters* — https://arxiv.org/abs/2408.03314
* NeMo Agent Toolkit, Test Time Compute — https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/test-time-compute.html
* NeMo Agent Toolkit, Reasoning Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/reasoning-agent/reasoning-agent.html
* NeMo Agent Toolkit `ThinkingMixin` source — https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/packages/nvidia_nat_core/src/nat/data_models/thinking_mixin.py
* NIM for LLMs, Thinking Budget Control — https://docs.nvidia.com/nim/large-language-models/1.12.0/thinking-budget-control.html
* Llama-3.3-Nemotron-Super-49B-v1 model card — https://huggingface.co/nvidia/Llama-3_3-Nemotron-Super-49B-v1
* NVIDIA-Nemotron-Nano-9B-v2 model card — https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2
