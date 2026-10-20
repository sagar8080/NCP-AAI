---
id: cards-D06
domain: D6
title: "D6 Flashcards"
---

### C1
- subtopic: D6.1
- tags: concept

**Q:** What problem does chunk overlap solve, and what does it cost?

**A:** A sentence or rule that falls across a chunk boundary appears whole in at least one chunk. Typical overlap is 10–20% of chunk size. The cost is more chunks, more storage and embedding work, and near-duplicate hits competing for top-k slots.

### C2
- subtopic: D6.1
- tags: trade-off

**Q:** Small chunks vs large chunks: what does each give you and take away?

**A:** Small chunks give focused embeddings and precise matches, but the LLM may lack surrounding context. Large chunks give context, but the embedding is diluted across topics, fewer chunks fit the context budget, and they may exceed the embedding model's input limit. Small-to-big (parent-document) retrieval gets the benefits of both.

### C3
- subtopic: D6.1
- tags: definition

**Q:** How does recursive character splitting decide where to cut?

**A:** It tries separators in priority order: paragraph break, then line break, then sentence, then word. It recurses into any piece still over the size limit. Chunks stay under the limit and usually end on natural boundaries, which makes it a cheap, strong default for prose.

### C4
- subtopic: D6.1
- tags: trap

**Q:** True or false: semantic chunking is always better than recursive or structure-aware chunking.

**A:** False. It needs an embedding pass for every sentence and a tuned threshold. On short single-topic documents it often gains nothing. When a document has explicit structure (headings, tables, code syntax), chunking on that structure is usually better and cheaper.

### C5
- subtopic: D6.2
- tags: nvidia, concept

**Q:** What does "asymmetric" mean for a NeMo Retriever embedding NIM, and how do you call it correctly?

**A:** The model was trained with separate roles for short queries and long passages. Set `input_type: "query"` when embedding the user question and `input_type: "passage"` when embedding documents at ingestion. If you mix the roles up, recall drops.

### C6
- subtopic: D6.2
- tags: nvidia, number

**Q:** On the NeMo Retriever embeddings API, what are the options for `truncate`, and why does truncation matter for chunking?

**A:** The options are `NONE`, `START` and `END`. `START` and `END` drop tokens from that side when the input is longer than the model's limit. `NONE` means no truncation, so over-length input fails instead of being cut. Any text that gets truncated is not represented in the vector, so keep chunks within the model's limit.

### C7
- subtopic: D6.2
- tags: concept

**Q:** If embeddings are unit-normalized, do cosine, inner product and L2 give different nearest neighbours?

**A:** No. For unit vectors, cosine equals the inner product, and ‖a−b‖² = 2 − 2·(a·b). All three produce the same ranking. Choose whichever metric the index computes fastest, which is usually inner product.

### C8
- subtopic: D6.2
- tags: trap

**Q:** Why can't you keep a fixed "similarity ≥ 0.75" relevance cut-off after changing embedding models?

**A:** Similarity scores are not calibrated across models. Each model has its own score distribution, so the same threshold can reject everything or accept noise. Recalibrate any cut-off on labelled pairs, or use rank-based cut-offs.

### C9
- subtopic: D6.2
- tags: nvidia, trade-off

**Q:** Some NeMo Retriever embedding NIMs accept a `dimensions` parameter (Matryoshka embeddings). What is the trade-off?

**A:** Fewer dimensions mean less storage and memory and faster search, with some loss of accuracy. Use the same dimension for indexing and for queries, and check recall@k on your own evaluation set before switching.

### C10
- subtopic: D6.3
- tags: concept

**Q:** Why can a bi-encoder search millions of documents while a cross-encoder cannot?

**A:** A bi-encoder embeds query and passage separately. Passage vectors are computed once at ingestion and then searched with approximate nearest-neighbour (ANN) search. A cross-encoder reads the query and passage together, so every pair must be scored at query time. That makes it more accurate, but it is only affordable on a short candidate list.

