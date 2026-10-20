---
id: D06-L03
title: "Two-Stage Retrieval, Permission-Aware Search and Index Freshness"
subtopics: [D6.3, D6.6, D6.11, D6.12]
minutes: 40
---
# Two-Stage Retrieval, Permission-Aware Search and Index Freshness

> After this lesson you will be able to size a retrieve-then-rerank pipeline against a latency

## Scope and prerequisites

**Prerequisites:** Candidate retrieval, vector/lexical search and identity filters. Preparatory readings: [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](02-embeddings-indexes-hybrid-search.md).

**Official study-guide objective references:** 6.1, 6.3, 6.5. **Local course tags:** D6.3, D6.6, D6.11, D6.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Two-stage retrieval and cross-encoder reranking (D6.3)
2. Metadata filtering and permission-aware retrieval (D6.6)
3. Freshness: incremental re-indexing, deletes and model changes (D6.11)
4. Provenance and citations (D6.12, applied)

## Problem and design context

A demo RAG is judged on whether it answered. A production RAG is also judged on three more
questions:
1. Did it answer *from the right documents*?
2. Did it answer *only from documents this user may see*?
3. Did it answer *from the current version*?

These are the three failure classes the exam dresses up as scenarios:
- "the answer cites last year's policy";
- "a contractor saw an HR document";
- "accuracy dropped after we upgraded the embedding model";
- "p95 latency doubled after adding a reranker".

Each one has a specific structural fix, and the distractors are usually fixes for a different
failure.

## Two-stage retrieval and cross-encoder reranking (D6.3)

**Bi-encoders** (embedding models) encode the query and each passage *independently*. That makes
retrieval over millions of vectors possible in milliseconds, but the model never sees the query
and the passage together. **Cross-encoders** (rerankers) take the *concatenated pair*
`[query, passage]` through a transformer and output a relevance score (a logit). They model the
interactions between the two texts: negation, which entity the number belongs to, whether the
passage actually answers the question. That is much more accurate, and it costs one forward pass
*per candidate* at query time, with nothing precomputable.

The solution is a funnel:

```mermaid
flowchart LR
  Q[query] --> R1["Stage 1: recall<br/>ANN (+BM25) top-N ≈ 50–200<br/>cheap, precomputed vectors"]
  R1 --> R2["Stage 2: precision<br/>cross-encoder scores N pairs<br/>keep top-k ≈ 3–10"]
  R2 --> T{"score ≥ threshold?"}
  T -- yes --> LLM[LLM context]
  T -- none pass --> A["abstain / ask to rephrase"]
```

Sizing rules:
- **The reranker can only reorder what stage 1 returned.** If the answer is not in the top-N,
  reranking cannot help. Recall@N of stage 1 is the ceiling. Increasing N raises that ceiling at
  a *linear* cost in reranker latency.
- **Reranker latency scales with N × passage length.** It is usually the most expensive
  retrieval step. Batch the pairs and put the reranker on a GPU. Reduce N before reducing k when
  you need to cut latency, and measure the recall impact.
- **Top-k to the LLM is a precision and context-budget decision.** Fewer, better chunks reduce
  cost and the "lost in the middle" effect.
- **Thresholding** reranker scores lets the system abstain when nothing is relevant, instead of
  forcing weak context into the prompt. Thresholds are model-specific and must be calibrated,
  because logits are not probabilities.
- A reranker also **merges heterogeneous candidate lists**, whether from multiple collections,
  multiple retrievers or rewritten queries, onto one comparable score scale.

Late-interaction models (ColBERT-style) sit between bi- and cross-encoders. They keep per-token
vectors and compute a cheap MaxSim at query time. You will mostly see them as an "alternative
reranker" distractor.

## Metadata filtering and permission-aware retrieval (D6.6)

Every chunk carries a **payload** in addition to its vector. Typical fields:
- `doc_id`, `source`, `page`;
- `department`, `product`, `region`, `language`;
- `valid_from` / `valid_to`, `version`;
- **`allowed_groups` / `tenant_id`**.

Retrieval then becomes *filtered nearest-neighbour search*.

**Pre-filter vs post-filter.**
- *Post-filtering* takes the top-k by similarity and then drops forbidden hits. It returns fewer
  than k results, often zero, for users with narrow access. For example, the top 10 are all HR
  documents and the engineer gets nothing. It also means forbidden content was *retrieved*: it
  sat in memory, may be logged, and depends on one later `if` for security.
