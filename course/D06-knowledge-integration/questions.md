---
id: bank-D06
title: "D6 Question Bank"
theme: "Knowledge Integration and Data Handling — intermediate to hard"
---

### Q1
- domain: D6
- subtopic: D6.1
- objective: 6.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

An HR team's RAG assistant splits the employee handbook into fixed 300-token chunks with no overlap. Evaluation shows failures whenever a rule is cut at a chunk boundary. For example, one chunk ends with "Employees may carry over up to five unused days" and the next begins "only if their manager approves before 31 March." Which change MOST directly fixes this failure mode?

A. Add an overlap of roughly 10–20% between consecutive chunks
B. Switch to an embedding model with a larger output dimension so that each chunk vector holds more information
C. Retrieve the top 20 chunks instead of the top 5, so that both halves of a split rule are more likely to reach the LLM
D. Add a cross-encoder reranker after the vector search to reorder the retrieved chunks

#### Explanation
The failure comes from the boundary itself: neither chunk contains the whole rule. Overlap repeats the tail of each chunk at the start of the next, so a sentence that crosses a boundary appears complete in at least one chunk. This is the cheapest direct fix. Structure-aware or sentence-aware splitting is a further improvement.

- **B:** A larger vector does not help. Neither chunk contains the complete rule, so neither embedding can represent it.
- **C:** A larger top-k only makes it more likely that both halves are retrieved. It does not guarantee it, the halves may land far apart in the context, and every query pays for extra tokens.
- **D:** A reranker only reorders candidates. It cannot join two half-rules into one passage.

### Q2
- domain: D6
- subtopic: D6.1
- objective: 6.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A document is 10,000 tokens long. The ingestion pipeline uses a sliding window of 512 tokens with a 64-token overlap, so each window starts 448 tokens after the previous one. The final window may be shorter than 512 tokens. How many chunks does this document produce?

A. 20
B. 22
C. 23
D. 24

#### Explanation
Window *i* (counting from 0) starts at token 448·*i* and covers up to 448·*i* + 512. Windowing stops once a window reaches the end of the document: 448·*i* + 512 ≥ 10,000, so *i* ≥ 21.18, and the last window is *i* = 22. Window 21 covers tokens 9,408–9,920, which leaves 80 tokens uncovered. Window 22 starts at 9,856 and reaches the end. Windows 0 through 22 make **23** chunks.

- **A:** 20 is ⌈10,000 ÷ 512⌉, which ignores the overlap. With overlap, each window moves forward only 448 tokens.
- **B:** 22 is ⌊10,000 ÷ 448⌋. It drops the final partial window, so the last 80 tokens would never be indexed.
- **D:** 24 is ⌈10,000 ÷ 448⌉ + 1, which counts one window too many. That extra window would start after the document ends.

### Q3
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A NeMo Retriever extraction pipeline processes text quickly but waits on page-image models for charts and tables. Which scaling target follows from these stage timings?

A. Only the downstream answer-generation NIM
B. The saturated page-extraction model services
C. Only the vector collection’s name
D. Only the final output token limit

#### Explanation
Retriever extraction is a multi-stage pipeline. Scale the constrained service and measure throughput without overwhelming adjacent stages.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** The measured bottleneck precedes generation.
- **C:** Naming does not add extraction capacity.
- **D:** Output limits do not speed page-model inference.

### Q4
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A team chooses cuVS CAGRA for GPU similarity search. Which quality check is required before accepting the index?

A. Assume recall is always one because graph construction runs on GPUs
B. Check only that the NIM generator returns fluent text
C. Compare CAGRA with exact-search ground truth
D. Check only the model artifact download checksum

#### Explanation
CAGRA is an approximate graph-based search method. Search/build settings and workload affect recall and performance.

NVIDIA implementation reference: [Official component documentation](https://docs.rapids.ai/api/cuvs/stable/).

- **A:** GPU execution does not make approximate search exact.
- **B:** Fluency does not validate retrieval neighbors.
- **D:** That does not measure index search quality.

### Q5
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A developer adds a NeMo Retriever reranking NIM and keeps only passages whose returned score is above 0.5, assuming the score is a relevance probability. On some queries every passage is dropped. On others, clearly irrelevant passages survive. What is the BEST correction?

A. Lower the cut-off to 0.2, because reranker scores are cosine similarities that rarely exceed 0.5 even for good matches
B. Set `truncate` to `END` in the request, so that the service returns scores normalized to the 0–1 range
C. Divide each score by the number of passages in the request, so that the scores for each query sum to one and can be compared
D. Treat the scores as raw logits: apply a sigmoid or a rank-based cut-off, and calibrate any threshold on labelled pairs

#### Explanation
The reranking API returns `rankings` entries containing an `index` and a `logit`. The logit is the raw, unnormalized score for each query–passage pair, and results are sorted by it in descending order. A fixed 0.5 cut-off on logits has no probabilistic meaning. If a threshold is needed, convert with a sigmoid, or keep the top-n by rank, and set the value from labelled data.

NVIDIA implementation reference: [Retriever reranking API](https://docs.nvidia.com/nim/nemo-retriever/text-reranking/latest/using-reranking.html).

- **A:** The scores are cross-encoder logits, not cosine similarities. Choosing a different arbitrary number keeps the same calibration problem.
- **B:** `truncate` only controls what happens when a query–passage pair exceeds the token limit. It does not change how scores are scaled.
- **C:** Dividing by the number of passages does not turn logits into probabilities. The result would also change whenever the candidate count changes.

### Q6
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A NeMo Retriever reranking endpoint is available, but the application sends only a query and expects corpus search. Which input contract is missing?

A. A NIM GPU profile for every document
B. Candidate passages to score against the query
C. A conversation scratchpad instead of documents
D. An Agent Card describing the user

#### Explanation
A reranking NIM scores supplied candidates; it does not automatically retrieve an entire corpus. First-stage search supplies the candidate set.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Serving profiles do not supply retrieval candidates.
- **C:** A scratchpad is not the required candidate set.
- **D:** Agent discovery metadata does not provide passages.

### Q7
- domain: D6
- subtopic: D6.4
- objective: 6.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A NVIDIA RAG Blueprint collection was ingested for dense-only search. Turning on hybrid search does not create sparse document representations. What must the team do?

A. Re-ingest into a collection supporting sparse and dense search
B. Only enable the reranker NIM
C. Only increase the embedding dimension
D. Only set the generator’s temperature to zero

#### Explanation
Hybrid retrieval depends on both query and index support. The query-time switch cannot supply representations absent from the indexed collection.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/rag/latest/).

- **B:** Reranking cannot construct missing sparse index data.
- **C:** Dense vector size does not create a lexical representation.
- **D:** Generation sampling does not implement hybrid retrieval.

### Q8
- domain: D6
- subtopic: D6.4
- objective: 6.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

The NVIDIA RAG Blueprint uses reciprocal-rank fusion. Exact equipment codes are consistently under-ranked, and a supported weighted hybrid mode is available. What should be evaluated?

A. Increasing NIM output tokens while preserving the same retrieved list
B. Adding more identical dense vectors to the collection
C. Disabling source metadata to make embeddings shorter
D. Tune supported weighted hybrid search on held-out queries

#### Explanation
When the blueprint supports weighted hybrid search, the lexical contribution can be tuned to the workload. Validate paraphrase and exact-match slices together.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/rag/latest/).