### C11
- subtopic: D6.3
- tags: nvidia

**Q:** What does the NeMo Retriever reranking NIM return, and how should you threshold it?

**A:** `POST /v1/ranking` takes a query and a list of passages. It returns `rankings` as {`index`, `logit`}, sorted by descending logit. The logits are raw, unnormalized scores, not probabilities. To get a probability-like value, apply a sigmoid, and calibrate any threshold on labelled data.

### C12
- subtopic: D6.3
- tags: nvidia, number

**Q:** How do token limits and truncation work on the NeMo Retriever reranking API?

**A:** The limit applies to each query + passage pair after tokenization. With `truncate: END`, the end of the passage is dropped (the default is `NONE`). A request can carry up to 512 passages. If decisive text sits late in long passages, it is never scored, so rerank windows that fit the limit.

### C13
- subtopic: D6.3
- tags: trade-off

**Q:** How do you choose how many first-stage candidates to rerank?

**A:** Reranking cost grows roughly linearly with the number of candidates N. Choose N where first-stage recall@N levels off: going deeper than that adds latency without adding relevant documents. The reranker can only reorder candidates. It cannot recover documents the first stage missed.

### C14
- subtopic: D6.4
- tags: definition, number

**Q:** Give the Reciprocal Rank Fusion formula and the usual constant.

**A:** RRF(d) = Σ over retrievers of 1 / (k + rank_r(d)), with ranks starting at 1 and typically k = 60. It fuses ranks, not scores, so it needs no score normalization and rewards documents that several retrievers rank highly.

### C15
- subtopic: D6.4
- tags: concept

**Q:** Which queries does BM25 win on, and which does dense retrieval win on?

**A:** BM25 wins on exact tokens: part numbers, error codes, rare names, and new terms the embedding model never saw. Dense retrieval wins on paraphrases and synonyms where the wording differs. Hybrid search runs both and fuses the results.

### C16
- subtopic: D6.4
- tags: trap

**Q:** Why does "0.5·BM25 + 0.5·cosine" often behave like BM25-only retrieval?

**A:** BM25 scores are unbounded, can reach tens, and vary from query to query, while cosine sits between 0 and 1. The raw BM25 scale dominates the sum. Normalize each retriever's scores per query (min–max or z-score) before weighting, or use rank-based RRF.

### C17
- subtopic: D6.4
- tags: nvidia

**Q:** How does the NVIDIA RAG Blueprint fuse dense and sparse results in hybrid search?

**A:** When hybrid search is enabled, fusion uses RRF by default. You can switch to weighted hybrid search and set separate dense and sparse weights. Increase the sparse weight for corpora heavy in jargon or identifiers, and tune the weights on an evaluation set.

### C18
- subtopic: D6.5
- tags: concept

**Q:** Name the three main HNSW parameters and which ones require a rebuild.

**A:** `M` (neighbours per node) and `efConstruction` (candidate list size during the build) are fixed at build time, so changing them means rebuilding. `efSearch` (candidate list size at query time) can change per query: raising it increases recall and latency.

### C19
- subtopic: D6.5
- tags: concept

**Q:** How do IVF indexes trade recall for speed?

**A:** IVF clusters vectors into `nlist` partitions around centroids. A query scans only the `nprobe` nearest partitions. Raising `nprobe` increases recall and latency. IVF-PQ also compresses vectors into product-quantization codes, which cuts memory a lot but makes distances approximate.

### C20
- subtopic: D6.5
- tags: number

**Q:** How much memory do 200 M 768-dim float32 vectors need, and how much with 96-byte PQ codes?

**A:** Raw: 200e6 × 768 × 4 B ≈ 614 GB. PQ with 96 sub-vectors × 8 bits = 96 B per vector: 200e6 × 96 B ≈ 19.2 GB for the codes, about 32× smaller. Recall drops, so a re-scoring pass on full vectors is often added.

