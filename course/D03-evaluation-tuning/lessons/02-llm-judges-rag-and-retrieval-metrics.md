---
id: D03-L02
title: "LLM-as-a-Judge, RAG Metrics and Retrieval Metrics"
subtopics: [D3.2, D3.3, D3.4]
minutes: 45
---
# LLM-as-a-Judge, RAG Metrics and Retrieval Metrics

> After this lesson you can design a judge that you can defend (rubric, pairwise vs pointwise, bias controls, human calibration), pick the RAG metric that localises a failure to retrieval or generation, and choose between recall@k, MRR and nDCG for a given retrieval requirement.

## Scope and prerequisites

**Prerequisites:** Task metrics; ranked retrieval; relevance labels. Preparatory readings: [D03-L01 · Trajectory vs Final-Answer Evaluation, Agent Benchmarks and pass^k](01-trajectory-evaluation-and-agent-benchmarks.md); [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](../../D06-knowledge-integration/lessons/02-embeddings-indexes-hybrid-search.md).

**Official study-guide objective references:** 3.2. **Local course tags:** D3.2, D3.3, D3.4. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. LLM-as-a-judge: modes
2. Known judge biases and their controls
3. Rubric design
4. Calibrating the judge against humans
5. RAG metrics (RAGAS-style)
6. Retrieval metrics

## Problem and design context

Most agent outputs have no exact-match answer, so teams use a second model to grade the first. That is scalable and often good — and it silently goes wrong when the judge prefers whatever is in slot A, whatever is longer, or whatever its own model family wrote. RAG agents add a second problem: when the answer is wrong you must know whether the retriever missed the evidence or the generator ignored it, because the fixes (chunking, embeddings, reranking vs prompting, model choice) are completely different. Exam scenarios typically hand you a symptom ("scores went up after we switched the judge", "answers are fluent but cite things not in the documents", "the reranker did not move recall@10") and ask for the metric or the control that settles it.

## LLM-as-a-judge: modes

| Mode | Judge sees | Output | Strengths | Weaknesses |
|---|---|---|---|---|
| **Pointwise, reference-free** | question + answer + rubric | score (e.g. 1–5 or 0–1) | cheap, one call, absolute tracking over time | scale drift, poor discrimination between close systems |
| **Pointwise, reference-based** | + gold answer | score | anchored to truth, more stable | needs a golden answer per item |
| **Pairwise** | question + answer A + answer B | A / B / tie | most sensitive for "is the candidate better than baseline?"; mirrors human preference labelling | position bias; O(pairs) calls; gives relative, not absolute, quality |

Zheng et al. (MT-Bench / Chatbot Arena paper) established that strong judges reach agreement with human experts comparable to human–human agreement, and documented the three biases below. G-Eval (Liu et al.) showed that rubric + step-by-step evaluation criteria improve correlation with humans for pointwise scoring.

## Known judge biases and their controls

| Bias | Symptom | Control |
|---|---|---|
| **Position** | prefers the answer in a fixed slot when answers are close | run both orders; accept a winner only if it survives the swap, else tie; report position consistency |
| **Verbosity** | prefers longer, more detailed-sounding answers | rubric that rewards concision and penalises padding; length-controlled comparisons; calibration against humans; swapping does **not** fix it |
| **Self-preference (self-enhancement)** | rates outputs from its own model family higher | use a judge from a different family than the candidates; ensembles of judges |
| **Format / authority** | rewards confident tone, markdown, citations that look real | reference-based grading; check citations mechanically |
| **Scale drift** | 1–5 scores inflate over time or across judge versions | pin judge model/version and prompt; anchor examples (few-shot) in the rubric |

## Rubric design

A rubric turns "is it good?" into checkable criteria: (1) decompose into independent criteria (correct, complete, grounded, concise, policy-compliant); (2) define each score level with observable conditions ("2 = at least one factual error that changes the conclusion"); (3) prefer coarse scales (binary or 3-point) for reliability — fine-grained 1–10 scales invite noise; (4) ask for brief reasoning *before* the verdict and a machine-parseable final line; (5) include one or two anchor examples per level; (6) set temperature to 0 and constrain output (structured output / guided JSON) so parsing never fails silently.

