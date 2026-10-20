---
id: D07-L03
title: "NeMo Retriever, NVIDIA Blueprints, and cuVS/RAPIDS data acceleration"
subtopics: [D7.4, D7.5, D7.12]
minutes: 40
---
# NeMo Retriever, NVIDIA Blueprints, and cuVS/RAPIDS data acceleration

> After this lesson you will be able to map a RAG or agent requirement onto NeMo Retriever's extraction, embedding and reranking NIMs, choose the right NVIDIA Blueprint as a starting point, and decide where GPU acceleration (cuVS, cuDF) pays off in the data pipeline.

## Scope and prerequisites

**Prerequisites:** Extraction, embeddings, hybrid search and reranking. Preparatory readings: [D06-L01 · Ingestion: Multimodal Extraction, Chunking and Data Quality](../../D06-knowledge-integration/lessons/01-ingestion-chunking-data-quality.md); [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](../../D06-knowledge-integration/lessons/02-embeddings-indexes-hybrid-search.md); [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](../../D06-knowledge-integration/lessons/03-reranking-permissions-freshness.md).

**Official study-guide objective references:** 7.5. **Local course tags:** D7.4, D7.5, D7.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. NeMo Retriever: three jobs, each a set of NIMs
2. The NVIDIA RAG Blueprint
3. Other Blueprints: what each is for
4. GPU-accelerated data processing: cuVS and RAPIDS

## Problem and design context

Most agent quality problems come from the data path rather than the model: tables flattened at ingestion, the wrong embedding `input_type`, no reranker, an index that takes 30 hours to rebuild. NVIDIA packages this path as **NeMo Retriever** microservices and shows complete assemblies as **Blueprints**. The exam expects you to diagnose which stage is broken, and to know what a Blueprint gives you and what it doesn't.

## NeMo Retriever: three jobs, each a set of NIMs
| Job | What it does | NVIDIA pieces |
|---|---|---|
| **Extraction** | Splits documents into pages, classifies page elements (text, tables, charts, infographics), extracts their structure, runs OCR on scanned content, and emits a well-defined JSON schema with provenance | **NeMo Retriever extraction** (also called *NV-Ingest*; the GitHub repo is now `NVIDIA/NeMo-Retriever`), backed by NIMs such as Nemotron Page Elements, Table Structure, Graphic Elements and Nemotron OCR |
| **Embedding** | Turns chunks and queries into vectors | Embedding NIMs, e.g. `nvidia/llama-nemotron-embed-1b-v2` (text) and a `-vl-` multimodal variant |
| **Reranking** | Cross-encoder scoring of (query, passage) pairs to reorder candidates | Reranking NIMs, e.g. `nvidia/llama-nemotron-rerank-1b-v2` |

Two API details come up often:

- **Embedding NIMs are asymmetric.** Requests carry `input_type: "query"` or `"passage"` (plus a `truncate` policy). Embedding queries as passages, or the reverse, quietly degrades recall. The shared `labs_common.NIMEmbedder` sends `extra_body={"input_type": ..., "truncate": "END"}` for this reason.
- **The reranking NIM** exposes `POST /v1/ranking` with `{"model", "query": {"text"}, "passages": [{"text"}], "truncate": "END"}` and returns `{"rankings": [{"index", "logit"}]}`. `index` points back into your passage list.

## The NVIDIA RAG Blueprint
A **Blueprint** is a reference application: architecture, open-source code, NIM choices and deployment assets (Docker Compose, Helm, NIM Operator support). You fork it and adapt it. It isn't a managed product or a model. The RAG Blueprint's documented workflow:

```mermaid
flowchart LR
  D[PDFs, slides, images, audio] --> X[NeMo Retriever extraction<br/>page elements · tables · charts · OCR]
  X --> E1[Embedding NIM<br/>input_type=passage]
  E1 --> V[(Vector DB, cuVS-accelerated<br/>Elasticsearch default / Milvus)]
  Q[User query] --> G1{{optional NeMo Guardrails<br/>input}}
  G1 --> QP[query processing<br/>optional rewriting/decomposition]
  QP --> E2[Embedding NIM<br/>input_type=query] --> V
  V -->|top-k| RR[Reranking NIM] -->|top-n| LLM[LLM NIM e.g. Nemotron]
  LLM --> RF{{optional reflection<br/>+ guardrails output}} --> A[Answer + citations]
```

Blueprint features worth knowing:

- **Hybrid search** (dense + sparse) uses Reciprocal Rank Fusion by default, with weighted fusion as an option (`APP_VECTORSTORE_SEARCHTYPE="hybrid"`). The documentation warns that *existing Milvus collections created with search type `dense` won't work after switching to `hybrid`. Create a new collection and re-upload the documents.*
- **Reranking** is optional, as are **reflection** (an LLM checks the answer against the context), **guardrails** (the ContentSafety and TopicControl NIMs are listed as optional), VLM answer generation, and summarisation.
- **Agentic RAG** is a LangGraph *plan-and-execute* pipeline next to the standard chain. It covers scope discovery for ambiguous queries, parallel sub-tasks, synthesis and one optional verification pass. You enable it per request (`agentic: true` on `/v1/generate`) or for the whole deployment.
- Multi-collection search, custom metadata and filter expressions, OpenAI-compatible APIs, telemetry, and a RAGAS evaluation script are included.

## Other Blueprints: what each is for
| Blueprint | Problem it solves | Built from |
|---|---|---|
| **RAG** | Grounded Q&A over enterprise documents, including multimodal content | NeMo Retriever extraction/embedding/reranking NIMs, LLM NIM, vector DB, optional guardrails |
| **AI-Q** (research assistant) | Quick cited answers plus long-running **deep research** producing report-style, citation-backed output | **NeMo Agent Toolkit** + LangChain Deep Agents. An orchestration node classifies intent and research depth, with a shallow researcher, a deep researcher and a clarifier; it ships evaluation harnesses (e.g. DeepResearch Bench) and uses Nemotron models, web/paper search tools and an optional knowledge layer |
| **Video Search and Summarization (VSS)** | Natural-language search, Q&A, alert verification and long-video summarisation over live or recorded video | VLMs + LLMs as NIMs, real-time video intelligence microservices, downstream analytics, and a top-level agent that reaches tools through **MCP** |
| **AI Virtual Assistant for customer service** | Multi-turn customer-service assistant over structured data (orders, profiles) and unstructured data (manuals) | LangGraph orchestrator with sub-agents, text-to-SQL, NeMo Retriever NIMs, sentiment and summary analytics. **Deprecated (April 2026)** and kept for reference |
| **Data Flywheel** | Use production logs to find smaller or cheaper models that match quality | NeMo microservices: Customizer, Evaluator, Datastore, Deployment Manager (Lesson 4). **Deprecated (April 2026)** and kept for reference |

Match the task to the Blueprint on the exam. A multi-step cited report with planning and reflection is AI-Q. Q&A over PDFs and tables is RAG. Anything about camera feeds or hours of footage is VSS.

## GPU-accelerated data processing: cuVS and RAPIDS
**cuVS** (RAPIDS, `github.com/rapidsai/cuvs`) is NVIDIA's library for GPU vector search and clustering. Its algorithms:

- **CAGRA**: a GPU-native graph ANN index with very fast build and high-throughput search.
- **IVF-Flat / IVF-PQ**: inverted-file indexes, with PQ compression for large corpora.
- **Brute force**: exact search, for small sets or ground truth.
- **HNSW interop**: `cuvs.neighbors.hnsw.from_cagra` converts a CAGRA graph into an HNSW index that CPU search can serve. You build on the GPU and deploy on the CPU.

cuVS is used directly or through vector databases and libraries that integrate it. The RAG Blueprint's vector-DB layer is described as "accelerated with NVIDIA cuVS", and Milvus has a GPU-accelerated mode.

**cuDF** accelerates DataFrames. `python -m cudf.pandas script.py` (or `%load_ext cudf.pandas`) runs existing pandas code on the GPU with **zero code change** and falls back to the CPU for unsupported operations. **cudf-polars** is a GPU engine for Polars, and **cuML** provides GPU ML (clustering, UMAP, and more). In agent pipelines, these speed up ingestion-side work: parsing and joining large metadata tables, dedupe and near-duplicate detection, PII-scan bookkeeping, eval-log analytics, and clustering embeddings for topic drift. They don't speed up the LLM itself or ANN graph construction. cuVS does the latter.

## Implementation walkthrough

### Embedding and reranking calls
```python
from openai import OpenAI
c = OpenAI(base_url="http://localhost:8000/v1", api_key="unused")
docs = c.embeddings.create(model="nvidia/llama-nemotron-embed-1b-v2", input=chunks,
                           extra_body={"input_type": "passage", "truncate": "END"})
q = c.embeddings.create(model="nvidia/llama-nemotron-embed-1b-v2", input=[question],
                        extra_body={"input_type": "query", "truncate": "END"})
```
```bash
curl -s localhost:8001/v1/ranking -H 'Content-Type: application/json' -d '{
  "model": "nvidia/llama-nemotron-rerank-1b-v2",
  "query": {"text": "What is the Plus plan deductible?"},
  "passages": [{"text": "| Plan | Deductible | ..."}, {"text": "Offices open 9-5"}],
  "truncate": "END"}'
# -> {"rankings": [{"index": 0, "logit": 7.9}, {"index": 1, "logit": -6.2}]}
```