### C21
- subtopic: D6.5
- tags: nvidia, concept

**Q:** What is CAGRA in NVIDIA cuVS, and what are its main tuning parameters?

**A:** CAGRA is a GPU-optimized, graph-based approximate nearest-neighbour index. At build time, `graph_degree` (default 64) sets neighbours per node, and more neighbours means better recall but more memory. At search time, `itopk_size` (the intermediate result list size, which must be ≥ k) is the main knob for trading recall against throughput.

### C22
- subtopic: D6.5
- tags: nvidia, trade-off

**Q:** When should you build an index with CAGRA but serve it as HNSW, and when should you skip ANN entirely?

**A:** Build with CAGRA and serve as HNSW when builds must be fast on GPUs but serving runs on CPUs: cuVS can convert a CAGRA graph to HNSW. Skip ANN and use flat (brute-force) search when the corpus is small, results must be exact, or data changes constantly. cuVS also offers GPU brute-force search and IVF-PQ.

### C23
- subtopic: D6.6
- tags: concept

**Q:** Pre-filtering vs post-filtering in vector search: what is the difference?

**A:** Pre-filtering (filtered search) applies the metadata constraint during the ANN search, so top-k comes back full. Post-filtering takes the ANN top-k first and then drops non-matching results. For rare filter values it can return few or no results.

### C24
- subtopic: D6.6
- tags: trap

**Q:** Is "the system prompt tells the model not to reveal documents the user can't access" an access control?

**A:** No. Once unauthorized text is in the prompt, it can leak through summaries, paraphrases or prompt injection. Enforce permissions in retrieval: a server-side metadata filter built from the authenticated user's claims.

### C25
- subtopic: D6.6
- tags: concept

**Q:** A document's permissions change. What has to be updated in the index?

**A:** Only the access-control metadata on that document's chunks. Embeddings and text do not encode who may read the document, so no re-embedding is needed. Resolve the user's group membership at query time from the identity provider, so changes in membership apply immediately.

### C26
- subtopic: D6.6
- tags: trap

**Q:** How can a semantic answer cache break document-level permissions?

**A:** If cached answers are keyed only by the similarity of the question, a user can receive an answer built from documents they are not allowed to read. Include the user's permission set in the cache key, and invalidate cached entries when the ACLs of their source documents change.

### C27
- subtopic: D6.7
- tags: nvidia

**Q:** What does NeMo Retriever extraction (NV-Ingest) do?

**A:** A scalable ingestion pipeline. It splits documents into pages and classifies elements on each page: text, tables, charts and infographics. It extracts them using OCR and specialized model NIMs (page elements, table structure, graphic elements). The output is JSON-structured content that it can embed and upload to a vector database. It handles PDFs, Office files, images, audio and video.

### C28
- subtopic: D6.7
- tags: nvidia, trade-off

**Q:** For visually rich pages (infographics, annotated charts), compare text extraction, VLM captions and page-image embeddings.

**A:** Text extraction plus OCR is cheap but produces disconnected labels. VLM captions turn visual meaning into searchable text but need an extra model pass. Multimodal page-image embeddings (the RAG Blueprint lists optional vision-language embedding and reranking NIMs) keep the layout, and answering then needs a VLM.

### C29
- subtopic: D6.7
- tags: nvidia, concept

**Q:** How should extracted tables be represented for retrieval and generation?

**A:** Store each table as its own chunk, in a structured text form such as Markdown or HTML (NeMo Retriever extraction emits Markdown-formatted tables). Keep header rows, the caption and the page reference. Flattened cell text loses row and column alignment, and the LLM then misreads values.

### C30
- subtopic: D6.7
- tags: nvidia, concept

**Q:** How do you make recorded meetings or videos retrievable down to the moment a topic comes up?

