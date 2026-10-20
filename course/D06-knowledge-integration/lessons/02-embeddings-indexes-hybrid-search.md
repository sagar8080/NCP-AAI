---
id: D06-L02
title: "Embeddings, Vector Indexes and Hybrid Search"
subtopics: [D6.2, D6.5, D6.4]
minutes: 40
---
# Embeddings, Vector Indexes and Hybrid Search

> After this lesson you will be able to choose an embedding model and use it correctly

## Scope and prerequisites

**Prerequisites:** Chunks, embedding vectors, similarity and corpus metadata. Preparatory readings: [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](01-ingestion-chunking-data-quality.md).

**Official study-guide objective references:** 6.1, 6.2. **Local course tags:** D6.2, D6.5, D6.4. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Embedding models (D6.2)
2. Vector indexes (D6.5)
3. Hybrid search (D6.4)

## Problem and design context

First-stage retrieval sets the recall ceiling for everything downstream. A reranker, a
guardrail or a better LLM cannot use a passage that was never retrieved. The exam probes three
levers:
1. **Representation**: which embedding model, which dimension, and how it is called.
2. **Search structure**: exact vs approximate nearest neighbour, CPU vs GPU.
3. **Signal mix**: dense only, or dense + lexical.

Most wrong options in this area are real techniques applied to the wrong symptom.

## Embedding models (D6.2)

A bi-encoder maps a text to a fixed-length vector, so that relevant pairs have a high cosine or
dot-product similarity. The properties that matter:

- **Symmetric vs asymmetric.**
  - Symmetric models embed any two texts the same way. Use them for similarity or dedupe.
  - Asymmetric retrieval models are trained on *(short question, long passage)* pairs. They
    expect you to say which side you are embedding, either with a prefix (the E5 family's
    `query:` / `passage:`) or with an API parameter.
  - Embedding the question as a passage, or the corpus as queries, degrades retrieval
    silently. Nothing errors.
- **Dimension.** Higher dimensions can encode more, and they cost memory linearly: 1M × 1024 ×
  float32 ≈ 4 GB before index overhead.
  - **Matryoshka**-trained models (dynamic embeddings) let you truncate vectors to a smaller
    dimension (e.g. 2048 → 384) with graceful quality loss. That trades a little recall for
    memory and speed.
  - You cannot mix dimensions in one index. You also cannot compare vectors from two different
    models, even when their dimensions match.
- **Max input length.** Tokens beyond it are truncated or rejected. This bounds chunk size
  (Lesson 1).
- **Domain fit and language.** A general web-trained model can underperform on legal, biomedical,
  code or non-English corpora.
  - Leaderboards such as MTEB and BEIR are only a *shortlist*.
  - Decide on recall@k and nDCG measured on your own labelled queries (D3.4).
  - Fine-tuning an embedder on in-domain pairs is the heavy lever.
- **Normalisation and metric.** With L2-normalised vectors, cosine similarity equals the dot
  product (inner product). Configure the index metric to match the model card: `COSINE`/`IP`
  vs `L2`.

## Vector indexes (D6.5)

Nearest-neighbour search over N vectors of dimension d:

| Index | Idea | Recall | Build | Query | Memory | Notes |
|---|---|---|---|---|---|---|
| **Flat / brute force** | Compare against every vector | Exact (100%) | None | O(N·d), GPU-friendly | 1× vectors | The ground truth. Fine up to ~10⁵–10⁶ vectors on GPU, or for small filtered subsets. |
| **IVF-Flat** | k-means into `nlist` cells, search `nprobe` nearest cells | Tunable via `nprobe` | Train k-means | ~N·nprobe/nlist | ~1× | Needs representative training data. Recall drops if the data drifts from the centroids. |
| **IVF-PQ** | IVF + product quantisation (compressed codes) | Lower, often refined by re-ranking with full vectors | Train k-means + codebooks | Very fast | Much smaller than 1× | For billion-scale, memory-bound deployments |
| **HNSW** | Multi-layer proximity graph, greedy descent (`M`, `efConstruction`, `ef`) | High, tunable via `ef` | Slow, incremental inserts OK | Low latency on CPU | 1× + graph links | The CPU workhorse. Deletes degrade it until rebuild. |
| **CAGRA** (cuVS) | GPU-native proximity graph (kNN graph, then pruned) | High, tunable (`itopk_size`, `search_width`) | Fast on GPU | Very high throughput, especially for batched queries | ~1.8× raw data in Milvus GPU_CAGRA | Can be exported to HNSW for CPU serving |

Every ANN index trades **recall vs latency vs memory vs build time**. You tune one knob at
query time (`ef`, `nprobe`, `itopk_size`) and measure recall@k against a flat baseline on a
sample of queries.

