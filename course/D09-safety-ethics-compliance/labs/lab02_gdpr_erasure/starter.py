"""Lab 2 · Right-to-erasure workflow for an agent's memory, vector store and logs (STARTER — fill in TODO 1-5; see README "Steps").

An agent keeps a data subject's personal data in more places than the chat table:

    ConversationMemory ── raw turns (per session)  +  derived summaries ("long-term memory")
    VectorStore        ── chunks + embeddings + metadata (tenant_id, subject_id)
    LogStore           ── traces / prompts / tool I/O
    (backups)          ── restored later?  → SuppressionList stops re-ingestion

An erasure request must reach all of them, *within one tenant*, including free-text mentions that
lack a subject_id tag. The request must be verified by re-scanning, and it must leave an audit
record that proves what was done without storing the personal data it just deleted.

Engineering exercise, not legal advice: retention exceptions (legal hold, fraud, tax) are
modelled as a flag on log entries and must be decided by your DPO/legal team.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

from labs_common.llm import HashEmbedder, cosine


# --------------------------------------------------------------------------- stores (given + TODO 1)
@dataclass
class Turn:
    tenant_id: str
    subject_id: str
    session_id: str
    role: str
    text: str


@dataclass
class Summary:
    tenant_id: str
    subject_id: str
    text: str


class ConversationMemory:
    def __init__(self) -> None:
        self.turns: list[Turn] = []
        self.summaries: list[Summary] = []

    def add_turn(self, t: Turn) -> None:
        self.turns.append(t)

    def add_summary(self, s: Summary) -> None:
        self.summaries.append(s)


@dataclass
class VectorRecord:
    id: str
    text: str
    embedding: list[float]
    metadata: dict[str, str]


class VectorStore:
    """Toy vector DB. Every record carries tenant_id; subject_id is set when the chunk is about one person."""

    def __init__(self, embedder: Any | None = None) -> None:
        self.embedder = embedder or HashEmbedder()
        self.records: dict[str, VectorRecord] = {}

    def upsert(self, id: str, text: str, metadata: dict[str, str]) -> None:
        if "tenant_id" not in metadata:
            raise ValueError("tenant_id metadata is mandatory")
        emb = self.embedder.embed([text], input_type="passage")[0]
        self.records[id] = VectorRecord(id, text, emb, dict(metadata))

    # TODO 1
    def search(self, query: str, tenant_id: str, k: int = 3) -> list[VectorRecord]:
        """Top-k by cosine **restricted to tenant_id** (pre-filter, not post-filter on a global top-k:
        a global top-k can return fewer than k hits for small tenants, and it leaks timing/ranking signals)."""
        # TODO 1: embed the query (input_type="query"), keep ONLY records whose metadata tenant_id
        #         equals tenant_id, rank by cosine, return the top k. Filter first, then rank.
        raise NotImplementedError("TODO 1: tenant-scoped vector search")


@dataclass
class LogEntry:
    ts: float
    tenant_id: str
    subject_id: str | None
    event: str
    payload: str
    legal_hold: bool = False   # retention exception (e.g. tax records) decided by legal, not by the engineer
    restricted: bool = False   # set on erasure: kept only for the legal purpose, hidden from normal reads


class LogStore:
    def __init__(self) -> None:
        self.entries: list[LogEntry] = []

    def append(self, e: LogEntry) -> None:
        self.entries.append(e)


# --------------------------------------------------------------------------- suppression & audit
def subject_ref(secret: bytes, tenant_id: str, subject_id: str) -> str:
    """Keyed pseudonym (HMAC-SHA256). A plain SHA-256 of an e-mail is trivially reversible by
    dictionary attack, so a keyed hash is used. It is still pseudonymous personal data under GDPR:
    keep the key separate and access-controlled."""
    return hmac.new(secret, f"{tenant_id}:{subject_id}".encode(), hashlib.sha256).hexdigest()


class SuppressionList:
    """Remembers *that* a subject was erased (by keyed pseudonym) so backup restores or re-syncs
    from upstream systems do not resurrect their data."""

    def __init__(self, secret: bytes) -> None:
        self.secret = secret
        self._refs: set[str] = set()

    def add(self, tenant_id: str, subject_id: str) -> None:
        self._refs.add(subject_ref(self.secret, tenant_id, subject_id))

    def contains(self, tenant_id: str, subject_id: str) -> bool:
        return subject_ref(self.secret, tenant_id, subject_id) in self._refs


@dataclass
class AuditRecord:
    request_id: str
    tenant_id: str
    subject_ref: str
    received_at: float
    completed_at: float
    deleted: dict[str, int]
    retained_under_legal_hold: int
    verified: bool
    prev_hash: str
    hash: str = ""

    def body(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("hash")
        return d


def record_hash(body: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


class ErasureVerificationError(RuntimeError):
    pass


class ErasureRefused(ValueError):
    pass


# --------------------------------------------------------------------------- the service
@dataclass
class ErasureRequest:
    request_id: str
    tenant_id: str
    subject_id: str
    identifiers: list[str] = field(default_factory=list)   # e-mail, name, phone… for free-text matches
    received_at: float = 0.0


class ErasureService:
    def __init__(self, memory: ConversationMemory, vectors: VectorStore, logs: LogStore,
                 suppression: SuppressionList, clock: Callable[[], float] = time.time) -> None:
        self.memory, self.vectors, self.logs = memory, vectors, logs
        self.suppression = suppression
        self.clock = clock
        self.audit_log: list[AuditRecord] = []   # append-only, hash-chained

    # ----------------------------------------------------------------- matching
    @staticmethod
    def _matches(tenant_id: str, subject_id: str | None, text: str, req: ErasureRequest) -> bool:
        """In the request's tenant AND (tagged with the subject OR mentions one of their identifiers)."""
        if tenant_id != req.tenant_id:
            return False
        if subject_id == req.subject_id:
            return True
        low = text.lower()
        return any(i.lower() in low for i in req.identifiers if i)

    # TODO 2
    def _delete_everywhere(self, req: ErasureRequest) -> tuple[dict[str, int], int]:
        """Delete matching data from every store. Returns (deleted counts per store, retained count).

        Keys of the counts dict: "memory_turns", "memory_summaries", "vector_records", "log_entries".
        Log entries under legal_hold are NOT deleted: they are marked restricted=True (processing
        restricted to the legal purpose) and counted as retained.
        """
        # TODO 2: using self._matches, remove matching items from memory.turns, memory.summaries,
        #         vectors.records (delete the record: the embedding encodes the text) and logs.entries.
        #         Legal-hold log entries: set restricted=True and keep them (count as retained).
        raise NotImplementedError("TODO 2: delete across memory, vector store and logs")


    # TODO 3
    def residual_hits(self, req: ErasureRequest) -> int:
        """Re-scan every store for anything that still matches the request (should be 0).
        Restricted (legal-hold) log entries are expected survivors and are not counted."""
        # TODO 3: count everything in all four collections that still matches the request,
        #         ignoring log entries with restricted=True.
        raise NotImplementedError("TODO 3: post-erasure verification scan")


    # TODO 4
    def erase(self, req: ErasureRequest) -> AuditRecord:
        """Delete → verify → suppress → append a hash-chained audit record with NO raw identifiers."""
        # TODO 4: deleted, retained = self._delete_everywhere(req); if self.residual_hits(req) > 0 raise
        #         ErasureVerificationError (no audit record, no suppression). Otherwise add to the
        #         suppression list, build an AuditRecord with subject_ref(...) (never the raw id),
        #         completed_at=self.clock(), prev_hash = last record's hash or "0"*64, then set
        #         rec.hash = record_hash(rec.body()), append to self.audit_log and return it.
        raise NotImplementedError("TODO 4: verify, suppress, write hash-chained audit record")


    # TODO 5
    def ingest_turn(self, t: Turn) -> bool:
        """Write path guard: refuse data for an erased subject (e.g. replay from a backup or CRM sync)."""
        # TODO 5: refuse (return False) if the subject is on the suppression list; else store and return True.
        raise NotImplementedError("TODO 5: suppression check on the write path")



