---
id: D06-LAB03
title: "A governed index: PII redaction, ACL pre-filtering, incremental sync"
subtopics: [D6.6, D6.11, D6.12, D6.2]
minutes: 60
live: optional
---
# Lab 3 · A governed index: PII redaction, ACL pre-filtering, incremental sync

## Goal
Wrap a vector index in the data-handling rules that production RAG needs:
- PII is redacted **before** it is indexed.
- Document permissions and metadata are enforced as **pre-filters**.
- Re-indexing is incremental and idempotent, and it handles deletes.
- Duplicates are skipped.
- An embedding-model change is detected instead of silently mixing vector spaces.
- Every hit carries provenance for citations.

## Exam mapping
- Permission-aware retrieval. Filtering after top-k both starves users of results and is fragile
  security. Filter inside the search, and propagate source ACLs onto every chunk (D6.6).
- Freshness. Content hashes avoid re-embedding unchanged docs. Metadata-only changes (e.g. a
  tightened ACL) must take effect without re-embedding. Deleting at the source must delete in
  the index. A new embedding model means a full re-embed, because old and new vectors are not
  comparable (D6.11).
- Data quality. Dedupe, redact PII *before* chunking and embedding (a vector of a text with an SSN
  is still derived from the SSN), keep provenance (D6.12).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D06-knowledge-integration/labs/lab03_governed_index
```

## Steps
1. **TODO 1 `redact_pii`**: replace PII with typed placeholders. Card numbers go first and are
   checked with Luhn, so order IDs survive. Then SSNs, e-mails and phone numbers. Return the
   clean text and a count per type.
2. **TODO 2 `GovernedIndex.upsert`**:
   1. Redact the text, then compute a content hash and a metadata/ACL hash.
   2. Return `duplicate` when the same content already exists under another doc_id **with the same ACL**.
   3. Return `unchanged` when neither hash changed.
   4. Return `metadata_updated` when only the metadata hash changed, and update the chunk payloads in place without embedding.
   5. Return `updated` when the content changed, and delete the old chunks first.
   6. Otherwise return `added`.
3. **TODO 3a `delete`, 3b `sync`**: a hard delete clears the chunks, the hashes and the dedupe
   links. `sync` upserts every source doc, then deletes every known doc that is missing from the
   source.
4. **TODO 4a `matches`, 4b `search`**:
   1. Refuse to search when any chunk was embedded with another model.
   2. **Pre-filter** by ACL (the user's groups intersect the chunk's groups) and by the metadata filter (`$in`, `$gte`, `$lte`).
   3. Embed the query with `input_type="query"` and rank the permitted chunks.
   4. Return `doc_id`, `chunk_id` and `source` with every hit.
5. **TODO 5 `reembed_all`**: re-embed every chunk whose `embed_model` differs from the current
   model.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest .
python -m pytest .
PYTHONPATH=../../.. python solution.py
```
The demo shows several behaviours:
- The redacted text that is stored.
- Three users with different groups asking the same salary question: only `hr-comp` sees the
  salary bands.
- A second sync after an ACL was tightened and a doc was deleted, which re-embeds 0 texts.
- A model switch that makes search refuse until `reembed_all()` runs.

## Live mode
With `NVIDIA_API_KEY` set, the demo embeds with `NIMEmbedder` (`nvidia/nv-embedqa-e5-v5`, 1024-d).
Observe:
- The name "Dana Kim" survives redaction. Regexes catch structured PII only. Names need an NER
  model or a PII service.
- If you switch `NIM_EMBED_MODEL` between runs without calling `reembed_all()`, the dimensions
  differ, so the failure is loud. Two models with the **same** dimension fail silently, which is
  why the index records `embed_model` per chunk.

## Checkpoints
1. `search_postfilter` returns `[]` for the engineer in the test, although an engineering doc
   exists. Explain the mechanism. Then name a *security* reason, not only a recall reason, to
   prefer pre-filtering.
2. Why is deduplication scoped to the same ACL?
3. A user exercises the right to erasure. Which stores besides the vector index might still hold
   their data? Think of caches, conversation memory, eval sets and logs.
4. Your vector DB supports only post-filtering with HNSW. What can you do? Consider per-tenant
   partitions or collections, larger `k` with iterative search, and filtered-search support in the
   engine (cuVS CAGRA supports filtered search).

## Stretch goals
- Add soft deletes (tombstones) with a compaction step. Then explain why tombstoned vectors
  still cost recall in graph indexes until compaction.
- Add a blue/green re-embed: build a new collection with the new model, run a recall check on a
  golden query set, then swap an alias atomically.
- Add `valid_from` / `valid_to` metadata and a default "current only" filter.
