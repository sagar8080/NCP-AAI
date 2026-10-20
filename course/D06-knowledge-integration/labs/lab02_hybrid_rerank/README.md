---
id: D06-LAB02
title: "Hybrid retrieval: BM25 + dense + RRF, then rerank"
subtopics: [D6.4, D6.3, D6.2, D6.5]
minutes: 60
live: optional
---
# Lab 2 · Hybrid retrieval: BM25 + dense + RRF, then rerank

## Goal
Implement Okapi BM25 from scratch, a flat dense index, Reciprocal Rank Fusion and a second-stage
reranker. Then prove three behaviours the exam keeps testing:
1. Lexical and dense retrieval each miss queries that the other one catches.
2. RRF rewards agreement between retrievers, and it needs no score normalisation.
3. A reranker can reorder candidates, but it cannot bring back a document the first stage dropped.

## Exam mapping
- "Exact part numbers and error codes are missed by semantic search." Add BM25/sparse and fuse
  the results (D6.4). The NVIDIA RAG Blueprint does this with `APP_VECTORSTORE_SEARCHTYPE=hybrid`,
  using RRF by default or a weighted ranker.
- Two-stage retrieval: retrieve wide (e.g. `VDB TOP K` = 100), rerank narrow (e.g. 10) with a
  cross-encoder such as a NeMo Retriever reranking NIM. Recall is capped by the candidate pool (D6.3).
- An asymmetric embedder needs `input_type="passage"` at index time and `"query"` at search time (D6.2).
- Flat (exact) search is the ground truth that ANN indexes such as HNSW, IVF and CAGRA approximate (D6.5).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D06-knowledge-integration/labs/lab02_hybrid_rerank
```

## Steps
1. **TODO 1a–1d `BM25`**: document frequencies, `idf = ln((N-df+0.5)/(df+0.5)+1)`, the k1/b
   scoring formula, and `search`, which returns only docs with score > 0.
2. **TODO 2a–2b `DenseIndex`**: embed the passages **once** with `input_type="passage"` and
   L2-normalise them. Embed each query with `input_type="query"`. A zero query vector returns
   no hits.
3. **TODO 3a `rrf`**: `score(d) = Σ 1/(k + rank)`, with 1-based ranks and `k=60`.
   **TODO 3b `weighted_fusion`**: min-max normalise each list, then take a weighted sum.
4. **TODO 4 `OverlapReranker.score`**: an offline stand-in for a cross-encoder that scores each
   (query, passage) pair jointly: query-term coverage + 0.5 × query-bigram coverage.
5. **TODO 5 `HybridRetriever.retrieve`**: BM25 top-N and dense top-N, then RRF, then keep
   `candidates`, then optionally rerank, then return top-k. Fill `last_trace` for debugging.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest .
python -m pytest .
PYTHONPATH=../../.. python solution.py
```
In the demo, for "reset password portal" the fused list ranks the keyword-stuffed ticket notice
(doc 7) first. The reranker promotes the real procedure (doc 1). The tests also show that with
`candidates=1` the reranker cannot fix this.

## Live mode
- Embeddings: `export NVIDIA_API_KEY=...` makes `get_embedder()` return `NIMEmbedder`, which
  sends `input_type` through `extra_body`.
- Reranking: point `NIM_RERANK_URL` at a reranking NIM, then run `python solution.py`.
  - A self-hosted NIM uses `http://localhost:8000/v1/ranking`.
  - For the hosted API, copy the invoke URL from the model page on build.nvidia.com.
  - The request body is `{"model", "query": {"text"}, "passages": [{"text"}], "truncate": "END"}`.
  - The response is `rankings: [{index, logit}]`, sorted by logit.
  - The default model is `nvidia/llama-nemotron-rerank-1b-v2`; override it with `NIM_RERANK_MODEL`.
- What to observe: the logits are unbounded, so a relevance threshold must be calibrated per
  model. The Blueprint's `RERANKER_SCORE_THRESHOLD` defaults to 0.0.

## Checkpoints
1. Why does `rrf` beat a raw score sum when one list holds BM25 scores (0–40) and the other
   holds cosines (0–1)?
2. Your p95 latency budget forces you to cut reranking cost. Is it better to shrink `candidates`
   or `k`? What does each cut do to recall and to precision?
3. Doc 7 wins BM25 even though its tf is saturated by k1. Which BM25 parameter would you change
   to penalise it, and why is that the wrong fix compared with reranking?
4. In what situation does dense retrieval return *nothing useful* while BM25 returns the exact
   answer? Name two query types.

## Stretch goals
- Add a `weighted` mode to `HybridRetriever` (dense 0.7 / sparse 0.3) and compare the rankings
  with RRF on the three demo queries.
- Replace flat dense search with a tiny IVF index: k-means into √N lists, search `nprobe` lists.
  Measure recall@5 against flat search as `nprobe` changes.
- Add an MRR@10 evaluator over a handful of labelled queries (see D3.4).