- *Pre-filtering* (filtered search) restricts the candidate set before or during the ANN
  traversal. Every result returned is permitted, and k results come back if k exist.
- Vector engines implement filtered search natively: Milvus boolean expressions,
  Elasticsearch filter clauses, cuVS CAGRA filtered search. For very selective filters, engines
  may switch to brute force over the small filtered subset.

**Where the ACL comes from.**
- Sync permissions from the source systems (SharePoint, Confluence, Drive, Git) at ingest, and
  store them on every chunk of the document.
- At query time, derive the user's groups from their **authenticated identity**, via the
  token/OIDC claims passed through the agent. Never take them from the prompt or from an LLM
  tool argument the model can choose.
- An ACL change must propagate to the chunks quickly. It is a metadata update, not a re-embed.

**Isolation levels for multi-tenancy.**

| Level | How | Strength |
|---|---|---|
| Per-chunk ACL filter | One collection, `allowed_groups` payload + mandatory filter | Flexible sharing. Relies on correct filter injection. |
| Partition / partition key per tenant | Engine routes queries to the tenant's partition | Physical separation of search space. Efficient. |
| Collection / database per tenant | Separate indexes and credentials | Strongest isolation, highest overhead |

**Self-querying / filter generation.** An LLM can translate "policies from 2025 about travel"
into a metadata filter. This is useful for *relevance* filters such as date or category. It must
**never** be the mechanism for *security* filters. The ACL filter is appended by trusted code.

## Freshness: incremental re-indexing, deletes and model changes (D6.11)

The index is a derived copy of the sources, and it goes stale in four ways:

1. **Content changed.** Detect it with a content hash, source `etag`/`last_modified`, or CDC
   events. Re-chunk and re-embed only the changed documents, and **delete the old chunks
   first**. Otherwise the old and new versions both answer.
2. **Metadata/ACL changed.** Update the payload in place, without re-embedding.
3. **Document deleted at the source.** The most commonly forgotten case. A sync that only
   upserts never removes anything.
   - Reconcile the index's doc IDs against the source's list, or consume delete events.
   - Legal erasure (GDPR) additionally requires purging caches, memories and backups within the
     policy window (D9.5).
4. **Embedding model changed.** Old and new vectors are **not comparable**, even at the same
   dimension.
   - You must re-embed the entire corpus with the new model and query with the same model.
   - Do it blue/green: build a new collection, validate recall on a golden query set, switch an
     alias, then drop the old collection.
   - Record `embed_model` (and version) on every vector so mixed indexes are detectable.
   - Changing chunking or extraction settings also requires a rebuild, because the chunk
     boundaries differ.

Also plan for:
- **Idempotency**: re-running a sync must not duplicate chunks. Deterministic chunk IDs
  (`doc_id#n`) plus upsert semantics handle this.
- **Index maintenance**: graph indexes (HNSW) degrade with many deletes and tombstones until
  compaction or rebuild. IVF centroids drift as the data distribution changes, so retrain
  periodically.
- **Temporal validity**: store `valid_from`/`valid_to` or `version` and filter to current by
  default, so superseded policies stop answering even before they are deleted.

## Provenance and citations (D6.12, applied)

Carry `doc_id`, `chunk_id`, source URI and page through retrieval, reranking and generation.
Ask the LLM to cite by chunk ID, and render citations from the payload rather than from
model-generated URLs. Provenance also lets you delete, audit and debug.

## Implementation walkthrough

Two-stage retrieval against a reranking NIM (`POST /v1/ranking`), the same shape as Lab 2's
`NIMReranker`:

```python
candidates = hybrid_search(query, top_n=100, filter=acl_filter(user))      # stage 1, pre-filtered
resp = httpx.post(f"{RERANK_URL}/v1/ranking", json={
    "model": "nvidia/llama-nemotron-rerank-1b-v2",
    "query": {"text": query},
    "passages": [{"text": c.text} for c in candidates],
    "truncate": "END"}).json()
ranked = [(candidates[r["index"]], r["logit"]) for r in resp["rankings"]]   # sorted by logit
context = [c for c, s in ranked[:10] if s >= THRESHOLD]                     # may be empty -> abstain
```

A permission filter injected by trusted code (Milvus-style expression). It is never generated
by the LLM:

```python
groups = identity_provider.groups_for(request.user_token)          # from auth, not from the prompt
security = f'ARRAY_CONTAINS_ANY(allowed_groups, {json.dumps(groups)})'
relevance = llm_filter_or_none(question)                           # optional, e.g. 'year >= 2025'
expr = security if not relevance else f"({security}) and ({relevance})"
hits = collection.search(qvec, "embedding", search_params, limit=100, expr=expr)
```