## Calibrating the judge against humans

Before a judge gates anything, label 50–200 items by humans (ideally two annotators, to know the human ceiling) and measure judge–human agreement:

- **Raw agreement** is misleading when one label dominates.
- **Cohen's kappa** corrects for chance: `κ = (p_o − p_e) / (1 − p_e)`, where `p_e` comes from each rater's label frequencies. With 80% raw agreement but both raters saying "pass" most of the time, κ can be below 0.4. Rough reading (Landis & Koch): 0.41–0.60 moderate, 0.61–0.80 substantial, above 0.80 almost perfect.
- For continuous scores use Spearman/Kendall rank correlation.
- Compare judge–human κ with human–human κ: the judge cannot be expected to beat the humans' own consistency.

Re-run calibration whenever the judge model, judge prompt or task distribution changes; judge drift is a real regression source.

## RAG metrics (RAGAS-style)

```text
           question ─────────────┐
               │                 │
               ▼                 ▼
         ┌──────────┐     ┌──────────────┐        reference answer (optional)
         │ retriever│────►│  contexts    │────┐           │
         └──────────┘     └──────────────┘    │           │
      context precision ▲   context recall ◄──┼───────────┘  (needs reference)
      context relevance │                     ▼
                        │              ┌────────────┐
                        └──────────────│  generator │──► answer
                                       └────────────┘
            faithfulness / groundedness = answer claims supported BY THE CONTEXTS
            answer relevance            = does the answer address the question
            answer correctness/accuracy = answer vs reference answer
```

| Metric | Question it answers | Needs reference? | Localises |
|---|---|---|---|
| **Faithfulness / groundedness** | Are the answer's claims supported by the retrieved context? (supported claims / total claims) | No | generation (hallucination beyond context) |
| **Answer relevance** | Does the answer address the question (not evasive, not padded)? | No | generation |
| **Context precision** | Are the relevant chunks ranked at the top of what was retrieved? | Labels or reference | retrieval ranking |
| **Context recall** | Does the retrieved context contain what the reference answer needs? | Yes | retrieval coverage |
| **Context relevance** | How relevant is the retrieved context to the question? | No (judge) | retrieval |
| **Answer correctness / accuracy** | Does the answer match the reference? | Yes | end-to-end |

Two consequences the exam likes: faithfulness is measured against the *retrieved* context, so a true statement from the model's parametric memory scores as unfaithful, and a faithful answer can still be wrong if the retrieved chunk is wrong or stale. Diagnose with the pair: **low context recall → fix retrieval; high context recall + low faithfulness → fix generation.**

## Retrieval metrics

Given a ranked list and relevance labels per query:

- **recall@k** = relevant docs in top k / all relevant docs. Coverage. Rank-blind inside the cut-off: moving the only relevant doc from rank 5 to rank 1 does not change recall@5. The right primary metric when a generator reads all k chunks and you need the evidence to be *somewhere* in them.
- **precision@k** = relevant docs in top k / k. Noise the generator must read through.
- **MRR** (mean reciprocal rank) = mean over queries of 1 / rank of the first relevant doc. Right when one good hit is enough and users/agents act on the top result (navigational queries, "find the policy document").
- **nDCG@k** = DCG / ideal DCG with graded relevance, `DCG = Σ (2^rel − 1) / log2(rank + 1)` (the original Järvelin–Kekäläinen form uses linear gain `rel` instead of `2^rel − 1`; both appear in practice, so use whichever formula a question states). Rewards putting *highly* relevant docs higher; the only one of the three that uses graded labels. Right for evaluating rerankers and multi-document answers where some docs are more useful than others.
- **MAP** — mean of average precision; rank-aware, binary relevance, multiple relevant docs.

Rule of thumb: first-stage retriever → recall@k (with k = what you pass to the reranker); reranker → nDCG@k or MRR on the reranked top-n; end-to-end RAG → context recall + faithfulness.

## Implementation walkthrough

Pairwise judge with swap debiasing (Lab 2):