```text
   HNSW (CPU)                                  CAGRA (GPU)
   layer 2:  o-----------o                     single fixed-degree graph, every node has
   layer 1:  o---o----o--o---o                 exactly graph_degree out-edges (GPU-regular),
   layer 0:  o-o-o-o-o-o-o-o-o-o-o             searched by many threads in parallel:
   greedy descent from the top layer           keep itopk_size best candidates, expand
   (one query ~ one thread)                    search_width nodes per iteration
```

## Hybrid search (D6.4)

Dense retrieval matches *meaning*. It is weak on exact tokens it has rarely seen: part numbers
(`NX-7Q2`), error codes (`E1043`), rare names, fresh jargon, negations. Sparse lexical retrieval
matches *terms* and handles those well, while it misses paraphrases ("recover my login secret"
vs "password reset").

**BM25** scores a document for query terms *t*:

```text
score(q,d) = Σ_t  idf(t) · tf(t,d)·(k1+1) / ( tf(t,d) + k1·(1 − b + b·|d|/avgdl) )
idf(t)     = ln( (N − df(t) + 0.5)/(df(t) + 0.5) + 1 )
```
- **k1** (≈1.2–2.0) sets how quickly repeated terms stop adding score (saturation).
- **b** (≈0.75) sets how much long documents are penalised.
- Learned sparse models (SPLADE-style) keep the inverted-index mechanics but learn the term
  weights, including expansion terms.

**Fusion.** The two retrievers produce scores on incompatible scales: BM25 is unbounded and
corpus-dependent, while cosine lies in [−1, 1]. Two options:

- **Reciprocal Rank Fusion (RRF)**: `score(d) = Σ_i 1/(k + rank_i(d))`, with k typically 60.
  - It uses only ranks, so no normalisation or tuning is needed.
  - Documents that *both* retrievers like rise above a document that only one ranks first.
  - It is robust and the common default.
- **Weighted fusion**: normalise each list (e.g. min-max), then take `α·dense + (1−α)·sparse`.
  - It is tunable to the corpus, but α must be tuned on labelled queries.
  - Normalisation is sensitive to outliers and to the depth of each list.

```mermaid
flowchart LR
  Q[query] --> S[BM25 / sparse<br/>top-N]
  Q --> D[dense ANN<br/>input_type=query<br/>top-N]
  S --> F[RRF or weighted fusion]
  D --> F
  F --> C[top-C candidates] --> R[cross-encoder rerank<br/>Lesson 3] --> K[top-k to LLM]
```

## Implementation walkthrough

Calling an asymmetric embedding NIM (OpenAI-compatible `/v1/embeddings`). This is what
`labs_common.llm.NIMEmbedder` does:

```python
from openai import OpenAI
client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=NVIDIA_API_KEY)

passages = client.embeddings.create(
    model="nvidia/nv-embedqa-e5-v5", input=chunks,
    extra_body={"input_type": "passage", "truncate": "END"})     # at INDEX time
query = client.embeddings.create(
    model="nvidia/nv-embedqa-e5-v5", input=[question],
    extra_body={"input_type": "query", "truncate": "END"})       # at SEARCH time
```

RRF in a few lines (Lab 2):

```python
def rrf(rankings, k=60):
    fused = {}
    for ranking in rankings:                       # e.g. [bm25_ids, dense_ids]
        for rank, doc in enumerate(ranking, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda x: -x[1])
```

A Milvus GPU index definition (pymilvus-style parameters):

```python
index_params = {"index_type": "GPU_CAGRA", "metric_type": "IP",
                "params": {"intermediate_graph_degree": 64, "graph_degree": 32,
                           "build_algo": "IVF_PQ"}}
search_params = {"params": {"itopk_size": 128, "search_width": 4}}
```

## NVIDIA implementation

- **NeMo Retriever embedding NIMs** expose the OpenAI-compatible `/v1/embeddings` endpoint with
  NVIDIA extensions:
  - `input_type`: `query` or `passage`. It is required for asymmetric models.
  - `truncate`: `NONE`, `START` or `END`.
  - `dimensions`, on models that support dynamic (Matryoshka) embeddings.
  - `encoding_format`: `float` or `base64`.

  Models in the current support matrix include:

  | Model | Dimension | Max tokens | Notes |
  |---|---|---|---|
  | `nvidia/nv-embedqa-e5-v5` | 1024 | 512 | |
  | `nvidia/llama-nemotron-embed-1b-v2` | 2048 | 8192 | Dynamic dimensions. Renamed from `llama-3.2-nv-embedqa-1b-v2` in embedding NIM 1.13.0; older exam material may use the old name. |
  | `nvidia/llama-nemotron-embed-vl-1b-v2` | 2048 | 2048 | Multimodal: image + text, dynamic dimensions |
  | `baai/bge-m3` | 1024 | 8192 | Multilingual |