### Structured extraction with NeMo Retriever (library mode, from the repo README)
```python
from nemo_retriever import create_ingestor
ingestor = (create_ingestor(run_mode="batch")
            .files(["budget_2026.pdf"])
            .extract(extract_text=True, extract_tables=True,
                     extract_charts=True, extract_infographics=True)
            .embed()
            .vdb_upload())
chunks = ingestor.ingest()          # pandas DataFrame of extracted, embedded chunks
```
For production, NVIDIA recommends deploying the pipeline and its NIMs on Kubernetes with the NeMo Retriever Helm chart. Library mode is for small workloads (the README suggests under about 100 PDFs).

### Build on GPU, serve on CPU with cuVS
```python
import cupy as cp
from cuvs.neighbors import cagra, hnsw
vecs = cp.asarray(embeddings, dtype=cp.float32)
gpu_index = cagra.build(cagra.IndexParams(), vecs)      # fast GPU graph build
cpu_index = hnsw.from_cagra(hnsw.IndexParams(), gpu_index)
hnsw.save("nightly.hnsw", cpu_index)                    # load into the CPU serving tier
```

### Zero-code-change pandas acceleration
```bash
python -m cudf.pandas dedupe_and_join_metadata.py   # same pandas script, GPU-accelerated
```

### Deploying a Blueprint (RAG example)
```bash
# Docker Compose, self-hosted NIMs (see docs/deploy-docker-self-hosted.md in the repo)
export NGC_API_KEY=nvapi-...
echo "$NGC_API_KEY" | docker login nvcr.io -u '$oauthtoken' --password-stdin
# switch to hybrid search for NEW collections:
export APP_VECTORSTORE_SEARCHTYPE="hybrid"
docker compose -f deploy/compose/docker-compose-ingestor-server.yaml up -d
```
Every component is a separate service, so you can swap components: the vector DB, the LLM NIM (for example a Nemotron tier), the embedding model (then re-index), or add the guardrails NIMs.

## NVIDIA implementation
- **NeMo Retriever** covers extraction, embedding and reranking. The embedding and reranking models are also on build.nvidia.com for prototyping, with the same APIs as self-hosted NIMs.
- The **RAG Blueprint** composes NeMo Retriever with an LLM NIM, a cuVS-accelerated vector DB, optional **NeMo Guardrails** (NemoGuard NIMs) and optional reflection. Its **Agentic RAG** mode shows a plan-and-execute pattern (D1.2) applied to retrieval (D6.8).
- **AI-Q** is the reference showing **NeMo Agent Toolkit** orchestrating research agents on top of NIMs. **VSS** shows an agent reaching video tools through **MCP**.
- **cuVS** is the GPU ANN engine under vector databases, and **cuDF/cuML** accelerate the tabular and ML steps around ingestion and evaluation.
- Lab 3 builds a Blueprint-shaped pipeline with pluggable stand-ins for each NIM.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| NeMo Retriever extraction (tables/charts/OCR) | PDFs with tables, charts, scans; answers mix up rows/years | Clean plain-text corpora | GPU ingestion cost; large accuracy gain on structured docs |
| Plain text extraction + fixed chunks | Simple prose, prototypes | Tables, forms, scanned docs | Cheapest; loses structure |
| Reranking NIM on top-k | Precision matters; long tails of similar chunks | Ultra-low-latency lookups with small corpora | +1 model call per query on k passages |
| Hybrid (dense + sparse, RRF) | Jargon, part numbers, exact codes | Existing dense-only collection you can't re-ingest yet | Extra sparse index; re-ingestion needed |
| Agentic RAG mode | Multi-hop, ambiguous, cross-document questions | Simple FAQ lookups | Several LLM + retrieval calls per query |
| RAG Blueprint as a starting point | Enterprise document Q&A | Deep multi-step research reports | Compose/Helm deploy; you own the fork |
| AI-Q Blueprint | Planned, cited, long-form research | Single-turn Q&A | Many LLM calls; long runs |
| VSS Blueprint | Video search, summarisation, alert verification | Text-only corpora | VLM inference is GPU-heavy |
| cuVS CAGRA (GPU serve) | High-QPS, low-latency vector search | GPU budget is zero at serving time | Fastest search; GPU memory for index |
| cuVS CAGRA build → HNSW on CPU | Nightly rebuilds too slow on CPU, CPU-only serving | Index changes continuously in real time | GPU only during build |
| `cudf.pandas` | Existing pandas ETL is slow | Tiny data (transfer overhead dominates) | Zero code change; CPU fallback |