Incremental sync with deletes (Lab 3):

```python
for doc in source.list_documents():
    status = index.upsert(doc)        # added | updated | metadata_updated | unchanged | duplicate
for gone in index.known_ids() - {d.doc_id for d in source.list_documents()}:
    index.delete(gone)                # source deletions propagate
```

## NVIDIA implementation

- **NeMo Retriever reranking NIMs**:
  - Models in the current support matrix: `nvidia/llama-nemotron-rerank-1b-v2`,
    `nvidia/llama-nemotron-rerank-500m-v2` and the multimodal `nvidia/llama-nemotron-rerank-vl-1b-v2`.
  - Older material uses names such as `nvidia/llama-3.2-nv-rerankqa-1b-v2` and
    `nv-rerankqa-mistral-4b-v3`.
  - Endpoint: `POST /v1/ranking` with `{"model", "query": {"text"}, "passages": [{"text"}], "truncate"}`.
    `truncate` is `NONE` (default) or `END`.
  - Response: `rankings` of `{index, logit}` sorted by logit.
  - The docs list up to 512 passages per request.
  - The optimized profiles handle 8192 tokens per query+passage pair. Truncation cuts from the
    passage end.
- **NVIDIA RAG Blueprint retrieval defaults** (best-practices doc and compose file):
  - `ENABLE_RERANKER=true`.
  - `VECTOR_DB_TOPK` 100: the candidates from the vector DB.
  - `APP_RETRIEVER_TOPK` / reranker top-k 10: the chunks passed to the LLM.
  - `RERANKER_SCORE_THRESHOLD` 0.0. The docs suggest 0.3–0.5 to drop low-relevance chunks and
    warn that too high a value can leave no context.
  - **Multi-collection retrieval requires the reranker**, because it is what makes chunks from
    different collections comparable. It is limited to 5 collections per query.
- **Metadata in the RAG Blueprint**:
  - Custom metadata is declared with a `metadata_schema` at collection creation and stored as
    `content_metadata`.
  - Queries accept a `filter_expr`. On Milvus it is a string such as
    `content_metadata["category"] == "technical"`. On Elasticsearch it is a list of Query DSL clauses.
  - An optional **filter expression generator** (`ENABLE_FILTER_GENERATOR`) turns natural
    language into filters. Use it for relevance filters, not for security.
  - With Milvus, the servers can forward a per-request VDB auth token (`Authorization` header),
    so the vector DB can enforce the caller's own permissions.
- **Ingestion lifecycle**:
  - The Blueprint's ingestor exposes upload, update and delete operations on documents in a
    collection (`upload_documents`, `update_documents`, `delete_documents` in its Python client).
  - The **embedding model is configured per deployment**. Changing it means re-ingesting the
    collections.
- **cuVS / GPU indexes** make full rebuilds (after a model change or heavy deletes) much faster,
  which makes blue/green re-embedding operationally practical.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| No reranker | Tight latency, stage 1 already precise, simple corpora | Answers need fine-grained relevance (negations, entity/number binding) | Lowest |
| Cross-encoder rerank of top-N | Most enterprise RAG. Merging multiple collections or queries. | Sub-50 ms end-to-end budgets without GPU headroom | ~Linear in N × passage length. GPU recommended. |
| Larger N (e.g. 100 → 200) | Stage-1 recall@N is the bottleneck | Reranker latency already at budget | +Linear reranker cost |
| Reranker score threshold | Abstaining is better than weak context (regulated domains) | Uncalibrated scores | Free at runtime. Needs calibration. |
| Post-filtering | Never for security. Tolerable only for soft relevance filters with generous over-fetch. | Any ACL enforcement | Cheap but lossy |
| Pre-filter / filtered ANN | ACLs, tenant isolation, date/version constraints | — | Engine-dependent. Very selective filters may fall back to brute force. |
| Partition or collection per tenant | Strict tenant isolation, noisy-neighbour concerns | Thousands of tiny tenants (overhead) | More indexes to operate |
| Incremental hash-based sync | Frequently changing sources | Chunking or model change (full rebuild required) | Proportional to change volume |
| Blue/green full re-embed | Embedding model or chunking change | — | Full corpus embedding cost. Temporary 2× storage. |

## Exam distinctions

