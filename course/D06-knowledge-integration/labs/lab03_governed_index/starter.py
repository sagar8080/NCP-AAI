"""Lab 3 (starter) - A governed vector index: PII redaction, ACL pre-filtering, incremental sync.

What "production RAG data handling" means in ~250 lines:

1. PII is redacted BEFORE chunking/embedding: whatever reaches the index (text AND vectors)
   is already clean, so no retrieval path can leak it and no re-embedding is needed later.
2. Every chunk carries the document's ACL (allowed groups) and metadata. Search applies the
   ACL + metadata filter BEFORE ranking (pre-filter), never after top-k (post-filter).
3. Ingestion is incremental and idempotent: content hashes decide added / updated /
   metadata_updated / unchanged / duplicate; `sync()` also deletes documents that vanished
   from the source (deletes are the most commonly forgotten freshness bug).
4. Every chunk records which embedding model produced its vector. Changing the model makes
   the index stale: vectors from two models live in different spaces and must never be mixed.
5. Every hit carries provenance (doc_id, chunk_id, source) so the answer can cite it.

Grade your work:  LAB_TARGET=starter python -m pytest <this lab dir>   (reference demo: python solution.py)
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable, Protocol, Sequence

import numpy as np


class Embedder(Protocol):
    def embed(self, texts: Sequence[str], input_type: str = "passage") -> list[list[float]]: ...


class StaleIndexError(RuntimeError):
    """Raised when the index holds vectors from a different embedding model than the query encoder."""


# --------------------------------------------------------------------------- TODO 1
_CARD = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<![\w-])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")


def _luhn_ok(digits: str) -> bool:
    total, parity = 0, len(digits) % 2
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == parity:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def redact_pii(text: str) -> tuple[str, Counter[str]]:
    """Replace PII with typed placeholders; return (clean_text, counts per type).

    Order matters: card numbers first (validated with Luhn so order ids are not
    destroyed), then SSNs, e-mails, phone numbers. Typed placeholders ([EMAIL])
    keep the sentence meaningful for embedding and for the LLM.
    """
    # TODO 1: Luhn-checked cards, then SSN, EMAIL, PHONE -> typed placeholders; return (clean, counts)
    raise NotImplementedError('TODO 1: Luhn-checked cards, then SSN, EMAIL, PHONE -> typed placeholders; return (clean, counts)')


# --------------------------------------------------------------------------- data model
@dataclass
class Document:
    doc_id: str
    text: str
    allowed_groups: frozenset[str]
    metadata: dict[str, Any] = field(default_factory=dict)
    source: str = ""


@dataclass
class ChunkRecord:
    chunk_id: str
    doc_id: str
    text: str
    vector: np.ndarray
    allowed_groups: frozenset[str]
    metadata: dict[str, Any]
    source: str
    embed_model: str


@dataclass
class Result:
    doc_id: str
    chunk_id: str
    source: str
    text: str
    score: float


def _chunk(text: str, size: int) -> list[str]:
    """Pack whole sentences into chunks of <= size chars (kept simple; Lab 1 covers chunking)."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    chunks, cur = [], ""
    for s in sentences:
        if cur and len(cur) + 1 + len(s) > size:
            chunks.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        chunks.append(cur)
    return chunks


def _content_hash(text: str) -> str:
    return hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()


def matches(metadata: dict[str, Any], where: dict[str, Any] | None) -> bool:
    """Tiny filter language: {"k": v} equality, {"k": {"$in": [...]}}, {"k": {"$gte": x}}, {"k": {"$lte": x}}."""
    # TODO 4a: equality plus $in / $gte / $lte operators; missing field fails range checks
    raise NotImplementedError('TODO 4a: equality plus $in / $gte / $lte operators; missing field fails range checks')


