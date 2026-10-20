---
id: D06-LAB01
title: "Chunkers compared: fixed, recursive, structure-aware"
subtopics: [D6.1, D6.7, D6.2]
minutes: 45
live: optional
---
# Lab 1 · Chunkers compared: fixed, recursive, structure-aware

## Goal
Build three chunkers over the same Markdown handbook and measure which one lets a retriever
return **one chunk that contains the whole answer**. You will see why heading breadcrumbs and
atomic tables often matter more than chunk size or overlap.

## Exam mapping
- Choosing a chunking strategy for a corpus with headings and tables. A fixed window cuts
  tables away from their header row and separates facts from the heading that qualifies them (D6.1).
- What overlap buys you and what it costs. Overlap is not a free accuracy knob (D6.1).
- Why extraction output (element type, table structure, section titles) from a pipeline such as
  NeMo Retriever extraction should drive chunking instead of raw text windows (D6.7).
- Passage-vs-query embedding (`input_type`) at index and query time (D6.2).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D06-knowledge-integration/labs/lab01_chunking
```

## Steps
1. **TODO 1 `fixed_chunks`**: character windows of `size` with step `size - overlap`. Reject
   `overlap >= size`. Record `start` offsets.
2. **TODO 2 `_split_recursive`**: split on the coarsest separator that appears (`"\n\n"`, then
   `"\n"`, `". "`, `" "`, `""`). Keep the separator on the left piece and recurse only into pieces
   that are still too long.
3. **TODO 3 `_merge_with_overlap`**: greedily pack pieces up to `size`. After you emit a chunk,
   drop pieces from its front until at most `overlap` characters remain. Those whole pieces start
   the next chunk.
4. **TODO 4a `_split_table`, 4b `structure_chunks`**: parse headings and table blocks
   (`_parse_sections` is provided). Emit chunks that never cross a heading and start with the
   breadcrumb `H1 > H2`. Keep a table whole when it fits. Otherwise split it by rows and repeat
   the header row in every part.
5. **TODO 5 `evaluate_hit_rate`**: embed chunks with `input_type="passage"` and questions with
   `"query"`, then rank by exact cosine. A case counts as a hit if one top-k chunk contains
   **all** required facts.

## Run & grade
```bash
LAB_TARGET=starter python -m pytest .     # grade your starter (fails with NotImplementedError until done)
python -m pytest .                        # reference solution
PYTHONPATH=../../.. python solution.py    # demo: chunk previews + hit@k per strategy
```
Offline, the demo prints `hit@1: fixed=0.67 recursive=0.50 structure=1.00`. The HashEmbedder
is lexical, so this toy result mostly measures whether the chunk holds the words and facts the
question needs. That is the part chunking controls.

## Live mode
Run `export NVIDIA_API_KEY=nvapi-...` (or `NIM_BASE_URL=http://localhost:8000/v1` for a
self-hosted embedding NIM), then run `python solution.py`. `get_embedder()` returns
`NIMEmbedder` (default `nvidia/nv-embedqa-e5-v5`, 512-token input limit). Look for two things:
- The ranking changes and becomes semantic. Structure-aware chunking should still win on the
  table questions, because no embedding can recover a header row that is not in the chunk.
- Remove the breadcrumb prefix and rerun. The Starter/Enterprise refund questions get confused
  because both passages say "The refund window is N days".

## Checkpoints
1. Run `compare(HashEmbedder(), size=160, overlap=0)` and then `overlap=40`. The `fixed` hit rate
   falls from 0.83 to 0.50. Why can more overlap *hurt*, and what does that say about overlap as a
   tuning knob? (Hint: overlap moves every boundary after the first one.)
2. The structure chunker uses no overlap. What replaces it?
3. With a 512-token embedding model, what happens to a 900-token table chunk if you rely on
   `truncate: END`?
4. Which extraction metadata would you want from a PDF pipeline so that this chunker works on
   PDFs, not just Markdown?

## Stretch goals
- Add a **semantic chunker**: split between sentences where the embedding similarity of
  neighbouring sentences drops below a percentile threshold. Compare it on the handbook.
- Add **parent-child retrieval**: index small chunks but return the whole parent section to the LLM.
- Put the chunk token count (not character count) under a budget, using a whitespace tokenizer as a proxy.
