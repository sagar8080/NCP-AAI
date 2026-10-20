from labs_common.testing import load_target
lab = load_target(__file__)

import json
from dataclasses import asdict

import pytest


def fixture():
    return lab.build_fixture()


# ---------------------------------------------------------------- TODO 1: tenant isolation
def test_vector_search_is_tenant_scoped_prefilter():
    svc, _ = fixture()
    hits = svc.vectors.search("Ana Silva allergic peanuts", "acme", k=10)
    assert hits and all(h.metadata["tenant_id"] == "acme" for h in hits)
    assert len(hits) == 3, "pre-filter must return the tenant's own k results, not a filtered global top-k"
    assert svc.vectors.search("anything", "unknown-tenant") == []


# ---------------------------------------------------------------- TODO 2: delete everywhere
def test_erasure_reaches_turns_summaries_vectors_logs_and_free_text():
    svc, req = fixture()
    rec = svc.erase(req)
    assert rec.deleted == {"memory_turns": 2, "memory_summaries": 1, "vector_records": 2, "log_entries": 1}
    acme_ids = {r.id for r in svc.vectors.records.values() if r.metadata["tenant_id"] == "acme"}
    assert acme_ids == {"acme-kb-1"}, "untagged free-text mention (acme-kb-2) must be erased too"
    assert not any(t.subject_id == "u-42" and t.tenant_id == "acme" for t in svc.memory.turns)
    assert not any(s.tenant_id == "acme" for s in svc.memory.summaries)


def test_erasure_is_scoped_to_one_tenant_and_one_subject():
    svc, req = fixture()
    svc.erase(req)
    assert {"globex-mem-1", "globex-kb-1", "globex-kb-2"} <= set(svc.vectors.records)
    assert any(t.tenant_id == "globex" and t.subject_id == "u-42" for t in svc.memory.turns)
    assert any(t.subject_id == "u-7" for t in svc.memory.turns)
    assert any(e.subject_id == "u-7" and e.tenant_id == "acme" for e in svc.logs.entries)


def test_legal_hold_logs_are_restricted_not_deleted():
    svc, req = fixture()
    rec = svc.erase(req)
    held = [e for e in svc.logs.entries if e.tenant_id == "acme" and e.legal_hold]
    assert len(held) == 1 and held[0].restricted and rec.retained_under_legal_hold == 1
    assert svc.residual_hits(req) == 0


# ---------------------------------------------------------------- TODO 3 + 4: verify & audit
def test_audit_record_has_no_raw_identifiers_and_chain_detects_tampering():
    svc, req = fixture()
    rec = svc.erase(req)
    dumped = json.dumps([asdict(r) for r in svc.audit_log])
    for ident in ["ana.silva@mail.test", "Ana Silva", "u-42"]:
        assert ident not in dumped
    assert rec.verified and len(rec.subject_ref) == 64 and rec.completed_at >= rec.received_at
    req2 = lab.ErasureRequest("dsr-002", "acme", "u-7", [], received_at=1500.0)
    svc.erase(req2)
    assert svc.audit_log[1].prev_hash == svc.audit_log[0].hash
    assert lab.verify_audit_chain(svc.audit_log)
    svc.audit_log[0].deleted["vector_records"] = 0          # someone "edits history"
    assert not lab.verify_audit_chain(svc.audit_log)


def test_failed_verification_raises_and_writes_no_audit_or_suppression():
    svc, req = fixture()
    svc._delete_everywhere = lambda r: ({"memory_turns": 0}, 0)   # a buggy connector that deletes nothing
    with pytest.raises(lab.ErasureVerificationError):
        svc.erase(req)
    assert svc.audit_log == []
    assert not svc.suppression.contains("acme", "u-42")


# ---------------------------------------------------------------- TODO 5: suppression
def test_suppression_list_blocks_resurrection_from_backup_only_for_erased_subject():
    svc, req = fixture()
    svc.erase(req)
    replay = lab.Turn("acme", "u-42", "s1", "user", "Hi, I'm Ana Silva")
    assert svc.ingest_turn(replay) is False
    assert svc.ingest_turn(lab.Turn("globex", "u-42", "s5", "user", "hello")) is True
    assert svc.ingest_turn(lab.Turn("acme", "u-8", "s6", "user", "hello")) is True
