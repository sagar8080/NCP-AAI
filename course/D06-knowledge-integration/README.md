---
id: D06
domain: D6
title: "Knowledge Integration and Data Handling"
weight: 10
hours: 7
---
# D6 · Knowledge Integration and Data Handling

## Domain structure: Knowledge ingestion, retrieval and evidence use

**Prerequisites:** Source metadata; document structure; embeddings; relational data.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Ingestion | ETL; multimodal extraction; chunking; dedupe; PII handling; provenance | Preserve semantic and structural relationships before embedding. |
| Candidate retrieval | Query/passage embeddings; flat/HNSW/IVF; BM25; RRF; cuVS | Balance recall, latency, index memory and exact-term matching. |
| Evidence governance | Cross-encoder reranking; ACLs; metadata filters; incremental updates | Control which candidates are relevant, authorized and current. |
| Reasoning over evidence | Agentic/corrective RAG; GraphRAG; schema-grounded text-to-SQL | Choose passage search, traversal or aggregation from the information need. |

```mermaid
flowchart LR
  Source["Documents / tables / media"] --> ETL["Extract + normalize + provenance"]
  ETL --> Index["Chunk + embed + index"]
  Query["Query + trusted identity"] --> Search["Hybrid candidates + ACLs"]
  Index --> Search
  Search --> Rerank["Cross-encoder reranking"]
  Rerank --> Context["Current supporting context"]
  Context --> Answer["Grounded answer + citations"]
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=9). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 6.1 | [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](lessons/02-embeddings-indexes-hybrid-search.md); [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](lessons/03-reranking-permissions-freshness.md); [D06-L04 · Agentic RAG, GraphRAG and Text-to-SQL](lessons/04-agentic-rag-graphrag-text-to-sql.md) |
| 6.2 | [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](lessons/02-embeddings-indexes-hybrid-search.md) |
| 6.3 | [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](lessons/01-ingestion-chunking-data-quality.md); [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](lessons/03-reranking-permissions-freshness.md) |
| 6.4 | [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](lessons/01-ingestion-chunking-data-quality.md) |
| 6.5 | [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](lessons/03-reranking-permissions-freshness.md); [D06-L04 · Agentic RAG, GraphRAG and Text-to-SQL](lessons/04-agentic-rag-graphrag-text-to-sql.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D6.7, D6.1, D6.12 | [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](lessons/01-ingestion-chunking-data-quality.md) |
| D6.2, D6.5, D6.4 | [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](lessons/02-embeddings-indexes-hybrid-search.md) |
| D6.3, D6.6, D6.11, D6.12 | [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](lessons/03-reranking-permissions-freshness.md) |
| D6.8, D6.9, D6.10 | [D06-L04 · Agentic RAG, GraphRAG and Text-to-SQL](lessons/04-agentic-rag-graphrag-text-to-sql.md) |

## Learning objectives

- Choose an extraction path for PDFs, tables, charts and images, and explain what NeMo Retriever extraction produces and what it does not do (D6.7).
- Pick fixed, recursive, semantic, structure-aware or parent-child chunking and set size and overlap against the embedding model's token limit, justified by a hit-rate measurement (D6.1).
- Call asymmetric embedding NIMs correctly (`input_type`, `truncate`, `dimensions`) and choose a model by dimension, context length, language and domain fit (D6.2).
- Select flat, HNSW, IVF-Flat/PQ or CAGRA indexes by scale, recall, memory and hardware, and tune the recall-latency knob of each (D6.5).
- Implement BM25 and fuse it with dense retrieval using RRF or weighted fusion, and recognise which query failures hybrid search fixes (D6.4).
- Size a two-stage retrieve-then-rerank funnel (candidate N, final k, score threshold) against a latency budget, and explain the recall ceiling (D6.3).
- Enforce document-level permissions and metadata constraints as pre-filters derived from authenticated identity, and choose a tenant-isolation level (D6.6).
- Keep an index fresh: hash-based incremental sync, source deletions, metadata-only updates, and full blue/green re-embedding after a model change (D6.11).
- Apply dedupe, PII redaction before indexing, and provenance for citations and erasure (D6.12).
- Decide between fixed RAG, agentic RAG (rewrite, decompose, corrective/self-reflective loops), GraphRAG and text-to-SQL, and build a read-only SQL tool with schema grounding and defense in depth (D6.8, D6.9, D6.10).

## Lessons and reading order

1. [Ingestion: Multimodal Extraction, Chunking and Data Quality](lessons/01-ingestion-chunking-data-quality.md) (40 min, D6.7, D6.1, D6.12)
2. [Embeddings, Vector Indexes and Hybrid Search](lessons/02-embeddings-indexes-hybrid-search.md) (40 min, D6.2, D6.5, D6.4)
3. [Two-Stage Retrieval, Permission-Aware Search and Index Freshness](lessons/03-reranking-permissions-freshness.md) (40 min, D6.3, D6.6, D6.11, D6.12)
4. [Agentic RAG, GraphRAG and Text-to-SQL](lessons/04-agentic-rag-graphrag-text-to-sql.md) (45 min, D6.8, D6.9, D6.10)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NVIDIA RAG Blueprint: https://github.com/NVIDIA-AI-Blueprints/rag
- RAG Blueprint best-practice settings: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/accuracy_perf.md
- RAG Blueprint hybrid search: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/hybrid_search.md
- NeMo Retriever extraction (Library) overview: https://docs.nvidia.com/nemo/retriever/latest/extraction/overview/
- NeMo Retriever text embedding NIM: https://docs.nvidia.com/nim/nemo-retriever/text-embedding/latest/reference.html
- NeMo Retriever text reranking NIM: https://docs.nvidia.com/nim/nemo-retriever/text-reranking/latest/using-reranking.html
- cuVS CAGRA: https://docs.rapids.ai/api/cuvs/stable/neighbors/cagra/
- Milvus GPU indexes: https://milvus.io/docs/gpu_index.md
- AI-Q Research Assistant Blueprint: https://github.com/NVIDIA-AI-Blueprints/aiq-research-assistant
- Edge et al., GraphRAG: https://arxiv.org/abs/2404.16130