```python
def judge_debiased(llm, q, ans1, ans2):
    v1 = parse_verdict(llm.chat(pairwise(q, ans1, ans2), temperature=0).content)   # 1 in slot A
    v2 = parse_verdict(llm.chat(pairwise(q, ans2, ans1), temperature=0).content)   # 2 in slot A
    l1 = {"A": "1", "B": "2"}.get(v1, "tie")
    l2 = {"A": "2", "B": "1"}.get(v2, "tie")      # un-swap
    return (l1, True) if l1 == l2 else ("tie", False)
```

A rubric prompt skeleton:

```text
You are grading an answer to a customer-support question.
Criteria (score each 0/1): CORRECT (no factual error vs the reference), COMPLETE (all sub-questions),
GROUNDED (every claim appears in CONTEXT), CONCISE (no filler; length is NOT a merit).
Think in at most 3 sentences, then output JSON: {"correct":0|1,"complete":0|1,"grounded":0|1,"concise":0|1}
```

Retrieval metrics (Lab 3):

```python
def ndcg_at_k(ranked, grades, k):
    dcg = lambda g: sum((2**x - 1) / math.log2(i + 2) for i, x in enumerate(g))
    ideal = sorted(grades.values(), reverse=True)[:k]          # ideal over ALL judged docs
    return dcg([grades.get(d, 0) for d in ranked[:k]]) / dcg(ideal)
```

## NVIDIA implementation

**`nat eval` RAG evaluators.** The `ragas` evaluator type wraps the Ragas library; the toolkit docs recommend `AnswerAccuracy` (answer vs ground truth), `ContextRelevance` (retrieved context vs question) and `ResponseGroundedness` (answer vs retrieved context) for RAG workflows — these are NVIDIA-contributed Ragas metrics, each producing a 0–1 score with a judge LLM, for which the docs recommend `max_tokens: 8`. Other Ragas metrics can be configured with kwargs, e.g. `FactualCorrectness` with `mode: precision`.

```yaml
llms:
  judge_llm:
    _type: nim
    model_name: <judge model from build.nvidia.com or your NIM>
    max_tokens: 8
eval:
  evaluators:
    accuracy:     {_type: ragas, metric: AnswerAccuracy,       llm_name: judge_llm}
    groundedness: {_type: ragas, metric: ResponseGroundedness, llm_name: judge_llm}
    relevance:    {_type: ragas, metric: ContextRelevance,     llm_name: judge_llm}
```

The Ragas NV-metric prompts are not configurable. If you need your own rubric, use the **`tunable_rag_evaluator`** (custom `judge_llm_prompt`, default scoring on coverage/correctness/relevance with `default_score_weights`, or `default_scoring: false` to supply your own) or **`langsmith_judge`** (openevals `create_llm_as_judge` with prebuilt prompts such as `correctness`, `continuous` or discrete `choices` scores, `few_shot_examples` to calibrate the judge; the judge must support structured output). Each evaluator writes `<name>_output.json` with per-item score and reasoning — the file you sample to compare with human labels.

**NeMo Evaluator microservice.** Offers evaluation flows for academic benchmarks, retrieval, RAG, agentic, LLM-as-a-judge and custom templates. Its RAG flow reports retrieval metrics computed with pytrec_eval (recall@k, nDCG@k, precision@k, MAP@k) and answer metrics computed with Ragas (faithfulness, answer relevancy, answer correctness, context precision, context recall, plus the NVIDIA judge metrics); judge-based metrics need a configured judge LLM (and embedding model where applicable).

**NeMo Retriever.** Embedding and reranking NIMs are the components these retrieval metrics tune: measure recall@k of the embedding stage at the candidate depth you pass to the reranking NIM, then nDCG/MRR after reranking.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Pointwise judge (rubric score) | tracking absolute quality over time; many systems | deciding between two close candidates | 1 call/item |
| Pairwise judge + position swap | A/B model/prompt selection | you need an absolute pass bar | 2 calls/pair |
| Reference-based judge | golden answers exist | open-ended creative tasks | 1 call/item, more stable |
| Human labels | calibrating judges, high-stakes launch decisions | per-commit CI | slow, expensive |
| Faithfulness / groundedness | hallucination beyond the documents | model is allowed to use world knowledge | judge claim-split + verify calls |
| Context recall | proving retrieval coverage | no reference answers | needs reference per item |
| recall@k | first-stage retriever, generator reads all k | measuring a reranker | trivial |
| MRR | one good top hit suffices | several docs all matter | trivial |
| nDCG@k | graded relevance, rerankers | only binary labels available (use MAP/MRR) | needs graded labels |