**A:** Transcribe the audio with ASR (for example, Riva ASR; NeMo Retriever extraction accepts audio and video). Chunk the transcript by time segments and store start and end timestamps as metadata, so each answer can link to that point in the recording.

### C31
- subtopic: D6.8
- tags: nvidia

**Q:** What does query rewriting do in the NVIDIA RAG Blueprint's multi-turn mode, and what does it cost?

**A:** When enabled (`ENABLE_QUERYREWRITER`), an extra LLM call uses conversation history to rewrite a follow-up like "does it cover water damage?" into a standalone query before retrieval. The cost is added latency, and it needs conversation history enabled.

### C32
- subtopic: D6.8
- tags: nvidia

**Q:** What are the two reflection checks in the NVIDIA RAG Blueprint, and what keeps them bounded?

**A:** (1) A context relevance check grades the retrieved documents and can trigger improved retrieval. (2) A response groundedness check verifies that the answer is supported by the context. `MAX_REFLECTION_LOOP` caps the number of refinement attempts, so reflection adds bounded latency.

### C33
- subtopic: D6.8
- tags: concept, trap

**Q:** What is HyDE, and when does it hurt?

**A:** HyDE (Hypothetical Document Embeddings) has the LLM write a hypothetical answer, embeds that answer, and retrieves passages similar to it. It helps with short or vague queries whose vocabulary differs from the documents. It hurts on exact-identifier queries (ticket numbers, part codes) that the LLM cannot know. It also adds an LLM call before retrieval.

### C34
- subtopic: D6.8
- tags: definition

**Q:** Self-RAG vs Corrective RAG (CRAG): what is the difference?

**A:** Self-RAG trains or prompts the model to decide when to retrieve and to critique the relevance and support of passages as it generates. CRAG adds a retrieval evaluator: when retrieved documents are graded poor, it corrects by rewriting the query or searching other sources, which is web search in the original paper.

### C35
- subtopic: D6.9
- tags: concept

**Q:** GraphRAG local search vs global search: when do you use each?

**A:** Local search starts from entities matched in the question and expands to their graph neighbourhood. Use it for questions about specific entities. Global search map-reduces over pre-computed community summaries. Use it for corpus-wide "what are the main themes?" questions that no single passage answers.

### C36
- subtopic: D6.9
- tags: trade-off

**Q:** What does LLM-built GraphRAG cost compared with vector RAG?

**A:** It needs an LLM extraction pass over every chunk, plus community detection and summarization. That makes it expensive to build and to refresh when documents change. It pays off for multi-hop, relational or global questions. For single-fact lookups it is overkill.

### C37
- subtopic: D6.9
- tags: trap

**Q:** Why does traversal miss results when a knowledge graph is built from LLM-extracted entities?

**A:** Without entity resolution, "M. Lopez", "Maria Lopez" and "Lopez, Maria" become separate nodes, so their edges are split across them. Normalize names and merge nodes that refer to the same entity, preferably on stable identifiers such as an employee ID or company number.

### C38
- subtopic: D6.9
- tags: concept

**Q:** The relationships you need already exist as foreign keys in an operational database. Should you extract a graph from text with an LLM?

**A:** No. Build the graph, or query directly, from the authoritative keys and keep it in sync with the source. LLM extraction from exported reports is slower, lossy and goes stale. Let the agent generate graph queries (for example, Cypher) or SQL against the source instead.

### C39
- subtopic: D6.10
- tags: concept

**Q:** What is schema linking in a text-to-SQL agent?

**A:** Retrieving only the tables and columns relevant to each question, with descriptions, sample values and join keys. The prompt stays small and accurate even for warehouses with hundreds of tables, and the model is less likely to invent columns or pick the wrong joins.

### C40
- subtopic: D6.10
- tags: concept

**Q:** List layered read-only safeguards for text-to-SQL.

