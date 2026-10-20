from labs_common.testing import load_target
lab = load_target(__file__)

import pytest

from labs_common.llm import HashEmbedder


class SpyEmbedder(HashEmbedder):
    """HashEmbedder that remembers every text it was asked to embed."""

    def __init__(self, dim: int = 256):
        super().__init__(dim)
        self.seen: list[str] = []

    def embed(self, texts, input_type="passage"):
        self.seen.extend(texts)
        return super().embed(texts, input_type)


def doc(doc_id, text, groups=("eng",), **meta):
    return lab.Document(doc_id, text, frozenset(groups), dict(meta), f"src://{doc_id}")


# ---------------------------------------------------------------- TODO 1: PII
def test_redact_pii_types_and_keeps_business_ids():
    text = ("Mail jo@corp.io or call (415) 555-0142. SSN 123-45-6789. "
            "Card 4111 1111 1111 1111. Order ORD-20250117 ships Monday.")
    clean, counts = lab.redact_pii(text)
    assert counts == {"EMAIL": 1, "PHONE": 1, "SSN": 1, "CARD": 1}
    for secret in ("jo@corp.io", "555-0142", "123-45-6789", "4111"):
        assert secret not in clean
    assert "ORD-20250117" in clean                        # not every number is PII
    assert "4111 1111 1111 1112" in lab.redact_pii("x 4111 1111 1111 1112 y")[0]   # fails Luhn -> kept


def test_pii_never_reaches_the_embedder_or_the_store():
    emb = SpyEmbedder()
    idx = lab.GovernedIndex(emb, "hash-256")
    idx.upsert(doc("d1", "Contact the owner at owner@example.com or 212-555-0199 for access."))
    assert not any("@" in t or "555" in t for t in emb.seen)
    assert all("[EMAIL]" in c.text for c in idx.chunks_of("d1"))


# ---------------------------------------------------------------- TODO 4: ACL + filters
def test_acl_blocks_documents_even_on_exact_match():
    idx = lab.GovernedIndex(HashEmbedder(), "hash-256")
    idx.upsert(doc("hr", "Band 5 salary range is 140k to 180k.", groups=("hr-comp",)))
    idx.upsert(doc("eng", "Deploys need two approvals.", groups=("eng",)))
    hits = idx.search("Band 5 salary range is 140k to 180k.", {"eng"}, k=5)
    assert [h.doc_id for h in hits] == ["eng"]


def test_prefilter_returns_permitted_results_where_postfilter_returns_none():
    idx = lab.GovernedIndex(HashEmbedder(), "hash-256")
    for i in range(5):
        idx.upsert(doc(f"hr{i}", f"Leave policy version {i}: parental leave is 16 weeks.", groups=("hr",)))
    idx.upsert(doc("eng", "Engineering leave calendar lives in the team wiki.", groups=("eng",)))
    assert idx.search_postfilter("parental leave policy", {"eng"}, k=3) == []   # top-3 were all HR
    assert [h.doc_id for h in idx.search("parental leave policy", {"eng"}, k=3)] == ["eng"]


def test_metadata_filters_and_provenance():
    idx = lab.GovernedIndex(HashEmbedder(), "hash-256")
    idx.upsert(doc("old", "Deploy checklist.", department="eng", year=2023))
    idx.upsert(doc("new", "Deploy checklist, revised.", department="eng", year=2026))
    idx.upsert(doc("ops", "Deploy checklist for ops.", department="ops", year=2026))
    hits = idx.search("deploy checklist", {"eng"}, k=5, where={"year": {"$gte": 2025}, "department": "eng"})
    assert [(h.doc_id, h.chunk_id, h.source) for h in hits] == [("new", "new#0", "src://new")]


# ---------------------------------------------------------------- TODO 2-3: incremental sync
def test_unchanged_and_metadata_only_updates_do_not_reembed():
    idx = lab.GovernedIndex(HashEmbedder(), "hash-256")
    d = doc("d1", "Rollbacks use the previous release tag.", groups=("eng", "contractors"))
    assert idx.upsert(d) == "added"
    cost = idx.embedded_texts
    assert idx.upsert(d) == "unchanged"
    tightened = doc("d1", "Rollbacks use the previous release tag.", groups=("eng",))
    assert idx.upsert(tightened) == "metadata_updated"
    assert idx.embedded_texts == cost                       # no re-embedding for either
    assert idx.search("rollback release tag", {"contractors"}) == []    # new ACL enforced at once


def test_content_update_replaces_old_chunks():
    idx = lab.GovernedIndex(HashEmbedder(), "hash-256", chunk_size=40)
    idx.upsert(doc("d1", "Refunds take 14 days. Contact billing. Keep receipts."))
    assert idx.upsert(doc("d1", "Refunds take 30 days.")) == "updated"
    texts = [c.text for c in idx.chunks_of("d1")]
    assert texts == ["Refunds take 30 days."]              # no stale '14 days' chunk left behind


def test_sync_deletes_documents_removed_at_source_and_dedupes_copies():
    idx = lab.GovernedIndex(HashEmbedder(), "hash-256")
    stats = idx.sync([doc("a", "Alpha policy."), doc("b", "Beta policy."),
                      doc("a-copy", "alpha   POLICY.")])                     # same content, same ACL
    assert stats == {"added": 2, "duplicate": 1}
    stats = idx.sync([doc("a", "Alpha policy.")])
    assert stats == {"unchanged": 1, "deleted": 2}
    assert idx.chunks_of("b") == [] and set(idx.doc_state) == {"a"}


# ---------------------------------------------------------------- TODO 5: embedding model change
def test_model_switch_makes_index_stale_until_reembedded():
    idx = lab.GovernedIndex(HashEmbedder(256), "hash-256")
    idx.sync([doc("a", "Alpha policy."), doc("b", "Beta policy.")])
    idx.switch_embedder(HashEmbedder(128), "hash-128")
    with pytest.raises(lab.StaleIndexError):
        idx.search("alpha", {"eng"})
    assert idx.reembed_all() == 2
    assert {c.embed_model for c in idx.chunks.values()} == {"hash-128"}
    assert idx.search("alpha policy", {"eng"}, k=1)[0].doc_id == "a"