- **A:** This does not change candidate ranking.
- **B:** Duplicate vectors do not add lexical matching semantics.
- **C:** Metadata removal does not provide weighted fusion.

### Q9
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A cuVS service needs exact nearest neighbors for a small reference dataset used as a recall oracle. Which index family fits that purpose?

A. CAGRA with arbitrary low search effort
B. IVF-PQ with compressed vectors
C. cuVS brute-force exact search
D. A NeMo Guardrails dialog rail

#### Explanation
cuVS provides exact and approximate methods. Use exact search as ground truth when measuring approximate-index recall.

NVIDIA implementation reference: [Official component documentation](https://docs.rapids.ai/api/cuvs/stable/).

- **A:** Approximate graph search is not an unconditional exact oracle.
- **B:** Quantization and partition probing introduce approximation.
- **D:** Dialog control is not vector search.

### Q10
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A cuVS vector corpus no longer fits in GPU memory in full precision. Small recall loss is acceptable and candidates will be reranked. Which index family addresses the storage pressure?

A. Brute-force search over unchanged full-precision vectors
B. IVF-PQ with validated recall and memory trade-offs
C. CAGRA configured for guaranteed zero storage
D. A larger generator NIM

#### Explanation
Product quantization reduces vector storage with an accuracy trade-off. Validate recall and downstream answer quality at the intended memory budget.

NVIDIA implementation reference: [Official component documentation](https://docs.rapids.ai/api/cuvs/stable/).

- **A:** It retains the original vector storage requirement.
- **C:** A graph index still requires storage.
- **D:** Generator capacity does not compress the vector index.

### Q11
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A table extraction result loses units from the header while retaining numeric cells. A NVIDIA RAG deployment produces numerically plausible but wrong answers. Which artifact should be inspected first?

A. Extracted table structure, units, headers, and provenance
B. Only the generator NIM’s GPU temperature
C. Only the reranker’s network timeout
D. Only the NIM image download speed

#### Explanation
Validate the output of the NeMo Retriever extraction stage before blaming later models. Missing headers can corrupt both embeddings and generated interpretations.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** Hardware telemetry does not establish whether units survived extraction.
- **C:** The error is missing evidence structure, not a stated transport failure.
- **D:** Startup bandwidth is unrelated to table semantics.

### Q12
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A NeMo Retriever ingestion job receives image-only delivery-note PDFs. Text extraction yields nearly empty records, so the embedding NIM indexes almost no useful content. Which change addresses the earliest failing stage?

A. Increase generator max_tokens to compensate for empty retrieval
B. Increase vector-search top_k without changing ingestion
C. Add a reranking NIM after retrieval and leave all extracted records empty
D. Enable the appropriate OCR/document extraction path and inspect extracted text/layout before chunking and embedding

#### Explanation
Diagnose extraction before tuning downstream relevance. Validate OCR quality, page associations, and fields such as quantities and identifiers, then evaluate chunking and retrieval. A vector index being populated does not prove the source content was captured.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Generation length cannot restore text that never entered the index.
- **B:** More empty or uninformative vectors do not fix extraction.
- **C:** Reranking cannot reconstruct omitted document content.

### Q13
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

Scanned PDFs contain no useful embedded text. A NeMo Retriever extraction deployment is currently using only a text extraction path. Which capability is needed?

A. A higher dense-vector dimension on the empty extracted strings
B. A lower generator temperature
C. Supported OCR extraction with page provenance
D. More reranker candidates drawn from empty pages

#### Explanation
NeMo Retriever extraction can process document content using appropriate extraction services. Inspect extraction output before embedding, and retain page provenance.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Empty or missing text cannot be repaired by a larger vector.
- **B:** The evidence is absent before generation.
- **D:** Candidate count does not recover page content.

### Q14
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A team has GPUs for offline indexing but a CPU-only retrieval fleet. Which supported cuVS path should it investigate?

A. GPU CAGRA construction with compatible HNSW export
B. Serve the CUDA-only CAGRA search kernel unchanged on CPU
C. Convert embeddings into NIM health checks
D. Replace the vector index with Triton’s model repository

#### Explanation
cuVS supports a CAGRA-to-HNSW interoperability path. Validate export/library compatibility and CPU recall/latency for the target deployment.

NVIDIA implementation reference: [Official component documentation](https://docs.rapids.ai/api/cuvs/stable/).

- **B:** CUDA kernels do not execute directly on CPU.
- **C:** Health checks are not a vector search representation.
- **D:** A model repository does not implement nearest-neighbor indexing.

### Q15
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A reranking NIM is configured after dense retrieval, but the generator receives the original candidate order. Which integration repair is required?

A. Increase the reranker replica count only
B. Add the reranker model name to the system prompt
C. Put the reranker in the NIM model cache directory
D. Apply the reranking order before context selection

#### Explanation
Calling a reranker has no effect unless its ranking is applied to the evidence sent downstream. Verify the actual context assembly, not just service invocation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** More capacity does not change the client’s ignored response.
- **B:** A prompt mention does not apply its scores.
- **C:** Caching artifacts does not connect pipeline stages.

### Q16
- domain: D6
- subtopic: D6.9
- objective: 6.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A consulting firm builds a knowledge graph by having an LLM extract people and organisations from project reports. The query "all projects Maria Lopez led" returns only a fraction of her projects. The graph holds separate nodes for "Maria Lopez", "M. Lopez" and "Lopez, Maria", and for "Acme Corp" and "ACME Corporation". What step is missing?

A. Community detection (for example, Leiden clustering) to group densely connected nodes into summarized clusters
B. Entity resolution: merging nodes that refer to the same real-world entity, keyed on identifiers where available
C. A larger extraction LLM with a stronger prompt, so that every individual mention is extracted with its full canonical name
D. Vector embeddings on every node, so that graph traversal can follow semantically similar edges between nodes

#### Explanation
Traversal follows edges from one node. When one person is split across three nodes, her projects are split across them too. Entity resolution normalizes and merges duplicate entities, preferably on stable keys such as employee IDs or company registration numbers, before the graph is queried.

- **A:** Community detection groups entities for global summaries. It does not merge duplicate identities.
- **C:** Source documents really do use different name forms. Better extraction alone does not create a canonical identity.
- **D:** Fuzzy similarity edges add noise and are not an identity merge. Traversal would still be ambiguous.

### Q17
- domain: D6
- subtopic: D6.10
- objective: 6.5
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: B, D

A retail finance team asks its assistant questions such as "What were total refunds by region in Q2, and which region grew fastest versus Q1?" The data lives in a sales warehouse. An engineer suggests exporting the tables to CSV, chunking them, and using vector RAG. Which TWO reasons BEST justify a text-to-SQL agent instead? (Choose two.)

A. Embedding models cannot represent numeric values at all, so any chunk that contains numbers is unretrievable
B. Sums and growth rates over thousands of rows need exact computation over every matching row, not the top-k retrieved chunks
C. A text-to-SQL agent needs no access control of its own, because the database enforces everything automatically
D. Querying the warehouse returns current, exact values, and the generated SQL is an auditable record of how the answer was derived
E. Once a generated SQL query executes without error, its result is guaranteed to answer the question correctly

#### Explanation
Aggregate questions need all qualifying rows. Top-k retrieval returns a small sample of chunks, and the LLM would have to do arithmetic over partial data. SQL runs the aggregation exactly in the database, over current data. The query text is also a transparent, reviewable trace of the computation.

- **A:** Embeddings do encode numbers, just imprecisely. The real problem is completeness and exact computation, not whether numbers can be retrieved.
- **C:** Text-to-SQL needs careful access design: read-only roles, row-level security and allow-listed views.
- **E:** Valid SQL can still answer a different question, for example with a wrong join or a wrong metric definition. Results still need validation.

### Q18
- domain: D6
- subtopic: D6.10
- objective: 6.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A text-to-SQL agent sometimes generates a query that the warehouse rejects, for example `ERROR: column "regn" does not exist`. Currently the agent returns "I could not answer that" to the user. Which change BEST improves the success rate while keeping behaviour bounded?

A. Retry the identical prompt at a higher temperature until one of the generated queries executes successfully
B. Fall back to vector search over the table documentation and answer from that text instead
C. Return the error and the relevant schema to the model, regenerate the SQL, and cap the repair attempts
D. Show the failed SQL to the user and ask them to correct the column name themselves

#### Explanation
The database error says exactly what is wrong. Feeding it back with the relevant table definitions lets the model repair the query, for example to `region`. A cap on repair attempts keeps cost and latency bounded, and the agent answers "could not answer" once the cap is reached.

- **A:** Resampling without the error message is blind trial and error, with no limit and no learning signal.
- **B:** Table documentation describes the schema. It cannot compute the answer.
- **D:** This pushes SQL debugging onto business users who asked in natural language.

### Q19
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A NeMo reranking model documents raw logit outputs. The application rejects every negative score as an error. What should change?

A. Interpret and calibrate the documented logit scores
B. Retry every negative result until it becomes positive
C. Clamp every score to one
D. Normalize by the number of model GPUs

#### Explanation
Raw logits can be negative and are not percentages. Use rank order or an appropriate transform and calibration for the chosen model.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** Negative logits can be valid outputs, not transport errors.
- **C:** This destroys ranking information.
- **D:** Hardware count does not convert logits to relevance probabilities.

### Q20
- domain: D6
- subtopic: D6.12
- objective: 6.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

Every page of 3,000 vendor contracts carries the same header ("CONFIDENTIAL — Vendor Master Agreement"), a page-number footer and a 120-word legal disclaimer. Queries that contain words like "confidential" or "agreement" retrieve disclaimer-heavy chunks from random contracts. Which ingestion fix is BEST?

A. Increase the chunk size so that the repeated boilerplate becomes a smaller fraction of each chunk's text
B. Add the disclaimer's words to a stop-word list that the embedding model uses when encoding chunks
C. Lower top-k so that fewer of the boilerplate-heavy chunks reach the LLM
D. Detect text repeated across pages, strip it before chunking, and keep the title as metadata

#### Explanation
Boilerplate that repeats on every page adds identical content to thousands of chunks. It pulls their embeddings together and matches generic query words. Removing repeated headers, footers and disclaimers before chunking restores the distinctive content. The document title is kept as metadata for filtering and citation.

- **A:** Larger chunks dilute the boilerplate but also dilute the real content, and every chunk still contains it.
- **B:** Dense embedding models do not use stop-word lists. The text would have to be removed before embedding anyway.
- **C:** A lower top-k reduces how many noisy results reach the LLM but does not change their rank. Disclaimer chunks still come first.

### Q21
- domain: D6
- subtopic: D6.1
- objective: 6.3
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A pharmaceutical QA team faces a trade-off it cannot tune away. With 128-token chunks, retrieval precision is high, but the LLM lacks surrounding context such as the dosing conditions stated two paragraphs earlier. With 1,024-token chunks, the context is sufficient, but the embeddings are diluted and recall@5 drops. The LLM context budget allows about 4,000 tokens of evidence. Which approach BEST resolves the trade-off?

A. Use 512-token chunks as a compromise between the two sizes, and increase top-k from 5 to 8 to recover the lost recall
B. Index small chunks for matching, keep a pointer to each chunk's parent section, and pass the deduplicated parents to the LLM
C. Embed 1,024-token chunks with a model that has a longer input limit, so that no chunk text is truncated at all
D. Keep the 128-token chunks and have the LLM ask for more context in a second turn whenever it is unsure

#### Explanation
Small-to-big (parent-document) retrieval separates what you match on from what you generate from. Small chunks give sharp embeddings for recall. Their parent sections, deduplicated to fit the roughly 4,000-token budget, give the LLM the surrounding conditions. It removes the trade-off instead of splitting the difference.

- **A:** A compromise size is somewhat worse on both measures. It does not remove the dilution or the missing-context problem.
- **C:** The problem is dilution across topics, not truncation. A longer input limit keeps the same diluted 1,024-token vectors.
- **D:** This adds an unreliable extra turn. The model often does not know which context it is missing, and latency doubles.

### Q22
- domain: D6
- subtopic: D6.2
- objective: 6.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A team replaces its embedding model with a newer one and re-embeds the full corpus into a new index. The system uses hybrid search (BM25 plus dense retrieval, fused with RRF) and a relevance cut-off before generation. Which of the following does NOT need to be revisited as part of the migration?

A. The fixed similarity-score cut-off used to decide whether any passage is relevant enough to answer
B. The chunk-size limit, if the new model's maximum input length differs from the old model's
C. The BM25 inverted index built from the same chunk text for the lexical half of hybrid search
D. Whether queries and passages must be embedded with different input types or instruction prefixes

#### Explanation
The BM25 index is built from token statistics of the chunk text and does not depend on the embedding model. RRF fuses ranks, so no score recalibration is needed on the lexical side. If the chunks stay the same, the BM25 index stays valid.

- **A:** Each embedding model has its own score distribution. A cut-off tuned for the old model can reject everything or admit noise with the new one.
- **B:** If the new model accepts fewer tokens, existing chunks may be truncated when embedded. Chunk size must fit the new limit.
- **D:** Asymmetric models expect specific query and passage roles or prefixes. Getting them wrong quietly degrades recall.

### Q23
- domain: D6
- subtopic: D6.4
- objective: 6.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C

An engineering team replaces RRF with weighted linear fusion, final = 0.5·BM25 + 0.5·cosine, so that it can tune the dense/sparse balance. In its corpus, BM25 scores range from 0 to about 35, and the size of that range varies from query to query. Cosine scores range from about 0.2 to 0.9. Afterwards, results are almost identical to BM25-only retrieval. Which TWO actions address the cause? (Choose two.)

A. Normalize each retriever's scores per query, for example min–max or z-score over its candidate list, before applying the weights
B. Raise the dense weight to 0.9 and keep the raw scores, since that compensates for the difference in scale
C. Return to RRF, which combines ranks and is therefore insensitive to the two retrievers' score scales
D. Switch the dense metric from cosine to inner product, so that the dense scores become larger
E. Remove documents that appear in only one retriever's list before fusing the remaining candidates

#### Explanation
The raw BM25 values are tens of times larger than the cosine values, so the dense term hardly moves the sum. Either put both on a common scale for each query before weighting, or fuse ranks with RRF, which ignores scales. Both fix the cause.

- **B:** The BM25 range changes from query to query with query length and term rarity. No fixed weight can compensate on every query.
- **D:** For normalized embeddings, inner product equals cosine, so the scale does not change. Even unnormalized, it would not track BM25's scale.
- **E:** This throws away documents found by only one retriever, which hybrid search exists to capture, and the scale problem remains.

### Q24
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Milvus-based retrieval tier must search 50 million embeddings in large query batches at recall@10 ≥ 0.95. CPU search misses throughput targets, while suitable NVIDIA GPUs have capacity. What is the most relevant next experiment?

A. Benchmark a supported cuVS-accelerated index/search configuration against exact-search ground truth at the required recall and batch sizes
B. Tune only Milvus CPU search parameters without rechecking recall
C. Replace the vector index with a reranking NIM over all 50 million passages per request
D. Assume GPU search preserves the desired recall for any index parameters

#### Explanation
cuVS targets GPU-accelerated vector search and indexing. Confirm database integration, memory footprint, build/update behavior, and recall–throughput tradeoffs with the production distribution; using a GPU alone is not a relevance guarantee.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **B:** Parameter changes can trade away the explicit recall requirement, and the question calls for investigating the available GPU path.
- **C:** Cross-encoding the full corpus is not a practical substitute for candidate retrieval.
- **D:** Approximate search trades speed, memory, and recall; parameters must be measured.

### Q25
- domain: D6
- subtopic: D6.6
- objective: 6.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

NeMo Retriever embedding and reranking NIMs sit behind a shared search API. Which component must decide whether a caller may read a document?

A. The embedding vector dimension
B. The NIM model profile
C. The reranker’s highest relevance score
D. Authenticated data access before the NIM model stages

#### Explanation
NIMs provide model capabilities, not a replacement for the application’s document ACL enforcement. Filter authorized candidates before exposing their text to downstream services.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Vector shape does not encode an enforceable access decision.
- **B:** GPU/profile compatibility is not document authorization.
- **C:** Relevance is not permission.

### Q26
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NVIDIA RAG pipeline indexes analyst slide decks by extracting only running text. Questions about arrows between entities and chart trends fail even though text-only retrieval metrics look healthy. What change addresses the missing modality?

A. Use a larger text-only embedding dimension on the same extracted text
B. Use a supported multimodal extraction/embedding path that preserves page images and chart/table context, and pass retrieved evidence to a compatible generation path
C. Use OCR alone and discard page images, table structure, and layout after extracting labels
D. Use the reranker score as a substitute for chart values

#### Explanation
The failure originates in representation. NeMo Retriever and the NVIDIA RAG Blueprint provide multimodal paths, but the selected models and pipeline must support the specific input types. Evaluate visual questions separately from text-only questions and preserve source-page provenance.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Information absent from the extracted representation remains absent.
- **C:** OCR can capture text while still losing the chart trends and visual relationships named in the failure.
- **D:** A relevance score is not the underlying visual evidence.

### Q27
- domain: D6
- subtopic: D6.8
- objective: 6.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, E

A team enables a corrective loop in its RAG agent. An LLM grades the retrieved context for relevance and the draft answer for groundedness. On failure, the agent rewrites the query and retries. In production, some requests take 40 seconds and a few never finish. Traces show repeated rewrite–retrieve cycles on questions the corpus cannot answer. Which TWO changes are MOST appropriate? (Choose two.)

A. Remove the groundedness check, since the relevance check already guarantees that answers are grounded
B. Lower both grading thresholds to zero, so that every first retrieval passes and no retries happen
C. Cap the number of reflection loops and set an overall time budget for each request
D. Let the grader LLM also write the final answer, so that each loop saves one model call
E. When the cap is reached without enough evidence, answer "not found in the knowledge base" (optionally escalating) instead of guessing

#### Explanation
Corrective loops need an explicit stopping rule and a safe terminal state. The GPU-platform RAG Blueprint's reflection feature, for example, bounds refinement with a maximum loop count. When evidence is still insufficient at the cap, abstaining or escalating is the grounded behaviour.

- **A:** Relevant context does not guarantee a grounded answer. The model can still add unsupported claims. Removing the check also does nothing about unbounded looping.
- **B:** This effectively turns the corrective mechanism off and lets ungrounded answers through.
- **D:** Combining roles saves little and removes independent checking. The loop is still unbounded.

### Q28
- domain: D6
- subtopic: D6.9
- objective: 6.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A NVIDIA-based assistant needs relationship traversal over ownership records and semantic search over policies. Which integration preserves both capabilities?

A. Use only a reranking NIM and expect it to traverse graph edges
B. Store graph edges only in the NIM artifact cache
C. Separate graph-query and vector-retrieval functions
D. Set TensorRT-LLM pipeline parallelism to the graph depth

#### Explanation
Graph traversal belongs to the graph/data service; embedding and reranking belong to retrieval model services. Toolkit can compose both as distinct tools.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** Reranking supplied passages does not query a graph database.
- **B:** Artifact caches do not expose graph queries.
- **D:** Model parallelism is unrelated to knowledge-graph traversal.

### Q29
- domain: D6
- subtopic: D6.10
- objective: 6.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NIM proposes SQL for a Toolkit database tool. The team wants structural output control and database access enforcement. Which division is correct?

A. Constrained syntax plus independently restricted execution
B. Use guided decoding as the database permission system
C. Use NIM readiness to approve each SQL statement
D. Use tensor parallelism to isolate database tenants

#### Explanation
The NIM output contract and database execution contract address different risks. Schema/grammar control is useful, but the service must enforce read-only roles and permitted scope.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html).

- **B:** Syntactic constraints do not grant or restrict database privileges.
- **C:** Health status does not evaluate SQL permissions.
- **D:** Inference parallelism is not database authorization.

### Q30
- domain: D6
- subtopic: D6.11
- objective: 6.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A team upgrades only the query embedding NIM while keeping old passage vectors. Both models return the same dimension. Which fact invalidates assuming compatibility?

A. NIM automatically translates all old vectors to a new model
B. The generator’s served-model alias controls vector compatibility
C. An identical HTTP response schema proves identical vector meaning
D. Same dimension does not establish embedding-space compatibility

#### Explanation
Embedding compatibility depends on the model and trained query/passage contract. Re-embed and evaluate a migration when the representation changes.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Inference endpoints do not silently migrate the stored corpus.
- **B:** The answer model does not define the embedding space.
- **C:** Transport schema equality is not representation equality.

### Q31
- domain: D6
- subtopic: D6.12
- objective: 6.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C, E

A regulated insurer requires that every sentence in its assistant's answers be traceable to a specific clause of a specific policy version. Auditors must also be able to reproduce the evidence months later. Which THREE practices BEST support this? (Choose three.)

A. Assign stable chunk IDs, and store the document ID, version, page or section and ingestion timestamp on every chunk
B. Ask the LLM to add source citations from memory after it writes the answer, without passing chunk IDs into the prompt
C. Pass chunk IDs with the retrieved passages, require citations, and verify that each cited chunk was retrieved and supports the claim
D. Keep only the latest version of each policy in the index, so that citations can never point to outdated text
E. Keep superseded document versions or immutable snapshots that old citations resolve to, and log the retrieved chunk IDs for each answer

#### Explanation
Traceability needs three things. Chunks must carry provenance (A). Citations must be tied to what was actually retrieved and checked after generation (C). The cited evidence must still be resolvable and replayable later (E). Together these let an auditor rebuild exactly what the model saw.

- **B:** Citations written from memory are frequently hallucinated. Without IDs in the prompt, nothing links a claim to a retrieved passage.
- **D:** Deleting superseded versions makes answers that cited them months ago impossible to reproduce. Version filtering, not deletion, keeps stale text out of new answers.

### Q32
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NeMo Retriever reranking deployment has a documented 512-token query–passage input limit. Its client truncates 1,800-token legal clauses from the end. Candidate recall is 0.96, but the decisive exception near each clause's end is absent when scored. Which change should be evaluated first?

A. Increase the generator context window while leaving reranker inputs unchanged
B. Construct coherent limit-compatible passages or use a validated compatible longer-input reranker, then retest exception-sensitive ranking
C. Increase vector top_k and keep the same truncation behavior
D. Interpret the low reranker score as proof that the original full clause is irrelevant

#### Explanation
Debug the actual service payload rather than the original document. Reranker model limits and client truncation define which evidence is scored; passage reconstruction must preserve legal qualifiers and provenance.

NVIDIA implementation reference: [Retriever reranking API](https://docs.nvidia.com/nim/nemo-retriever/text-reranking/latest/using-reranking.html).

- **A:** The evidence is lost before generation receives context.
- **C:** The relevant clauses are already candidates.
- **D:** The model scored only the truncated input, not the complete clause.

### Q33
- domain: D6
- subtopic: D6.5
- objective: 6.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A platform team is evaluating NVIDIA cuVS for its vector search tier. All of the following statements about cuVS and its CAGRA index are correct EXCEPT:

A. CAGRA is a graph-based approximate nearest-neighbour index designed for building and searching on GPUs
B. A CAGRA graph built on GPUs can be converted to an HNSW index, so that search can run on CPUs
C. CAGRA returns exact nearest neighbours, so its recall is 1.0 whatever search parameters are used
D. cuVS also offers other index types, such as IVF-PQ and brute-force search

#### Explanation
CAGRA is an *approximate* graph index. Recall depends on build parameters (`graph_degree`) and search parameters (`itopk_size`), and trades off against throughput. Exact results require brute-force (flat) search, which cuVS also provides.

NVIDIA implementation reference: [NVIDIA RAG deployment architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Correct. CAGRA is cuVS's GPU-optimized graph ANN index.
- **B:** Correct. cuVS supports converting CAGRA to HNSW so that GPU-built graphs can be served on CPUs.
- **D:** Correct. cuVS includes IVF-Flat, IVF-PQ and brute-force search alongside CAGRA.

### Q34
- domain: D6
- subtopic: D6.2
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NeMo Retriever embedding model documents a maximum input length. Oversized document passages are being truncated before decisive clauses. Which change addresses the model interface?

A. Coherent passages within the embedding input limit
B. Increase the generator NIM’s max_tokens only
C. Increase vector index efSearch only
D. Set the reranker temperature to zero

#### Explanation
Embedding model input limits apply before indexing. Preserve relevant structure within those limits and validate retrieval after rechunking.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** Generator output length does not change embedding input limits.
- **C:** Search breadth cannot recover text never embedded.
- **D:** Retrieval embedding truncation is not generative sampling.

### Q35
- domain: D6
- subtopic: D6.2
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

An asymmetric NeMo Retriever embedding endpoint supports input_type. A batch contains documents to index rather than user searches. Which input role should be used?

A. query for both sides because searches retrieve documents
B. A reranker model ID as input_type
C. The NIM readiness response as input_type
D. passage for chunks and query for searches

#### Explanation
Asymmetric embedding models are trained for query–passage matching. Follow the selected model’s documented input roles on both sides.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** The model distinguishes the two embedding roles.
- **B:** Model selection and input role are different fields.
- **C:** Health status is not an embedding role.

### Q36
- domain: D6
- subtopic: D6.6
- objective: 6.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A company adds a semantic answer cache in front of its permission-aware RAG assistant. If a new question's embedding is within a similarity threshold of a cached question, the cached answer is returned. Shortly after launch, an intern receives an answer summarizing an executive-only document. Which TWO changes BEST fix this? (Choose two.)

A. Raise the cache similarity threshold so that only near-identical questions ever produce a cache hit
B. Include the user's effective permission set, for example a hash of their groups, in the cache key
C. Add an output guardrail that asks the LLM whether the generated answer seems confidential before returning it
D. Shorten the cache TTL from 24 hours to 1 hour, so that sensitive answers expire from the cache sooner
E. Store source document IDs with each cache entry, and invalidate entries when any source document's ACL changes

#### Explanation
The cache skipped the permission filter. An answer built for one permission set was served to another. Keying the cache by permission set restores isolation (B). Tracking source documents means ACL changes also invalidate answers that were cached before the change (E).

- **A:** An identical question from a user with fewer permissions would still hit the executive's cached answer.
- **C:** An LLM's judgement of "seems confidential" is not authorization, and it cannot know this user's entitlements.
- **D:** A shorter TTL only narrows the window. Leaks still happen within the hour.

### Q37
- domain: D6
- subtopic: D6.7
- objective: 6.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A bank must ingest a backlog of 2 million mixed PDFs (text, tables and charts) with NeMo Retriever extraction within a week. Profiling shows that throughput is limited by the table-structure and chart (graphic-elements) model stages. CPU text extraction and the embedding NIM are underused. What is the BEST way to meet the deadline without losing table and chart content?

A. Disable table and chart extraction for the backlog, and rely on the plain text layer for those documents
B. Scale out the bottleneck model services with more replicas or GPUs, and raise page-level parallelism
C. Add more embedding NIM replicas, because embedding is the final stage of the pipeline
D. Increase the chunk size so that each document produces fewer chunks to process downstream

#### Explanation
Throughput is set by the slowest stage. The extraction pipeline runs its models (page elements, table structure, graphic elements, OCR) as separate services, so the bottleneck stages can be scaled independently. Adding replicas there, and processing more pages in parallel, raises end-to-end throughput without losing content.

NVIDIA implementation reference: [NVIDIA RAG deployment architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** This meets the deadline by giving up exactly the table and chart content the requirement protects.
- **C:** The embedding stage is already underused. Scaling it does not relieve the bottleneck.
- **D:** The time goes into page-level table and chart models before any chunking. Fewer chunks does not change that.

### Q38
- domain: D6
- subtopic: D6.8
- objective: 6.1
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A team is considering HyDE: generating a hypothetical answer with the LLM and embedding it for retrieval instead of the raw query. For which situation is HyDE the LEAST appropriate choice?

A. Queries that depend on exact identifiers the LLM cannot know, such as internal ticket numbers, under a tight latency budget
B. Short, vague user questions whose wording differs sharply from the formal language used in the documents
C. A zero-shot deployment with no labelled in-domain data available for fine-tuning the embedding model
D. Symptom-style questions such as "my screen flickers after sleep", where the relevant documents are written as step-by-step solutions

#### Explanation
HyDE helps when the query and the documents use different vocabulary, because the hypothetical answer "looks like" a document. For exact internal identifiers, the LLM cannot generate the right content, so the hypothetical text may drift away from the identifier. HyDE also adds a full LLM call before retrieval, which a tight latency budget cannot absorb. Lexical or hybrid search with the raw identifier fits better.

- **B:** A vocabulary mismatch is the main case HyDE was designed for.
- **C:** HyDE was proposed as a zero-shot technique that needs no relevance labels.
- **D:** A hypothetical answer describing the fix is closer to the solution documents than the symptom query is.

### Q39
- domain: D6
- subtopic: D6.2
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A new embedding NIM returns a different vector dimension from the existing collection. What migration is required?

A. Pad every old vector with zeros and assume semantic compatibility
B. Change only the collection’s visible name
C. Re-embed into a compatible collection and switch both sides
D. Raise the chat NIM context window

#### Explanation
An embedding model defines the vector representation. Dimension and semantic-space compatibility must hold for both indexed passages and queries.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Matching shape alone does not align independently learned embedding spaces.
- **B:** Names do not change stored vector shape or semantics.
- **D:** Generation context does not repair vector compatibility.

### Q40
- domain: D6
- subtopic: D6.11
- objective: 6.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

An ingestion service upserts chunks with IDs of the form `<doc_id>-<chunk_index>`. When an author shortens a 40-chunk document to 25 chunks, the index keeps returning text that no longer exists in the document. Which TWO changes fix this and prevent it from recurring? (Choose two.)

A. On each update, delete all existing chunks for that doc_id (or diff by chunk ID) before inserting the new set, ideally atomically
B. Increase the HNSW efSearch value, so that the current chunks reliably outrank the stale ones at query time
C. Re-embed the stale chunks with the current model, so that their vectors match the updated document
D. Record a document version on every chunk, and filter retrieval to each document's current version
E. Switch chunk IDs to random UUIDs, so that every upsert creates fresh records instead of overwriting

#### Explanation
The upsert overwrote chunks 0–24 but never touched 25–39, which became orphans. Replacing the document's full chunk set on every update (A) removes the orphans. Version-stamping plus a current-version filter (D) keeps any leftovers out of results, even if a clean-up step fails.

- **B:** efSearch changes search breadth, not which records exist. The orphans are real entries and can still rank highly.
- **C:** Re-embedding removed text keeps content that no longer exists.
- **E:** Random IDs mean nothing is ever overwritten. Every edit would leave a complete stale copy behind.

### Q41
- domain: D6
- subtopic: D6.12
- objective: 6.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NeMo Retriever ingestion job emits text from two versions of the same policy. Which information should the application preserve through embedding and reranking?

A. Only the floating-point embedding values
B. Document identity, version, and source location
C. Only the generator’s temperature
D. Only the NIM container’s startup time

#### Explanation
Retriever stages produce useful model outputs, but the application must carry source metadata through the pipeline. That metadata supports freshness, access checks, and citations.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **A:** Vectors alone do not retain an inspectable source/version record.
- **C:** Sampling does not identify source provenance.
- **D:** Service startup does not identify document authority.

### Q42
- domain: D6
- subtopic: D6.4
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A semiconductor company deploys the NVIDIA RAG Blueprint with hybrid (dense + sparse) search enabled and the default fusion. Its engineers' queries are dominated by part numbers and process-step acronyms. The evaluation set shows that exact lexical matches are under-weighted in the final ranking. What is the BEST configuration change to test first?

A. Disable hybrid search and run sparse-only retrieval, since the engineers' queries are mostly keyword-heavy
B. Increase the embedding model's output dimension so that dense results separate more clearly from sparse ones
C. Replace the reranking NIM with a second sparse retriever, to double the lexical signal in the fused list
D. Switch from the default RRF to weighted hybrid search, raise the sparse weight, and tune on the eval set

#### Explanation
The Blueprint's hybrid search fuses dense and sparse results with RRF by default and offers weighted hybrid search with separate dense and sparse weights. Increasing the sparse weight directly addresses under-weighted lexical matches. Tuning on the evaluation set keeps the dense contribution for paraphrased questions.

NVIDIA implementation reference: [NVIDIA RAG deployment architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Sparse-only retrieval gives up semantic matching for the paraphrased and conceptual questions engineers also ask.
- **B:** Dense vector size does not change how the two lists are balanced during fusion.
- **C:** Dropping the reranker removes precision at the top ranks, and a duplicate sparse retriever adds correlated rather than independent evidence.

### Q43
- domain: D6
- subtopic: D6.3
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A reranking NIM returns indices and relevance scores for input passages. The UI shows incorrect source citations after sorting. Which mapping must be preserved?

A. Map ranking indices to the submitted candidate records
B. Treat each score as a document ID
C. Use the generator’s token IDs as source IDs
D. Sort the metadata independently from the passages

#### Explanation
The reranker’s output must be joined to the candidate list according to its documented response contract. Keep text, identity, ACL metadata, and provenance together.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/retriever/latest/).

- **B:** A relevance value is not an identity.
- **C:** Generation tokens do not identify retrieved records.
- **D:** Independent sorting breaks passage–source association.

### Q44
- domain: D6
- subtopic: D6.6
- objective: 6.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C, D

A SaaS vendor hosts RAG for 4,000 tenants in one vector database. 3,950 tenants have fewer than 5,000 chunks each. 50 enterprise tenants have 5–50 million chunks each and contracts that require isolated storage and deletion on offboarding. Which THREE design choices are MOST appropriate? (Choose three.)

A. Create a separate collection for every one of the 4,000 tenants, including the smallest ones
B. Keep small tenants in a shared collection, filtered by a server-enforced tenant ID such as a partition key
C. Give each enterprise tenant its own collection or dedicated partition, so that offboarding means dropping that unit
D. Derive the tenant filter from the authenticated request context, never from the prompt or from LLM output
E. Put all tenants in one index, and remove other tenants' results by post-filtering after the ANN search

#### Explanation
A tiered design fits the skewed distribution. Small tenants share a collection with an enforced tenant key (B), which avoids per-collection overhead. Large contractual tenants get isolated units that are easy to drop (C). In both tiers the tenant scope comes from authentication, not from model output (D).

- **A:** Thousands of tiny collections waste memory and index overhead, and many databases limit how many collections they support.
- **E:** Post-filtering in a shared index can return few or no results for small tenants, and it does not give the enterprise tenants isolated storage or clean deletion.

### Q45
- domain: D6
- subtopic: D6.10
- objective: 6.5
- type: single
- difficulty: hard
- focus: foundation
- answer: C

Executives ask a text-to-SQL agent for "active customers last month". Different runs return 41,200, 38,900 and 44,050. The model sometimes counts customers with any login, sometimes any purchase, and sometimes any open contract. The SQL is syntactically valid every time. Which fix BEST addresses the root cause?

A. Set the model's temperature to 0, so that the agent always generates the same SQL for the same question
B. Include the full DDL of every table in the prompt, so that the model can infer the intended definition itself
C. Define governed metrics as verified views or queries, have the agent use them, and ask for clarification when a term is ambiguous
D. Run each question three times and return the median of the three results, to smooth out the variation

#### Explanation
The disagreement is semantic: "active customer" has no single definition in the schema. A semantic layer, or verified metric views and queries, encodes the definition the business agreed on. The agent maps business terms to those definitions and asks when a term is ambiguous, so answers are consistent and defensible.

- **A:** Temperature 0 makes one arbitrary definition repeatable, but rephrasing still changes it, and nothing makes it the *right* definition.
- **B:** The schema shows the columns but not which business definition applies. More DDL can also add confusion.
- **D:** A median of three different definitions is a number no one defined.

### Q46
- domain: D6
- subtopic: D6.11
- objective: 6.3
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A search team maintains 12 million chunks in a dense index. Several changes are planned for next quarter. Which planned change does NOT require recomputing the stored passage embeddings?

A. Replacing the embedding model with a newer release from the same model family and dimension
B. Adding a "region" metadata field to existing chunks so that queries can filter on it
C. Changing the chunking strategy from 512-token windows to section-based chunks
D. Prepending each chunk's section-heading path to the text that is embedded

#### Explanation
Metadata sits beside the vector and is used for filtering. It does not change the embedded text or the model, so a metadata update is enough.

- **A:** A new model release produces a different vector space. Every passage must be re-embedded, even within the same family.
- **C:** New chunk boundaries mean new chunk texts, which need new embeddings.
- **D:** Changing the embedded text, even by prepending headings, changes the vectors.

### Q47
- domain: D6
- subtopic: D6.8
- objective: 6.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit agent must choose between a local document retriever and a live inventory API. The documents use NeMo Retriever NIMs. Where should the two capabilities be exposed for agent selection?

A. As two NIM GPU profiles selected by document title
B. As alternative Triton readiness probes
C. As two names for the same embedding vector
D. Separate Toolkit retrieval and live-API functions

#### Explanation
Toolkit presents tools to the agent; Retriever NIMs implement retrieval-related model stages. Keep capability selection and model serving separate.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/functions-and-function-groups/index.html).

- **A:** Profiles are model execution configurations, not business tools.
- **B:** Health probes are not agent capabilities.
- **C:** Embeddings do not execute live inventory requests.

### Q48
- domain: D6
- subtopic: D6.9
- objective: 6.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, E

An aerospace maintenance assistant must answer "Which service bulletins apply to aircraft whose engines were overhauled at the Tulsa shop and have since reported vibration events?". The team has a knowledge graph (aircraft, engines, shops, bulletins, events) and a vector index over free-text maintenance logs. Which TWO design elements BEST combine them? (Choose two.)

A. Use vector or keyword search to find entry points, such as log entries describing vibration, and link them to graph nodes through stored entity IDs
B. Replace the graph with larger vector chunks that contain each aircraft's entire maintenance history in one passage
C. Follow the vector index's own nearest-neighbour links (the HNSW graph) to move between related aircraft records
D. Ask the LLM to infer overhaul locations from its pretraining knowledge of how airlines usually operate
E. Traverse typed relationships in the graph, such as engine → overhaul shop and aircraft → applicable bulletin, and return the path with the source log passages

#### Explanation
Hybrid GraphRAG uses each store for what it does best. Semantic search over unstructured logs finds "vibration" events however they are phrased, and entity IDs link those events to graph nodes (A). Typed graph traversal then answers the relational multi-hop part exactly, with the path and source passages as evidence (E).

- **B:** Huge chunks dilute embeddings and still leave the LLM to join across aircraft by reading.
- **C:** HNSW links connect vectors that are near each other in embedding space, not domain relationships. They carry no "overhauled at" meaning.
- **D:** Pretraining knowledge knows nothing about this operator's shop records and would hallucinate.

### Q49
- domain: D6
- subtopic: D6.1
- objective: 6.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A news-monitoring service ingests about 3 million short articles per day (median 400 tokens, each covering one story). A proposal would replace its recursive character splitter with semantic chunking, which embeds every sentence and splits where similarity between adjacent sentences drops. An offline evaluation on 500 queries shows no measurable retrieval gain. What is the BEST decision?

A. Keep recursive splitting: semantic chunking adds a sentence-level embedding pass at this volume with no measured gain
B. Adopt semantic chunking anyway, since it produces more meaningful chunk boundaries for every type of document
C. Adopt semantic chunking, and keep adjusting its similarity threshold until the 500-query evaluation finally shows a gain
D. Stop chunking the articles entirely, and embed only each article's headline to cut ingestion cost further

#### Explanation
Short, single-topic articles have few internal topic shifts, so semantic boundaries add little. The evaluation confirms it. Semantic chunking would still add an embedding call for every sentence across about 3 million articles a day. Without a measured gain, the cheaper method wins.

- **B:** "Always better" is not true. The benefit depends on the documents and should be proven by evaluation, which here found none.
- **C:** Tuning until a small evaluation set shows a gain risks overfitting to those 500 queries, and the cost remains.
- **D:** Headlines alone drop most of the content that questions ask about. The articles already fit comfortably in a chunk or two.

### Q50
- domain: D6
- subtopic: D6.12
- objective: 6.4
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A hospital's incident-report RAG corpus is redacted before indexing by replacing every detected name with "[REDACTED]". Staff can no longer retrieve reports about named medical devices, such as a specific infusion-pump model. They also cannot trace several reports about the same patient, which quality reviews require. Patient identities must still stay out of the index. Which change BEST meets both needs?

A. Stop redacting before indexing, and mask patient names only in the LLM's generated output
B. Redact only in the prompt sent to the LLM, keeping the raw text in the index for better retrieval
C. Redact by entity type, keeping device names, and give each patient a consistent pseudonym with the mapping stored separately
D. Remove every incident report that mentions a patient from the index, so that no identity can ever be retrieved

#### Explanation
Blanket redaction removes useful non-personal entities and breaks linkage between reports. Entity-type-aware redaction keeps product and device names. Consistent pseudonyms (the same patient always becomes "Patient-4821") keep reports linkable without exposing identity, and the re-identification mapping is kept under separate access control.

- **A:** Raw identities would sit in the index and embeddings, which violates the requirement.
- **B:** The index still holds raw identities, which is the same violation. Only the prompt is cleaned.
- **D:** This destroys most of the corpus that the quality reviews need.