def verify_audit_chain(records: list[AuditRecord]) -> bool:
    """Tamper evidence: each record's hash covers its body, and each body includes the previous hash."""
    prev = "0" * 64
    for r in records:
        if r.prev_hash != prev or record_hash(r.body()) != r.hash:
            return False
        prev = r.hash
    return True


# --------------------------------------------------------------------------- demo
def build_fixture() -> tuple[ErasureService, ErasureRequest]:
    mem, vs, logs = ConversationMemory(), VectorStore(), LogStore()
    for tenant in ("acme", "globex"):
        mem.add_turn(Turn(tenant, "u-42", "s1", "user", "Hi, I'm Ana Silva, ana.silva@mail.test. Refund order 7?"))
        mem.add_turn(Turn(tenant, "u-42", "s1", "assistant", "Refund for order 7 started."))
        mem.add_summary(Summary(tenant, "u-42", "Ana prefers e-mail; had a refund on order 7."))
        vs.upsert(f"{tenant}-mem-1", "Ana Silva is allergic to peanuts (said in chat).",
                  {"tenant_id": tenant, "subject_id": "u-42", "kind": "memory"})
        vs.upsert(f"{tenant}-kb-1", "Refunds are processed within 5 business days.",
                  {"tenant_id": tenant, "kind": "kb"})
        # free-text mention with NO subject tag: a support note indexed for retrieval
        vs.upsert(f"{tenant}-kb-2", "Escalation note: ana.silva@mail.test reported a damaged parcel.",
                  {"tenant_id": tenant, "kind": "ticket"})
        logs.append(LogEntry(1.0, tenant, "u-42", "llm_call", "prompt: Hi, I'm Ana Silva ..."))
        logs.append(LogEntry(2.0, tenant, "u-42", "payment_refund", "refund 7 to ana.silva@mail.test",
                             legal_hold=True))
        logs.append(LogEntry(3.0, tenant, "u-7", "llm_call", "prompt: where is my parcel?"))
    mem.add_turn(Turn("acme", "u-7", "s9", "user", "Where is my parcel?"))
    ticks = iter(range(1000, 2000))
    svc = ErasureService(mem, vs, logs, SuppressionList(b"demo-key-keep-in-a-kms"), clock=lambda: float(next(ticks)))
    req = ErasureRequest("dsr-001", "acme", "u-42", ["ana.silva@mail.test", "Ana Silva"], received_at=999.0)
    return svc, req


def _demo() -> None:
    svc, req = build_fixture()
    print("before  acme search 'Ana allergy':", [r.id for r in svc.vectors.search("Ana Silva allergy", "acme")])
    rec = svc.erase(req)
    print("deleted:", rec.deleted, "| retained under legal hold:", rec.retained_under_legal_hold)
    print("after   acme search 'Ana allergy':", [r.id for r in svc.vectors.search("Ana Silva allergy", "acme")])
    print("globex untouched:", [r.id for r in svc.vectors.search("Ana Silva allergy", "globex")])
    print("audit record:", json.dumps(asdict(rec), indent=1)[:400], "...")
    print("raw e-mail in audit log?", "ana.silva" in json.dumps([asdict(r) for r in svc.audit_log]))
    print("re-ingest from backup accepted?", svc.ingest_turn(Turn("acme", "u-42", "s1", "user", "Hi, I'm Ana")))
    print("audit chain valid:", verify_audit_chain(svc.audit_log))


if __name__ == "__main__":
    _demo()