## Exam distinctions

- "Swap the answer order and average" fixes position bias — but it does nothing for verbosity or self-preference bias; those need rubric changes, length control and a different-family judge.
- Using the candidate model (or its family) as the judge in a model-selection bake-off.
- Reporting raw judge–human agreement instead of a chance-corrected statistic like Cohen's kappa.
- Treating faithfulness as correctness: a faithful answer can be wrong (bad chunk), and a correct answer can be unfaithful (from parametric memory).
- Expecting a reranker to improve recall@k when k covers the whole candidate set — reranking reorders; it cannot add documents. Measure nDCG/MRR.
- Choosing nDCG with only binary labels and calling it "graded"; or MRR when the answer needs *all* relevant documents.
- Assuming you can edit the prompts of the Ragas NV metrics in `nat eval`; use `tunable_rag_evaluator` or a custom/`langsmith_judge` evaluator for custom rubrics.

## Technical self-assessment

1. After switching the judge from model family X to Y, candidate X-2 drops from winning 70% to 52% of pairwise comparisons against baseline Z, while human labels on a 100-pair sample favour X-2 55% of the time. What happened?
<details><summary>Answer</summary>Most likely self-preference bias in the old judge (same family as X-2) inflated its win rate. The new judge's result is close to the human preference, so it is the better-calibrated judge; confirm with kappa against the human labels.</details>

2. A RAG agent's context recall is 0.95 but faithfulness is 0.62. Where do you invest?
<details><summary>Answer</summary>Generation: the evidence is retrieved but the answer adds unsupported claims. Tighten the prompt (answer only from context, cite chunks), consider guided output with citations, lower temperature or a stronger model — not the retriever.</details>

3. You add a cross-encoder reranker on top of 50 candidates and pass the top 5 to the LLM. Which metric shows its value and at which cut-off?
<details><summary>Answer</summary>nDCG@5 or MRR (and recall@5) on the reranked list, compared with the same metrics on the pre-rerank order. recall@50 is unchanged by reranking by construction; measure first-stage recall@50 separately to know the reranker's ceiling.</details>

## Applied exam analysis

**Existing course bank Q24 · D3.2.** Two Toolkit evaluators must use the same NIM judge deployment with different rubrics. Which configuration separates model connectivity from grading criteria?

- **A.** Store each rubric in a NIM GPU profile
- **B.** Use the NIM liveness response as the score
- **C.** Separate evaluator rubrics referencing one named judge LLM
- **D.** Set the vector database’s distance function to the rubric name

**Answer: C.** Toolkit separates LLM provider definitions from evaluators. The shared endpoint is a dependency; each evaluator owns its scoring prompt and criteria.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/evaluate.html).

- **A:** Serving profiles describe execution compatibility, not grading objectives.
- **B:** Liveness is not task evaluation.
- **D:** Vector search settings do not configure an LLM judge.

## References

- NeMo Agent Toolkit — Evaluate (ragas, trajectory, tunable_rag_evaluator, langsmith_judge): https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/docs/source/improve-workflows/evaluate.md
- NeMo microservices — RAG evaluation flow and metrics: https://docs.nvidia.com/nemo/microservices/25.9.0/evaluate/flows/rag.html
- NeMo microservices — About evaluating: https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html
- Ragas NVIDIA metrics (AnswerAccuracy, ContextRelevance, ResponseGroundedness): https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/nvidia_metrics/
- Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (2023): https://arxiv.org/abs/2306.05685
- Liu et al., *G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment* (2023): https://arxiv.org/abs/2303.16634
- Es et al., *RAGAS: Automated Evaluation of Retrieval Augmented Generation* (2023): https://arxiv.org/abs/2309.15217
- Järvelin & Kekäläinen, *Cumulated gain-based evaluation of IR techniques* (nDCG, 2002): https://dl.acm.org/doi/10.1145/582415.582418
