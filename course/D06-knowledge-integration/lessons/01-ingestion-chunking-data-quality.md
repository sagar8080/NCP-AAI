---
id: D06-L01
title: "Ingestion: Multimodal Extraction, Chunking and Data Quality"
subtopics: [D6.7, D6.1, D6.12]
minutes: 40
---
# Ingestion: Multimodal Extraction, Chunking and Data Quality

> After this lesson you will be able to design an ingestion pipeline for a mixed corpus of PDFs,

## Scope and prerequisites

**Prerequisites:** Document structure, metadata and source provenance.

**Official study-guide objective references:** 2.2, 6.3, 6.4, 7.5. **Local course tags:** D6.7, D6.1, D6.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The ingestion pipeline
2. Multimodal extraction (D6.7)
3. Chunking strategies (D6.1)
4. Data quality before indexing (D6.12)

## Problem and design context

Most RAG failures that look like "the LLM hallucinated" start at ingestion. Common causes:
- the table was flattened into a run of numbers;
- the chart was never read;
- the fact was split from the heading that says which product it applies to;
- the same policy was indexed three times in three versions;
- an employee's phone number now sits in a vector store with no deletion path.

The exam tests ingestion as *decisions under constraints*. A typical stem: "financial PDFs with
nested tables, answers must cite page numbers, and the index must honour GDPR erasure. Which
pipeline?" You need to know what each stage does and what it cannot fix later.
Retrieval-time techniques such as reranking, hybrid search and query rewriting cannot recover
information that was destroyed at ingestion.

## The ingestion pipeline

```text
 sources ──> extract ──> normalise ──> clean ──> chunk ──> enrich ──> embed ──> index
 (PDF,       (layout,    (to text +    (dedupe,   (units    (metadata, (passage   (vectors +
  DOCX,       tables,     structured    PII        of        ACLs,      embeddings) sparse +
  PPTX,       charts,     elements)     redaction, retrieval) titles,               payload)
  HTML,       OCR,                      boiler-               breadcrumbs,
  images,     ASR)                      plate)                provenance)
  audio)
```

Every arrow is a place where you can lose information. There are two principles:
1. **Extract structure, don't just extract text.** Element type (paragraph, title, table,
   chart, image), page number, bounding box and section path are all inputs to chunking and to
   citations.
2. **Clean before you embed.** Anything you embed is copied into vectors, caches and
   backups. Redaction and deduplication must happen *upstream* of the embedding call.

## Multimodal extraction (D6.7)

A PDF is a set of drawing instructions, not a document model. Four approaches exist, and they
differ in fidelity and cost:

| Approach | What it recovers | Typical failure |
|---|---|---|
| Text-layer extraction (e.g. pdfium) | Characters in reading order (mostly) | Tables lose their grid. Scanned pages come back empty. Multi-column layouts interleave. |
| OCR on page images | Text from scans and text-as-image | Still no structure. Tables become rows of tokens. |
| Layout/object detection + specialised models | Page elements (tables, charts, titles, infographics). Table structure (rows/cols/cells). Chart elements (axes, labels, values). | More GPU time per page. Needs orchestration. |
| Vision-language model (VLM) parsing or captioning | Semantics of charts and images as text | Slowest. Can hallucinate numbers in a chart description. |

For tables, a **structure-preserving representation** is the key idea. Emit a Markdown or HTML
table, or one text line per row with its header, so that "Q3 revenue EMEA = 41.2" survives as a
retrievable unit. For charts, extract the data or generate a description of the trend and store
it as text linked back to the image and page. For images you can caption them, which makes them
text-retrievable. Alternatively, use a multimodal embedding model that embeds the page image
directly.

## Chunking strategies (D6.1)

A chunk is the unit of **retrieval** and the unit of **context** the LLM sees. It has to be
small enough to be specific: one topic per embedding, so similarity is not diluted. It also has
to be large enough to be self-contained, carrying the fact *and* what the fact is about.

| Strategy | Mechanism | Strength | Weakness |
|---|---|---|---|
| **Fixed-size** | Windows of N tokens or characters, optional overlap | Trivial, predictable size, fast | Cuts sentences, tables and sections at arbitrary points |
| **Recursive** | Split on the coarsest boundary that fits (`\n\n` → `\n` → sentence → word), then pack up to N | Respects natural boundaries cheaply. A good default for prose. | Ignores document semantics such as headings and tables |
| **Semantic** | Embed sentences and cut where the similarity between neighbours drops | Topic-coherent chunks | An embedding call per sentence at ingest. Chunk sizes vary. Threshold tuning. |
| **Structure-aware** | Follow the document model: sections, list items, table rows, slides, code blocks | Keeps tables and sections intact. Can prefix heading breadcrumbs. | Needs good extraction. Format-specific code. |
| **Parent–child / small-to-big** | Index small chunks, return their parent section to the LLM | Precise matching with enough context for generation | More storage. Two-level bookkeeping. |

