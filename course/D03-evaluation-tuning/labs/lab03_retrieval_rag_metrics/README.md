---
id: D03-LAB03
title: "Retrieval and RAG metrics from scratch"
subtopics: [D3.3, D3.4]
minutes: 40
live: optional
---
# Lab 3 · Retrieval and RAG metrics from scratch

## Goal
Implement recall@k, precision@k, MRR, nDCG@k (graded), RAGAS-style context precision, context recall and faithfulness, then use them to tell a **retrieval** failure apart from a **generation** failure on the same question.

## Exam mapping
- Which retrieval metric answers which question: coverage (recall@k), first-hit position (MRR), graded ranking quality (nDCG). (D3.4)
- Why recall@k cannot see a reranker's improvement inside the cut-off, and nDCG/MRR can. (D3.4)
- Faithfulness/groundedness vs answer correctness vs context recall — which needs a reference answer, and which is measured against the retrieved context. (D3.3)
- Where these live on the NVIDIA stack: `nat eval` with `_type: ragas` (e.g. `ResponseGroundedness`, `ContextRelevance`, `AnswerAccuracy`) and NeMo Evaluator's retrieval/RAG flows.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 — `recall_at_k`, `precision_at_k`.** Recall divides by the number of relevant docs; precision divides by k.
2. **TODO 2 — `reciprocal_rank`, `mean_reciprocal_rank`.** 1/rank of the first relevant doc; average over queries.
3. **TODO 3 — `dcg`, `ndcg_at_k`.** Gain `2^rel − 1`, discount `log2(rank + 1)`. The ideal DCG uses the best ordering of **all judged** docs, so not retrieving a highly relevant doc is penalised.
4. **TODO 4 — `context_precision`.** Mean of precision@i over the positions i holding a relevant chunk (rewards relevant chunks first).
5. **TODO 5 — `faithfulness`, `context_recall`.** Claims of the answer (resp. of the reference answer) supported by the retrieved context, divided by the number of claims. Use the given `split_claims` and `lexical_support` (a changed number fails support).

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D03-evaluation-tuning/labs/lab03_retrieval_rag_metrics
python -m pytest D03-evaluation-tuning/labs/lab03_retrieval_rag_metrics
cd D03-evaluation-tuning/labs/lab03_retrieval_rag_metrics && PYTHONPATH=../../.. python solution.py
```

## Live mode
`llm_support(get_llm())` replaces the lexical support check with a judge prompt (`SUPPORTED`/`UNSUPPORTED`, `max_tokens=8`), which is how judge-based RAG metrics work. Observe that the judge handles paraphrase the lexical check misses, and that it occasionally marks a claim supported from world knowledge rather than the context — the reason judge prompts must say "supported **by the context**".

## Checkpoints
1. A reranker moves the only relevant doc from rank 4 to rank 1. Which of recall@5, MRR, nDCG@5 change?
2. The answer is true but faithfulness is 0.5. How is that possible, and is it a retrieval or a generation problem?
3. Which metrics in this lab need a reference answer, which need relevance labels, and which need neither?
4. Your users only read the first result. Which retrieval metric should drive tuning?

## Stretch goals
- Add MAP@k and compare it with context precision.
- Replace `lexical_support` with an embedding check using `labs_common.llm.get_embedder()` and a cosine threshold; find a paraphrase where it beats lexical and a negation where it fails.
- Build a 20-query golden set with graded labels and report mean ± bootstrap CI (see Lab 4).