**A:** (1) A database role with SELECT permission on approved views only. (2) Parse the generated SQL and allow only a single SELECT. (3) Statement timeouts, row limits and cost checks (EXPLAIN). (4) A repair loop that feeds DB errors back to the model, with a capped number of retries. A prompt instruction on its own guarantees none of these.

### C41
- subtopic: D6.10
- tags: trap

**Q:** Every text-to-SQL query runs under one shared service role, and the prompt says "only query this user's rows". Is row-level access enforced?

**A:** No. The prompt, and any regex that appends a WHERE clause, can be bypassed through joins, subqueries or injection. Enforce row-level security in the database and execute each query with the end user's identity or session context.

### C42
- subtopic: D6.10
- tags: concept

**Q:** Why does "active customers last month" return different numbers on each run, and what fixes it?

**A:** The business term is ambiguous, so the model picks a different definition each time (login, purchase or open contract). Define governed metrics in a semantic layer or as verified views or queries, have the agent use those definitions, and have it ask for clarification when a term is ambiguous.

### C43
- subtopic: D6.11
- tags: trap

**Q:** Can you mix vectors from an old and a new embedding model in one index during a migration?

**A:** No. The two models produce different vector spaces, so their similarity scores are not comparable, even at the same dimension and after normalization. Re-embed the whole corpus into a new index, and embed queries with the model that matches the index being searched.

### C44
- subtopic: D6.11
- tags: concept

**Q:** How do you re-embed a large index with no downtime and fast rollback?

**A:** Use a blue/green rollout. Build a new index with the new model alongside the old one, dual-write incoming updates to both, and validate on the evaluation set. Then switch an alias together with the query-embedding model. Keep the old index until the change is confirmed.

### C45
- subtopic: D6.11
- tags: concept

**Q:** How do you avoid re-embedding an entire corpus on every sync?

**A:** Store a content hash for each document (or chunk). Re-chunk and re-embed only content whose hash changed. Propagate deletes using a document-to-chunk mapping or change data capture (CDC) with tombstones. Record the embedding model and version on each chunk.

### C46
- subtopic: D6.11
- tags: trap

**Q:** Upserting chunks as `<doc_id>-<chunk_index>` leaves stale text after a document shrinks from 40 to 25 chunks. Why?

**A:** Upsert overwrites only IDs 0–24, so chunks 25–39 become orphans. On every update, delete all chunks for that document (or diff by chunk ID) before inserting the new set, or filter retrieval on a current document version.

### C47
- subtopic: D6.12
- tags: concept

**Q:** Why redact PII before embedding rather than only in the displayed chunk text?

**A:** Embeddings are derived from the raw text and can leak it: similarity probing or inversion attacks can recover information. Erasure requests must also reach the vectors. Redact or pseudonymize before chunk text and embeddings are created, and keep any re-identification mapping in a separate access-controlled store.

### C48
- subtopic: D6.12
- tags: concept

**Q:** What provenance should each chunk carry to support verifiable citations?

**A:** A stable chunk ID, document ID and version or hash, page or section, source URI and ingestion timestamp. Pass chunk IDs into the prompt, require citations, and check after generation that each cited chunk was retrieved and supports the claim.

### C49
- subtopic: D6.12
- tags: concept

**Q:** How do you handle exact duplicates vs near-duplicates at ingestion?

**A:** For exact duplicates, compare a hash of the normalized content and drop repeats. For near-duplicates (versions, templates), use MinHash/SimHash or embedding similarity. Group them rather than blindly deleting, attach version and status metadata, and diversify results so the top-k isn't ten copies.

### C50
- subtopic: D6.12
- tags: trap

**Q:** Why do repeated headers, footers and disclaimers hurt retrieval, and what should you do about them?

**A:** Boilerplate repeated on every page dominates chunk embeddings and matches generic query words, so disclaimer chunks from unrelated documents get retrieved. Detect text that repeats across pages and strip it before chunking. Keep useful items such as the title as metadata.