**Overlap** repeats the tail of chunk *i* at the head of chunk *i+1*. It protects facts that
straddle a boundary. It is not free:
- It multiplies the chunk count by about `size / (size − overlap)`.
- It returns near-duplicate chunks that waste the top-k budget.
- It moves every later boundary, so a larger overlap can *lower* the hit rate on a given corpus.
  Lab 1 shows this.

Typical starting points are 10–20% overlap for fixed or recursive chunking. Structure-aware
chunks usually need little or none, because the breadcrumb restores context.

**Contextual headers**: prefix each chunk with `Title > Section > Subsection`. Compare the
passage "The refund window is 60 days" (which plan?) with "Handbook > Enterprise plan: The
refund window is 60 days". This is the cheapest high-impact chunking trick. More elaborate
variants use an LLM to write a one-sentence situating context per chunk.

**Size vs. the embedding model**: every embedding model has a maximum input length. Anything
beyond it is truncated, silently if the API is configured with `truncate: END`, and the tail of
the chunk never influences its vector. Chunk size must be set in *tokens of the embedding
model*, below that limit.

```mermaid
flowchart LR
  A[Section: Rate limits] --> B{table fits in budget?}
  B -- yes --> C[one table chunk<br/>breadcrumb + header + all rows]
  B -- no --> D[split by rows<br/>repeat header row in every part]
  A --> E[prose] --> F[recursive split within the section<br/>never across headings]
```

## Data quality before indexing (D6.12)

- **Deduplication**:
  - Exact duplicates can be caught by a hash of normalised text.
  - Near duplicates, such as versions, boilerplate footers or mirrored pages, need MinHash/LSH or
    embedding similarity above a threshold.
  - Duplicates waste top-k slots, bias answers toward the most-copied text, and make deletes
    incomplete.
  - Dedupe *within* an access-control scope. Merging two copies with different ACLs either
    hides content from a legitimate group or widens access.
- **PII redaction before indexing**: detect and replace with typed placeholders (`[EMAIL]`,
  `[SSN]`) or pseudonyms *before* chunking and embedding.
  - Regexes catch structured identifiers: e-mails, phone numbers, card numbers (validate with
    Luhn), national IDs.
  - Names and addresses need NER models or a PII detection service.
  - Redacting at *answer time* leaves the PII in the index, the vectors, the backups and any
    retrieved-context logs. Embeddings can leak information about the text they encode.
- **Provenance**: store `doc_id`, `chunk_id`, source URI, page, section path, version or
  hash, and ingestion time on every chunk.
  - Provenance powers citations ("[2] leave-policy.pdf p.4").
  - It enables deletes and re-indexing by document.
  - It supports audits that ask why the agent said something.
  - A chunk without provenance cannot be cited, corrected or erased.
- **Boilerplate and noise**: strip navigation, headers and footers repeated on every page,
  and cookie banners. They create strong false matches.

## Implementation walkthrough

A structure-aware chunker with breadcrumbs and atomic tables, condensed from Lab 1:

```python
def structure_chunks(markdown: str, size: int) -> list[Chunk]:
    chunks = []
    for path, blocks in parse_sections(markdown):          # [(("Handbook","Rate limits"), [("text",..),("table",..)])]
        crumb = " > ".join(path)
        budget = size - len(crumb) - 1
        for kind, block in blocks:
            if kind == "table":
                parts = [block] if len(block) <= budget else split_table_by_rows(block, budget)  # header repeated
            else:
                parts = pack(recursive_split(block, budget), budget)
            chunks += [Chunk(f"{crumb}\n{p}", heading_path=path, kind=kind) for p in parts]
    return chunks
```

PII redaction runs before anything is stored (Lab 3):

```python
clean, counts = redact_pii(doc.text)          # "[EMAIL]", "[PHONE]", Luhn-validated "[CARD]"
content_hash = sha256(normalise(clean))       # used for dedupe and change detection
chunks = chunk(clean)                          # only clean text is chunked and embedded
```