- *"Add a reranker to fix documents that are never retrieved."* A reranker reorders
  candidates. If recall@N is the problem, raise N, add hybrid search or fix chunking and
  embeddings.
- *"Rerank the whole corpus for maximum accuracy."* Cross-encoders are per-pair and cannot be
  precomputed. They are a second stage over tens to hundreds of candidates.
- *"Filter retrieved results by the user's permissions before sending them to the LLM"* (as the
  only control). That is post-filtering: results are starved, and forbidden content was already
  retrieved. Filter inside the search on a server-side identity.
- *"Let the LLM produce the permission filter from the user's request."* Prompt injection could
  widen access. Security filters come from authenticated identity in trusted code.
- *"After upgrading the embedding model, re-embed only new documents."* That mixes vector spaces
  and breaks similarity for the old corpus. Re-embed everything, blue/green.
- *"Re-running ingestion keeps the index fresh."* Upsert-only pipelines never delete. Reconcile
  deletions and use deterministic chunk IDs.
- *"An ACL change requires re-embedding."* It is a payload update. Content is unchanged, so the
  vectors are too.
- *"Reranker logits are probabilities, so 0.5 is a universal threshold."* Calibrate the
  threshold per model on labelled pairs.

## Technical self-assessment

1. Your RAG merges results from a "policies" and a "tickets" collection. Their raw similarity
   scores are not comparable, and answers are dominated by one collection. What component fixes
   this, and what constraint does the NVIDIA RAG Blueprint place on it?
   <details><summary>Answer</summary>A cross-encoder reranker over the union of candidates. It scores every (query, chunk) pair on one scale, so collections become comparable. The Blueprint requires reranking to be enabled for multi-collection retrieval and supports up to 5 collections per query.</details>
2. After an org change, contractors lost access to a Confluence space, but the RAG assistant
   still quotes it to them. The nightly sync compares content hashes only. What is wrong, and
   what is the cheapest correct fix?
   <details><summary>Answer</summary>The sync ignores metadata/ACL changes because the content hash did not change, so the chunk payloads still carry the old <code>allowed_groups</code>. Hash ACLs and metadata separately, and on an ACL-only change update the payload of all the document's chunks in place (no re-embedding). Also make sure the query-time filter uses groups from the authenticated identity, and consider event-driven permission sync for faster propagation.</details>
3. Retrieval recall@100 is 0.95, but answer accuracy is poor and p95 latency is already at budget
   with N=100 reranked. Which knob do you turn first?
   <details><summary>Answer</summary>Keep the reranker, because precision is the issue and recall is fine. Reduce N (e.g. to 40–50) if recall@50 stays close to recall@100, which frees latency. Consider a smaller reranker (e.g. a 500M variant), batching, or a dedicated GPU. Tune top-k and add a calibrated score threshold so the LLM gets fewer, better chunks. Do not add more retrieval stages that increase latency.</details>

## Applied exam analysis

**Existing course bank Q25 · D6.6.** NeMo Retriever embedding and reranking NIMs sit behind a shared search API. Which component must decide whether a caller may read a document?

- **A.** The embedding vector dimension
- **B.** The NIM model profile
- **C.** The reranker’s highest relevance score
- **D.** Authenticated data access before the NIM model stages

**Answer: D.** NIMs provide model capabilities, not a replacement for the application’s document ACL enforcement. Filter authorized candidates before exposing their text to downstream services.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Vector shape does not encode an enforceable access decision.
- **B:** GPU/profile compatibility is not document authorization.
- **C:** Relevance is not permission.

## References

- NeMo Retriever text reranking NIM, using the API (`/v1/ranking`): https://docs.nvidia.com/nim/nemo-retriever/text-reranking/latest/using-reranking.html
- NeMo Retriever text reranking NIM, support matrix: https://docs.nvidia.com/nim/nemo-retriever/text-reranking/latest/support-matrix.html
- RAG Blueprint best practices (VDB top-k, reranker top-k, threshold): https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/accuracy_perf.md
- RAG Blueprint multi-collection retrieval: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/multi-collection-retrieval.md
- RAG Blueprint custom metadata and filter expressions: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/custom-metadata.md
- Milvus filtered search: https://milvus.io/docs/filtered-search.md
- Milvus multi-tenancy strategies: https://milvus.io/docs/multi_tenancy.md
- Nogueira & Cho, "Passage Re-ranking with BERT" (cross-encoder reranking): https://arxiv.org/abs/1901.04085
- Khattab & Zaharia, "ColBERT" (late interaction): https://arxiv.org/abs/2004.12832
