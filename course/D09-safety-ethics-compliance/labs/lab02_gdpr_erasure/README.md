---
id: D09-LAB02
title: "Right-to-erasure across agent memory, vector store and logs"
subtopics: [D9.5, D9.6, D9.11]
minutes: 45
live: none
---
# Lab 2 · Right-to-erasure across agent memory, vector store and logs

## Goal

Implement a GDPR Article 17 ("right to erasure") workflow for a multi-tenant agent. It has to find a data subject's personal data wherever the agent copied it:

```text
                        ErasureRequest(tenant, subject_id, identifiers=[e-mail, name])
                                             │
        ┌──────────────────────┬─────────────┼──────────────────┬───────────────────────┐
        ▼                      ▼             ▼                  ▼                       ▼
 memory.turns          memory.summaries   vector records     log entries          suppression list
 (raw chat)            (derived memory)   (text+embedding)   (prompts, tool I/O)  (keyed pseudonym)
 delete                delete             delete record      delete / restrict    add → blocks replay
        └──────────────────────┴─────────────┬──────────────────┴───────────────────────┘
                                             ▼
                             re-scan: residual_hits == 0 ?  ── no ──► raise, no receipt
                                             │ yes
                                             ▼
                 AuditRecord{request_id, subject_ref=HMAC, counts, timestamps, prev_hash, hash}
```

This is engineering, not legal advice. Which retention exceptions apply (tax records, fraud, legal claims) is decided by legal. The code only carries that decision as a `legal_hold` flag.

## Exam mapping

- Erasure has to reach **derived** data: summaries, embeddings, and free-text mentions that carry no `subject_id` tag. Deleting the chat table alone is the classic wrong answer. (D9.5)
- An embedding counts as personal data if it was computed from personal data, so you delete the **record**, not only the text field. (D9.5)
- Audit logs prove compliance (EU AI Act record-keeping, GDPR accountability) but must not re-store what you just erased. Use a keyed pseudonym and counts, and hash-chain the records for tamper evidence. (D9.6)
- Tenant scoping is a **pre-filter** applied in the query, not a post-filter on a global top-k, and erasure in tenant A never touches tenant B. (D9.11)
- Backups and upstream syncs bring deleted data back unless a suppression list guards the write path. (D9.5)

## Setup

```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps

1. **TODO 1: `VectorStore.search`.** Filter records to `tenant_id` first, then rank by cosine and return the top k.
2. **TODO 2: `ErasureService._delete_everywhere`.** Use `_matches` (same tenant AND (tagged subject OR identifier in text)) to delete from turns, summaries, vector records and logs. Log entries with `legal_hold` are kept but marked `restricted=True` and counted as retained. Return the per-store counts.
3. **TODO 3: `residual_hits`.** Re-scan all stores and count remaining matches, ignoring restricted entries.
4. **TODO 4: `erase`.** Delete, then verify. If anything remains, raise `ErasureVerificationError` and write **no** receipt. Otherwise add the subject to the suppression list and append an `AuditRecord` with `subject_ref` (an HMAC, never the raw ID), `prev_hash` and `hash`.
5. **TODO 5: `ingest_turn`.** Refuse writes for suppressed subjects, for example a replay from last night's backup.

## Run & grade

```bash
cd course
LAB_TARGET=starter python -m pytest D09-safety-ethics-compliance/labs/lab02_gdpr_erasure
python -m pytest D09-safety-ethics-compliance/labs/lab02_gdpr_erasure
cd D09-safety-ethics-compliance/labs/lab02_gdpr_erasure && PYTHONPATH=../../.. python solution.py
```

## Live mode

None. The lab is deterministic. To try it against real infrastructure, map each store to your stack: the vector DB's delete-by-filter (for example a metadata filter on `tenant_id` and `subject_id`), your checkpointer or memory tables, and your log pipeline's deletion or restriction API. Then run the same verify-by-rescan step.

## Checkpoints

1. Why does a plain SHA-256 of the e-mail make a poor `subject_ref`, and why is an HMAC still pseudonymous personal data?
2. The fixture's `acme-kb-2` ticket note has no `subject_id`. What would a metadata-only delete have missed, and what is the cost of identifier matching (false positives on common names)?
3. A payment log is under legal hold. What happens to it, and what should the receipt sent to the data subject say?
4. Your vector DB compacts deletes asynchronously (tombstones). Is `residual_hits == 0` at the API level enough, or do you also need the DB's compaction/snapshot policy?
5. The model was fine-tuned on chat logs that included this user. Does deleting the stores erase them from the weights? What does that imply about which data you allow into fine-tuning sets?

## Stretch goals

- Add a cache layer (a semantic cache of past answers) and make erasure reach it.
- Emit the audit record to a WORM (write-once) sink and verify the chain from there.
- Implement "right of access" (Art. 15) with the same matching logic: export everything for a subject as JSON, scoped to one tenant.
- Add a retention job that deletes turns older than N days unless they are under legal hold (storage limitation, Art. 5(1)(e)).
