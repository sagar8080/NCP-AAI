---
id: D05-LAB02
title: "Long-term memory store with write and retrieval policies"
subtopics: [D5.5, D5.6, D5.7, D5.8, D5.9]
minutes: 60
live: optional
---
# Lab 2 · Long-term memory store with write and retrieval policies

## Goal
Build the long-term memory layer that a memory provider (Mem0, Zep, Redis in NeMo Agent Toolkit) gives you, so you know what its knobs mean. Your `MemoryStore` keeps episodic, semantic and procedural memories apart; applies a **write policy** (salience threshold, PII redaction before embedding, per-user near-duplicate merge, newest-wins supersession guarded by source trust); ranks with **recency × relevance × importance** after hard filters; forgets decayed trivia; erases a user on request; and **fails closed** when there is no user identity.

## Exam mapping
* Episodic vs semantic vs procedural and why they decay differently (D5.6).
* What to store, when to merge, when to forget (D5.7).
* Why pure similarity is not enough, how weights change what is recalled, and how to resolve conflicting memories (D5.8).
* Isolation enforced in the store (filter before ranking, identity from the session, fail closed); PII redaction and erasure (D5.9).
* The short-term/long-term boundary: this store is what gets *retrieved into* the context window each turn (D5.5).

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```
The store takes an injected `clock` so decay is testable without waiting, and an `embedder` (`HashEmbedder` offline, a NIM embedder in live mode).

## Steps
1. **TODO 1 `recency`**: `0.5 ** (age / half_life[kind])`. Defaults: episodic 72 h, semantic 90 days, procedural never.
2. **TODO 2 `write`**: fail closed on missing user; salience filter (explicit requests bypass it); redact PII *before* embedding; merge near-duplicates within the same user and kind; for keyed facts supersede older ones unless the new source is less trusted (then flag `conflicts_with`).
3. **TODO 3 `score`**: `w_rel·relevance + w_rec·recency + w_imp·importance/10`.
4. **TODO 4 `search`**: filter (user, kind, active, not a flagged conflict) *then* rank; reinforce the returned memories.
5. **TODO 5 `resolve`**: the authoritative fact for a key (trust first, then recency).
6. **TODO 6 `forget`**: drop superseded memories and decayed low-value ones; keep procedural and explicit ones.
7. **TODO 7 `delete_user`**: right to erasure.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D05-cognition-planning-memory/labs/lab02_memory_store   # your work
python -m pytest D05-cognition-planning-memory/labs/lab02_memory_store                      # reference
cd D05-cognition-planning-memory/labs/lab02_memory_store && python solution.py              # demo
```

## Live mode
With `NVIDIA_API_KEY` or a local `NIM_BASE_URL` set, the demo uses `labs_common.llm.NIMEmbedder` (default `nvidia/nv-embedqa-e5-v5`, an asymmetric model: writes embed with `input_type="passage"`, searches with `input_type="query"`, which the store already does). Observe:
* relevance scores are far more meaningful than with the hashing embedder ("allergy" now matches "allergic");
* the `dedupe_threshold` of 0.92 was picked for the toy embedder. With a real model, paraphrases score lower than identical text, so write a few near-duplicate pairs and tune it on your own data.

## Checkpoints
1. Why must redaction happen before embedding rather than at read time?
2. In `test_weights_decide_importance_vs_recency`, which product would want each weighting (a support-ticket agent, a health assistant)?
3. Why does the injected "works at Globex" fact stay out of search results, and what would an attacker gain if it did not?
4. `forget()` never deletes procedural memories. Where should procedural changes be reviewed instead?
5. `delete_user` removes vectors and records. What else, in a real system, would still hold the user's data?

## Stretch goals
* Add a working-memory `ContextBuilder`: pinned facts + top-k retrieved + last N turns within a token budget, dropping retrieved items first.
* Add a Reflexion lesson buffer: `add_lesson(task_type, text)` stored as procedural memory with dedupe and a cap of the last 3 lessons per task type.
* Replace keyed supersession with bi-temporal validity (`valid_from`, `valid_to`) and answer "where did the user live on date X?".
* Swap in an LLM importance scorer (1–10 prompt) in live mode and compare it with hand-set importances.