- **cuVS** (RAPIDS) is NVIDIA's GPU vector-search library. It implements CAGRA, IVF-Flat,
  IVF-PQ and brute force.
  - CAGRA builds a kNN graph (with IVF-PQ or NN-descent), then prunes it.
  - Search is tuned mainly with `itopk_size`, plus `search_width` and `max_iterations`.
  - CAGRA supports filtered search.
  - A CAGRA graph can be converted to an **HNSW** graph, so the GPU builds the index and CPUs
    serve it.
- **Milvus GPU indexes** (built on cuVS/RAFT): `GPU_CAGRA`, `GPU_IVF_FLAT`, `GPU_IVF_PQ`,
  `GPU_BRUTE_FORCE`.
  - The Milvus docs note top-K limits (e.g. `limit` ≤ 1024 for GPU_CAGRA and GPU_IVF_PQ;
    GPU_IVF_FLAT has its own, version-dependent limit).
  - GPU memory is roughly 1.8× the raw data for CAGRA and 1× for IVF-Flat or brute force.
  - `adapt_for_cpu` builds on GPU and searches on CPU. Searches then require the `ef` parameter.
- **NVIDIA RAG Blueprint**:
  - Vector store: the current README lists Elasticsearch as the default and Milvus as the
    GPU-accelerated alternative, both integrated with cuVS. Earlier releases defaulted to
    Milvus, so check the release you deploy.
  - Milvus index type: the compose default is `APP_VECTORSTORE_INDEXTYPE=GPU_CAGRA`.
  - `APP_VECTORSTORE_ENABLEGPUINDEX` and `APP_VECTORSTORE_ENABLEGPUSEARCH` choose GPU build
    and/or GPU search.
  - Hybrid search is enabled with `APP_VECTORSTORE_SEARCHTYPE=hybrid` (default `dense`). It
    combines dense and sparse (BM25-style) retrieval.
  - The ranker defaults to **RRF**. `APP_VECTORSTORE_RANKER_TYPE=weighted` with
    `APP_VECTORSTORE_DENSE_WEIGHT` / `APP_VECTORSTORE_SPARSE_WEIGHT` switches to weighted fusion.
  - The docs note that RRF is not available in open-source Elasticsearch, so use weighted there.
  - Hybrid "can induce higher latency for large number of documents".

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Asymmetric retrieval embedder (query/passage) | Question → passage search, the usual RAG case | Symmetric tasks (dedupe, clustering), unless the model card says otherwise | Same as symmetric. Just call it correctly. |
| Large-dim model (e.g. 2048) | Quality-critical, moderate corpus | Memory-bound billion scale | Linear memory and bandwidth |
| Matryoshka reduced dim | Memory or latency pressure, model supports it | Model not trained for it (plain truncation hurts) | Big memory saving, small recall loss |
| Flat / brute force | < ~1M vectors on GPU, small filtered subsets, ground-truth eval | Large N with tight CPU latency | Exact. Linear scan. |
| HNSW | CPU serving, frequent inserts, low-latency single queries | Heavy deletes without rebuilds, very large N in RAM | High RAM (graph). Slow build. |
| IVF-PQ | Very large N, memory-bound | Highest-recall needs without a refine step | Smallest memory. Lower recall. |
| CAGRA (cuVS) | GPU available, high QPS / batched queries, fast (re)builds | No GPU. Very small collections. Top-K > engine limit. | GPU memory ~1.8× data. Highest throughput. |
| Dense only | Paraphrase-heavy natural-language queries | IDs, codes, names, rare jargon | One ANN query |
| Hybrid + RRF | Mixed query styles, enterprise docs with identifiers | Latency budget cannot afford two retrievals | Two retrievals + fusion. Tuning-free. |
| Hybrid + weighted | You have labelled queries to tune α | No eval set | Same, plus tuning effort |

## Exam distinctions

- *"Embed queries and passages the same way."* For asymmetric NeMo Retriever embedders, the
  query must use `input_type="query"` and the corpus `"passage"`. Swapping them degrades recall
  with no error.
- *"Switching to a better embedding model only requires re-embedding new documents."* Vectors
  from different models live in different spaces, even at the same dimension. Re-embed the whole
  corpus (Lesson 3).
- *"HNSW gives exact results."* It is approximate. Only flat or brute force is exact. Measure
  recall against a flat baseline when tuning `ef`, `nprobe` or `itopk_size`.
- *"Weighted fusion of raw BM25 and cosine scores is fine."* The scales are incompatible.
  Either normalise first or use RRF, which only uses ranks.
- *"Hybrid search fixes paraphrase misses."* The *dense* side handles paraphrases. BM25 adds
  exact-term matching (codes, names). Diagnose which failure you have.