Evaluate chunking with a retrieval metric, not by eye. Build 20–50 question → required-facts
pairs from real user questions and measure hit@k: the fraction of questions where one top-k
chunk contains *all* the facts. Compare strategies and sizes on that number (Lab 1), then
confirm with end-to-end RAG metrics (D3.3).

## NVIDIA implementation

- **NeMo Retriever extraction**: the open-source ingestion framework that started as
  **NV-Ingest**. Current NVIDIA docs present it as the NeMo Retriever Library.
  - It parses PDFs, Office documents (DOCX, PPTX), HTML, images, audio and video.
  - It splits them into pages and classifies page elements.
  - It extracts text, tables, charts and infographics, applying OCR where needed.
  - It emits structured elements with metadata (content type, page, location) and can embed them
    for storage in a vector database.
  - It is **not** a RAG application: it does not retrieve or answer.
- **Extraction NIMs** used in the RAG Blueprint:
  - `nemotron-page-elements-v3`: detects tables, charts, titles and infographics on a page.
  - `nemotron-table-structure-v1`: rows, columns and cells.
  - `nemotron-graphic-elements-v1`: chart components.
  - An OCR NIM (Nemotron OCR). PaddleOCR is also listed.
  - Optionally **Nemotron Parse**, for a VLM-style PDF parse that understands structure.
- **Ingestion knobs in the NVIDIA RAG Blueprint** (from its best-practices doc):
  - `APP_NVINGEST_CHUNKSIZE` (default 512) and `APP_NVINGEST_CHUNKOVERLAP` (default 150).
  - `APP_NVINGEST_EXTRACTTABLES` and `APP_NVINGEST_EXTRACTCHARTS` (default true).
  - `APP_NVINGEST_EXTRACTINFOGRAPHICS` and `APP_NVINGEST_EXTRACTIMAGES` for image captioning with a VLM (default false).
  - `APP_NVINGEST_PDFEXTRACTMETHOD` (`pdfium` by default, `nemotron_parse` as an option).
  - Each extra extraction improves accuracy on documents that contain those elements, and each
    one costs ingestion time and GPU.
- **Multimodal embeddings**: the embedding NIM catalogue includes a vision-language embedder
  (`nvidia/llama-nemotron-embed-vl-1b-v2`), which lets you embed page images directly instead of
  only their extracted text.
- **Acceleration**: GPU-accelerated data-prep libraries such as RAPIDS cuDF (dataframe-style
  cleaning and dedupe) apply to large corpora (D7.12). Treat throughput claims as
  workload-dependent.
- **Citations**: the RAG Blueprint returns the retrieved chunks with its responses as citations.
  This only works if provenance metadata was preserved at ingest.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Text-layer extraction only | Born-digital prose, few tables | Scans, tables with numbers users ask about, charts | Cheapest, CPU |
| Layout + table/chart NIMs (NeMo Retriever extraction) | Financial or technical PDFs, slide decks, anything with tables/charts | Pure plain text, where it is overkill | GPU per page, higher ingest time. Query cost unchanged. |
| VLM parsing or captioning | Charts and infographics whose meaning is visual | Numbers must be exact and auditable (verify against extracted data) | Highest ingest cost. Risk of hallucinated descriptions. |
| Fixed-size chunks | Baselines, homogeneous logs or transcripts | Documents with headings and tables | Lowest |
| Recursive chunks | General prose, a default | Tables, code, forms | Low |
| Semantic chunks | Long unstructured text with topic shifts | Tight ingest budgets, structured docs | An embedding call per sentence at ingest |
| Structure-aware + breadcrumbs | Manuals, policies, wikis, PDFs with a good element model | No reliable structure in the source | Medium code complexity. Best hit rate on structured docs. |
| Parent–child | Precise matching needed but answers need surrounding context | Tight context budgets | Extra storage, two-level lookup |

## Exam distinctions

- *"Increase chunk overlap to fix table questions."* Overlap does not re-attach a header row
  to row 37 of a table. Structure-aware table handling does.
- *"Bigger chunks are always safer because they contain more context."* They dilute the
  embedding (many topics in one vector), eat context budget, and may exceed the embedding
  model's token limit, where the tail is truncated and never embedded.
- *"Redact PII in the LLM output, and the index is compliant."* The PII still lives in chunks,
  vectors, backups and logs. Redact before indexing, and keep a deletion path.
- *"Semantic chunking is the best strategy."* It costs embeddings at ingest and does not know
  about tables or headings. On structured documents, structure-aware usually wins.
- *"NeMo Retriever extraction (NV-Ingest) is a RAG server."* It extracts, and optionally
  embeds and stores. Retrieval and generation are other components, such as the RAG Blueprint's
  RAG server.