## Exam distinctions
- "Bigger chunks keep tables intact." Flattened table text stays scrambled at any chunk size. Fix extraction.
- "A better embedding model will recover table structure." It can't recover structure lost before embedding.
- "The reranker merges dense and sparse results in hybrid mode." False. Fusion (RRF or weighted) does that, and reranking is a separate optional stage.
- "Switching the search type to hybrid works on existing dense collections." False. Create a new collection and re-ingest.
- "Embed queries and passages the same way." False for asymmetric NeMo Retriever embedders. Use `input_type=query` vs `passage`.
- "A Blueprint is a managed service or a model." It's a reference implementation (code + deployment assets) that you customise.
- "AI-Q = RAG Blueprint with bigger top-k." AI-Q adds planning, multi-source research, reflection and long-form reports on NeMo Agent Toolkit.
- "`cudf.pandas` speeds up building an HNSW graph." False. It accelerates pandas operations. Use cuVS (CAGRA, then `hnsw.from_cagra` if you serve on CPU).

## Technical self-assessment
1. A finance team's RAG assistant confuses line items across fiscal years in scanned budget PDFs. Which stage do you change, and to what?
   <details><summary>Answer</summary>Ingestion. Use NeMo Retriever extraction with table-structure extraction and OCR, so that each table becomes a structured chunk (header plus rows) with page provenance. Chunk size, embedder upgrades and rerankers can't repair structure that was flattened before embedding.</details>
2. A research desk wants an agent that plans sub-questions, searches internal filings and the web, reflects on gaps and writes a long cited report. Which Blueprint, and which NVIDIA framework does it build on?
   <details><summary>Answer</summary>AI-Q. It's built on NeMo Agent Toolkit (with LangChain Deep Agents), using NIM-hosted Nemotron models and search tools, and includes shallow and deep research paths plus evaluation harnesses.</details>
3. Nightly index builds over 400M vectors take 30 hours on CPUs, serving must stay on the CPU fleet, and GPUs are free at night. What do you do?
   <details><summary>Answer</summary>Build a CAGRA index with cuVS on the GPUs, convert it with <code>hnsw.from_cagra</code>, save it and load it into the CPU serving tier. The GPU speeds up the build without moving serving to GPUs.</details>

## Applied exam analysis

**Existing course bank Q31 · D7.4.** To raise recall, a team changes its RAG agent to pull 2,000 candidates from vector search and send all of them to the NeMo Retriever reranking NIM for every query. Requests now fail, and in tests with the limit worked around, reranking alone takes several seconds. What is the BEST correction?

- **A.** Keep 2,000 candidates, and cache the reranker's scores for each passage so later queries can reuse them
- **B.** Swap the cross-encoder reranker for the embedding NIM, scoring all 2,000 candidates by cosine similarity instead
- **C.** Keep 2,000 candidates, but set `truncate` to `END` so that every query–passage pair is shorter and the request succeeds
- **D.** Retrieve a moderate candidate set (on the order of 100) and rerank only those, keeping each request within the NIM's passage limit

**Answer: D.** A cross-encoder scores every query–passage pair, so cost grows linearly with the number of candidates. The reranking API also caps the number of passages per request (up to 512). The standard two-stage design retrieves a candidate pool large enough for recall and reranks only that pool, which bounds latency.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Reranker scores depend on the query, so per-passage caching can't be reused across different queries.
- **B:** This removes the precision gain that the reranker provides, and the team added it for exactly that.
- **C:** Truncation shortens each pair but does not reduce the number of passages, so both the passage limit and the linear cost remain.

## References
- NVIDIA RAG Blueprint: https://github.com/NVIDIA-AI-Blueprints/rag
- RAG Blueprint hybrid search: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/hybrid_search.md
- RAG Blueprint Agentic RAG: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/agentic-rag.md
- AI-Q Blueprint: https://github.com/NVIDIA-AI-Blueprints/aiq
- Video Search and Summarization Blueprint: https://github.com/NVIDIA-AI-Blueprints/video-search-and-summarization
- AI Virtual Assistant Blueprint (deprecated): https://github.com/NVIDIA-AI-Blueprints/ai-virtual-assistant
- NeMo Retriever library / extraction: https://github.com/NVIDIA/NeMo-Retriever , https://docs.nvidia.com/nemo/retriever/latest/extraction/overview/
- NeMo Retriever reranking NIM: https://docs.nvidia.com/nim/nemo-retriever/text-reranking/latest/overview.html
- NeMo Retriever embedding NIM: https://docs.nvidia.com/nim/nemo-retriever/text-embedding/latest/overview.html
- cuVS: https://github.com/rapidsai/cuvs , https://docs.nvidia.com/cuvs
- CAGRA paper: https://arxiv.org/abs/2308.15136
- cuDF and cudf.pandas: https://github.com/rapidsai/cudf , https://docs.nvidia.com/cudf/latest/cudf_pandas/