- *"CAGRA means you must also search on GPU."* cuVS can convert CAGRA to HNSW for CPU search,
  and Milvus `adapt_for_cpu` does GPU build with CPU search.
- *"More dimensions always means better retrieval."* Domain fit and training matter more. Also,
  memory and latency grow linearly with dimension.
- *"RRF's k is a top-k cutoff."* It is a smoothing constant in the denominator (typically 60).
  It controls how much rank 1 dominates rank 2.

## Technical self-assessment

1. A support bot retrieves well for "my VPN keeps dropping" but misses "E1043 on startup",
   although the KB article titled "E1043" exists. What is the minimal fix, and how do you
   enable it in the NVIDIA RAG Blueprint?
   <details><summary>Answer</summary>Add lexical retrieval and fuse it with dense, i.e. hybrid search with RRF. Dense embeddings represent rare codes poorly; BM25's idf rewards the exact rare token. In the Blueprint, set <code>APP_VECTORSTORE_SEARCHTYPE=hybrid</code> (the ranker defaults to RRF; use <code>weighted</code> with dense/sparse weights if you have labelled queries to tune, or on open-source Elasticsearch).</details>
2. 200M vectors, 1024-d, a p95 target of 20 ms at high QPS, and GPUs available for serving.
   Which index family, and what do you tune to trade recall for latency?
   <details><summary>Answer</summary>A GPU ANN index: CAGRA via cuVS/Milvus <code>GPU_CAGRA</code> if the ~1.8× memory fits, otherwise IVF-PQ (GPU_IVF_PQ) for compression, possibly with refinement. Tune the search-time knobs (<code>itopk_size</code>/<code>search_width</code> for CAGRA, <code>nprobe</code> for IVF) while measuring recall@k against a brute-force baseline on sampled queries. Batch queries to exploit GPU throughput.</details>
3. Why can RRF rank a document that is 2nd in both lists above one that is 1st in only one list?
   <details><summary>Answer</summary>With k=60: 1/62 + 1/62 ≈ 0.0323 versus 1/61 ≈ 0.0164. The large k flattens the difference between rank positions, so agreement across retrievers dominates a single top placement. That is desirable when each retriever has different blind spots.</details>

## Applied exam analysis

**Existing course bank Q22 · D6.2.** A team replaces its embedding model with a newer one and re-embeds the full corpus into a new index. The system uses hybrid search (BM25 plus dense retrieval, fused with RRF) and a relevance cut-off before generation. Which of the following does NOT need to be revisited as part of the migration?

- **A.** The fixed similarity-score cut-off used to decide whether any passage is relevant enough to answer
- **B.** The chunk-size limit, if the new model's maximum input length differs from the old model's
- **C.** The BM25 inverted index built from the same chunk text for the lexical half of hybrid search
- **D.** Whether queries and passages must be embedded with different input types or instruction prefixes

**Answer: C.** The BM25 index is built from token statistics of the chunk text and does not depend on the embedding model. RRF fuses ranks, so no score recalibration is needed on the lexical side. If the chunks stay the same, the BM25 index stays valid.

- **A:** Each embedding model has its own score distribution. A cut-off tuned for the old model can reject everything or admit noise with the new one.
- **B:** If the new model accepts fewer tokens, existing chunks may be truncated when embedded. Chunk size must fit the new limit.
- **D:** Asymmetric models expect specific query and passage roles or prefixes. Getting them wrong quietly degrades recall.

## References

- NeMo Retriever text embedding NIM, API reference (`input_type`, `truncate`, `dimensions`): https://docs.nvidia.com/nim/nemo-retriever/text-embedding/latest/reference.html
- NeMo Retriever text embedding NIM, support matrix: https://docs.nvidia.com/nim/nemo-retriever/text-embedding/latest/support-matrix.html
- cuVS CAGRA documentation: https://docs.rapids.ai/api/cuvs/stable/neighbors/cagra/
- Milvus GPU index (GPU_CAGRA, GPU_IVF_FLAT, GPU_IVF_PQ, GPU_BRUTE_FORCE): https://milvus.io/docs/gpu_index.md
- RAG Blueprint hybrid search: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/hybrid_search.md
- RAG Blueprint Milvus configuration (GPU index/search toggles): https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/milvus-configuration.md
- Ootomo et al., "CAGRA: Highly Parallel Graph Construction and Approximate Nearest Neighbor Search for GPUs": https://arxiv.org/abs/2308.15136
- Malkov & Yashunin, "Efficient and robust approximate nearest neighbor search using HNSW graphs": https://arxiv.org/abs/1603.09320
- Cormack, Clarke & Büttcher, "Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods" (SIGIR 2009): https://doi.org/10.1145/1571941.1572114
- Kusupati et al., "Matryoshka Representation Learning": https://arxiv.org/abs/2205.13147
- Robertson & Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond": https://doi.org/10.1561/1500000019
