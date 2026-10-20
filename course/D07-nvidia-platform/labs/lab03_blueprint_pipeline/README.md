---
id: D07-LAB03
title: "Compose a Blueprint-style RAG agent: extract → embed → rerank → generate → guardrail"
subtopics: [D7.3, D7.4, D7.5, D7.12]
minutes: 55
live: optional
---
# Lab 3 · Compose a Blueprint-style RAG agent pipeline

## Goal
The NVIDIA RAG Blueprint is a composition of NIMs and services. It covers multimodal extraction, an embedding NIM, a cuVS-accelerated vector database, a reranking NIM, an LLM NIM and optional NeMo Guardrails with NemoGuard NIMs. In this lab you build the same composition from small pluggable interfaces and enforce the invariants that matter in production:

| Stage | Component in the Blueprint | Invariant you implement |
|---|---|---|
| extract | NeMo Retriever extraction (page elements, table structure, OCR) | tables stay whole as structured chunks, with page provenance |
| embed | NeMo Retriever embedding NIM | passages use `input_type="passage"`, queries use `"query"`; the index remembers its embedding model |
| retrieve + rerank | vector DB (cuVS) + reranking NIM | dense top-k for recall, then the reranker chooses the final top-n |
| guard | NeMo Guardrails + JailbreakDetect / TopicControl / ContentSafety NIMs | input rails run before any retrieval or LLM call; output rails run on the answer |
| generate | LLM NIM (for example, Nemotron) | numbered context and citations mapped back to chunk IDs |

## Exam mapping
- *"Answers mix up table rows and fiscal years"* → fix extraction (structured table chunks), not chunk size or the embedder (D7.4, D6.7).
- *"We switched embedding models and retrieval collapsed"* → vectors from different models aren't comparable, so re-index (D6.11).
- *"Where does the NemoGuard JailbreakDetect NIM plug in?"* → as an input rail, before the agent spends tokens or touches tools (D7.3).
- *"Reranking adds latency. Is it worth it?"* → it runs only on the top-k candidates. Larger top-k gives better recall, and the reranker gives precision (D6.3).
- *"Which Blueprint do I start from?"* → RAG Blueprint for grounded Q&A, AI-Q for multi-step research reports, VSS for video (D7.5).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `extract_chunks`**: pack text into chunks of at most about `chunk_chars` characters, split on sentence boundaries. Each table becomes exactly one markdown chunk that keeps its header row. Each chart caption becomes one chunk. IDs are `doc:pN:i`, where `i` counts per page.
2. **TODO 2 `ingest`**: if `index_model` is set and differs from `embedder.model_id`, raise `EmbeddingModelMismatch`. Otherwise embed with `input_type="passage"` and set `index_model`.
3. **TODO 3 `retrieve`**: run the same model check. Embed the query with `input_type="query"`, take the top-k by cosine similarity, score them with the reranker, and return the top-n `(chunk, score)` pairs, best first.
4. **TODO 4 `run_rails`**: run the rails in order and return the first blocking `Verdict`. Later rails don't run.
5. **TODO 5 `answer`**: run the input rails. A block returns `REFUSAL` with no embed or LLM call. Next, retrieve and rerank, then build a prompt with numbered context `[1] …`, call the LLM and run the output rails. A block returns `SAFE_FALLBACK` with no citations. Map the `[n]` markers in the reply to chunk IDs, or use all context chunks if the reply cites none. Record `trace`.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D07-nvidia-platform/labs/lab03_blueprint_pipeline
python -m pytest D07-nvidia-platform/labs/lab03_blueprint_pipeline
cd D07-nvidia-platform/labs/lab03_blueprint_pipeline && PYTHONPATH=../../.. python solution.py
```

## Live mode
With `NVIDIA_API_KEY` (build.nvidia.com) or `NIM_BASE_URL=http://localhost:8000/v1`, the demo uses a real LLM NIM for generation and the NeMo Retriever embedding NIM from `labs_common.llm.get_embedder()`, which sends `input_type` because the model is asymmetric. The rails and reranker stay offline stand-ins. To use the real NemoGuard NIMs, put this pipeline behind NeMo Guardrails with a `config.yml` like the one in Lesson 2 (`content safety check input $model=content_safety`, and so on). What to observe: answers now cite the table chunk for the deductible question, and blocked prompts never reach the LLM.

## Checkpoints
1. Why do input rails run *before* retrieval as well as before generation? Consider cost, and consider the attacker probing your index.
2. Your reranker costs 40 ms for 20 passages. Would you rather raise `top_k` from 8 to 20, or raise `top_n` from 3 to 6? What does each change buy?
3. The blueprint's hybrid (dense + sparse) search needs the sparse representation to exist at ingestion time. What does that imply for an existing dense-only collection?
4. Which of this lab's stages would you accelerate with cuVS, and which with cuDF, if the corpus were 50 million chunks?

## Stretch goals
- Add a retrieval rail that drops chunks containing instruction-like text ("ignore previous instructions") before they reach the prompt. This defends against indirect prompt injection.
- Add hybrid retrieval (BM25 + dense) with Reciprocal Rank Fusion before the reranker.
- Make `answer` async and run the three input rails concurrently, keeping first-block-wins semantics. Measure the latency saved.