# --------------------------------------------------------------------------- index
class GovernedIndex:
    def __init__(self, embedder: Embedder, embed_model: str, chunk_size: int = 300):
        self.embedder = embedder
        self.embed_model = embed_model
        self.chunk_size = chunk_size
        self.chunks: dict[str, ChunkRecord] = {}
        self.doc_state: dict[str, tuple[str, str]] = {}      # doc_id -> (content_hash, meta_hash)
        self.dedupe_key_owner: dict[str, str] = {}            # content_hash|acl -> doc_id
        self.duplicates: dict[str, str] = {}                  # duplicate doc_id -> canonical doc_id
        self.embedded_texts = 0                               # cost meter: texts sent to the embedder

    # ---------------------------------------------------------------- helpers
    def _embed(self, texts: list[str]) -> list[np.ndarray]:
        self.embedded_texts += len(texts)
        vecs = np.asarray(self.embedder.embed(texts, input_type="passage"), dtype=float)
        vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12
        return list(vecs)

    @staticmethod
    def _meta_hash(doc: Document) -> str:
        return hashlib.sha256(repr((sorted(doc.allowed_groups), sorted(doc.metadata.items()),
                                    doc.source)).encode()).hexdigest()

    @staticmethod
    def _dedupe_key(content_hash: str, groups: frozenset[str]) -> str:
        # Only dedupe within the same ACL: merging copies with different ACLs would either
        # hide content from a legitimate group or widen access to the other copy.
        return content_hash + "|" + ",".join(sorted(groups))

    def chunks_of(self, doc_id: str) -> list[ChunkRecord]:
        return [c for c in self.chunks.values() if c.doc_id == doc_id]

    # ---------------------------------------------------------------- TODO 2
    def upsert(self, doc: Document) -> str:
        """Idempotent ingest. Returns added | updated | metadata_updated | unchanged | duplicate."""
        # TODO 2: redact -> hash -> duplicate / unchanged / metadata_updated (no re-embed) / updated (drop old chunks) / added
        raise NotImplementedError('TODO 2: redact -> hash -> duplicate / unchanged / metadata_updated (no re-embed) / updated (drop old chunks) / added')

    def _remove_chunks(self, doc_id: str) -> int:
        ids = [cid for cid, c in self.chunks.items() if c.doc_id == doc_id]
        for cid in ids:
            del self.chunks[cid]
        return len(ids)

    def _forget_dedupe(self, doc_id: str) -> None:
        for k in [k for k, v in self.dedupe_key_owner.items() if v == doc_id]:
            del self.dedupe_key_owner[k]

    # ---------------------------------------------------------------- TODO 3
    def delete(self, doc_id: str) -> int:
        """Hard delete (e.g. source deletion or right-to-erasure). Returns chunks removed."""
        # TODO 3a: remove the doc chunks, its hashes, dedupe ownership and duplicate links
        raise NotImplementedError('TODO 3a: remove the doc chunks, its hashes, dedupe ownership and duplicate links')

    def sync(self, source_docs: Iterable[Document]) -> Counter[str]:
        """Make the index mirror the source: upsert everything present, delete what disappeared."""
        # TODO 3b: upsert every source doc, then delete known docs (incl. duplicates) missing from the source
        raise NotImplementedError('TODO 3b: upsert every source doc, then delete known docs (incl. duplicates) missing from the source')

    # ---------------------------------------------------------------- TODO 4
    def search(self, query: str, user_groups: Iterable[str], k: int = 3,
               where: dict[str, Any] | None = None) -> list[Result]:
        """PRE-filter by ACL and metadata, then rank only the permitted chunks."""
        # TODO 4b: refuse stale vectors; PRE-filter by ACL and metadata; embed query as query; cosine top-k with provenance
        raise NotImplementedError('TODO 4b: refuse stale vectors; PRE-filter by ACL and metadata; embed query as query; cosine top-k with provenance')

    def search_postfilter(self, query: str, user_groups: Iterable[str], k: int = 3) -> list[Result]:
        """ANTI-PATTERN kept for comparison: rank everything, take top-k, THEN drop forbidden hits."""
        groups = set(user_groups)
        everyone = {g for c in self.chunks.values() for g in c.allowed_groups}
        top = self.search(query, everyone, k=k)
        return [r for r in top if self.chunks[r.chunk_id].allowed_groups & groups]

    # ---------------------------------------------------------------- TODO 5
    def switch_embedder(self, embedder: Embedder, embed_model: str) -> None:
        """Point queries at a new model. Existing vectors become stale until reembed_all()."""
        self.embedder, self.embed_model = embedder, embed_model

    def reembed_all(self) -> int:
        """Re-embed every chunk whose vector came from another model (full backfill)."""
        # TODO 5: re-embed every chunk whose embed_model differs from the current one; return the count
        raise NotImplementedError('TODO 5: re-embed every chunk whose embed_model differs from the current one; return the count')


# --------------------------------------------------------------------------- demo
def demo_docs() -> list[Document]:
    return [
        Document("hr-001", "Parental leave is 16 weeks at full pay. Questions go to benefits lead "
                 "Dana Kim at dana.kim@example.com or 415-555-0142.", frozenset({"hr"}),
                 {"department": "hr", "year": 2025}, "sharepoint://hr/leave.pdf"),
        Document("hr-002", "Salary bands are reviewed every March. Band 5 ranges from 140k to 180k.",
                 frozenset({"hr-comp"}), {"department": "hr", "year": 2026}, "sharepoint://hr/bands.xlsx"),
        Document("eng-001", "Production deploys need two approvals. Rollbacks use the deploy tool "
                 "with the previous release tag.", frozenset({"eng", "hr"}),
                 {"department": "eng", "year": 2026}, "confluence://eng/deploys"),
        Document("eng-002", "On-call engineers get a stipend. Page the on-call via the incident bot.",
                 frozenset({"eng"}), {"department": "eng", "year": 2024}, "confluence://eng/oncall"),
    ]


if __name__ == "__main__":
    from labs_common.llm import HashEmbedder, get_embedder, live_mode

    model = "nvidia/nv-embedqa-e5-v5" if live_mode() else "hash-256"
    index = GovernedIndex(get_embedder() if live_mode() else HashEmbedder(), model, chunk_size=120)
    print("sync #1:", dict(index.sync(demo_docs())))
    print("stored text of hr-001:", index.chunks_of("hr-001")[0].text)

    for user, groups in [("engineer", {"eng"}), ("hr partner", {"hr"}), ("comp analyst", {"hr-comp"})]:
        hits = index.search("salary band ranges", groups, k=2)
        print(f"\n{user:12s} {sorted(groups)} ->", [(h.doc_id, round(h.score, 2)) for h in hits])

    docs = demo_docs()
    docs[2].allowed_groups = frozenset({"eng"})               # ACL tightened, text unchanged
    docs = [d for d in docs if d.doc_id != "eng-002"]         # deleted at the source
    before = index.embedded_texts
    print("\nsync #2:", dict(index.sync(docs)), "| texts re-embedded:", index.embedded_texts - before)

    index.switch_embedder(HashEmbedder(dim=128), "hash-128")
    try:
        index.search("deploy approvals", {"eng"})
    except StaleIndexError as e:
        print("after model switch:", e)
    print("re-embedded:", index.reembed_all(), "->",
          [h.doc_id for h in index.search("deploy approvals", {"eng"}, k=1)])