- *"OCR solves tables."* OCR gives you characters. Table *structure* (which cell belongs to
  which header) needs table-structure recognition.
- *"Deduplicate everything globally."* Dedupe across different ACLs changes who can see what.
  Scope it.

## Technical self-assessment

1. Your RAG answers "What is the EMEA revenue in Q3?" with the APAC number. The table was
   extracted with pdfium into one text block, and fixed 512-token chunking was applied. Name
   two ingestion changes, in order of impact.
   <details><summary>Answer</summary>First, extract table structure (NeMo Retriever table-structure / page-elements models) and emit the table as rows with headers (Markdown/HTML), so each row keeps its column labels. Second, chunk structure-aware: keep the table atomic, or split by rows and repeat the header, with a breadcrumb (document > section > table title). Overlap or a bigger chunk size would not bind "EMEA" to the right cell.</details>
2. Why must PII redaction happen before embedding rather than at generation time?
   <details><summary>Answer</summary>Everything embedded is persisted as chunk text, vectors, backups, caches and retrieval logs. Output-side redaction leaves all of those copies in place, so erasure requests cannot be honoured, and other retrieval paths (debug UIs, evaluation dumps) can expose the data. Redacting upstream means no downstream store ever contains it.</details>
3. The embedding model accepts 512 tokens and your chunks average 900. Nothing errors. What is
   happening, and how do you detect it?
   <details><summary>Answer</summary>The API is truncating inputs (e.g. `truncate: END`), so only the first ~512 tokens of each chunk shape its vector. Facts in the tail are unretrievable by similarity even though they are shown to the LLM when the chunk is returned. Detect it by measuring chunk length in the embedder's tokenizer, or by setting truncate to NONE in a test run so over-length inputs error out. Then re-chunk below the limit.</details>

## Applied exam analysis

**Existing course bank Q21 · D6.1.** A pharmaceutical QA team faces a trade-off it cannot tune away. With 128-token chunks, retrieval precision is high, but the LLM lacks surrounding context such as the dosing conditions stated two paragraphs earlier. With 1,024-token chunks, the context is sufficient, but the embeddings are diluted and recall@5 drops. The LLM context budget allows about 4,000 tokens of evidence. Which approach BEST resolves the trade-off?

- **A.** Use 512-token chunks as a compromise between the two sizes, and increase top-k from 5 to 8 to recover the lost recall
- **B.** Index small chunks for matching, keep a pointer to each chunk's parent section, and pass the deduplicated parents to the LLM
- **C.** Embed 1,024-token chunks with a model that has a longer input limit, so that no chunk text is truncated at all
- **D.** Keep the 128-token chunks and have the LLM ask for more context in a second turn whenever it is unsure

**Answer: B.** Small-to-big (parent-document) retrieval separates what you match on from what you generate from. Small chunks give sharp embeddings for recall. Their parent sections, deduplicated to fit the roughly 4,000-token budget, give the LLM the surrounding conditions. It removes the trade-off instead of splitting the difference.

- **A:** A compromise size is somewhat worse on both measures. It does not remove the dilution or the missing-context problem.
- **C:** The problem is dilution across topics, not truncation. A longer input limit keeps the same diluted 1,024-token vectors.
- **D:** This adds an unreliable extra turn. The model often does not know which context it is missing, and latency doubles.

## References

- NeMo Retriever extraction / Library overview: https://docs.nvidia.com/nemo/retriever/latest/extraction/overview/
- NVIDIA RAG Blueprint (architecture, extraction NIMs): https://github.com/NVIDIA-AI-Blueprints/rag
- RAG Blueprint best-practice settings (chunk size/overlap, extraction toggles): https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/accuracy_perf.md
- NeMo Retriever text embedding NIM support matrix: https://docs.nvidia.com/nim/nemo-retriever/text-embedding/latest/support-matrix.html
- NVIDIA blog, multimodal PDF extraction with NeMo Retriever: https://developer.nvidia.com/blog/nvidia-nemo-retriever-delivers-accurate-multimodal-pdf-data-extraction-15x-faster/
- LangChain text splitters package (RecursiveCharacterTextSplitter): https://github.com/langchain-ai/langchain/tree/master/libs/text-splitters
- Liu et al., "Lost in the Middle" (why context placement and size matter): https://arxiv.org/abs/2307.03172
- Broder, "On the resemblance and containment of documents" (MinHash near-dup detection): https://doi.org/10.1109/SEQUEN.1997.666900
