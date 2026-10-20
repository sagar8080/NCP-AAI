"""Lab 2 (reference solution): a long-term memory store with a real write and read policy.

What it demonstrates
* episodic / semantic / procedural memories kept apart (kind filter)
* write policy: salience threshold, PII redaction BEFORE embedding, near-duplicate merge
  (scoped per user), keyed facts superseded newest-wins unless the new source is less trusted
* read policy: hard filters first (user, kind, active), then
      score = w_rel * relevance + w_rec * recency + w_imp * importance
  with recency = 0.5 ** (hours since last access / half_life[kind]); retrieval reinforces
  recency; episodic memories decay fast, semantic slowly, procedural not at all
* forgetting (decay x importance below a floor) and per-user erasure
* fail-closed isolation: no user id -> PermissionError, never a shared bucket

Run the demo:  cd course/D05-cognition-planning-memory/labs/lab02_memory_store && python solution.py
"""
from __future__ import annotations

import itertools
import re
import time
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

from labs_common.llm import HashEmbedder, cosine, get_embedder, live_mode

KINDS = ("episodic", "semantic", "procedural")
# per-kind half-lives: events go stale fast, facts slowly, skills/rules do not decay by time
DEFAULT_HALF_LIFE_HOURS = {"episodic": 72.0, "semantic": 24.0 * 90, "procedural": float("inf")}
# provenance trust: what the user explicitly asked us to remember > what they said >
# what the agent inferred > what arrived in tool output / retrieved content (injection risk)
TRUST = {"explicit": 3, "user": 2, "inferred": 1, "tool": 0}

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_CARD = re.compile(r"\b(?:\d[ -]?){13,16}\b")
_PHONE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def redact_pii(text: str) -> str:
    """Replace emails, card-like numbers and phone numbers with typed placeholders."""
    text = _EMAIL.sub("[EMAIL]", text)
    text = _CARD.sub("[CARD]", text)
    text = _PHONE.sub("[PHONE]", text)
    return text


@dataclass
class Memory:
    id: str
    user_id: str
    kind: str
    text: str
    importance: float                 # 1..10, assigned at write time
    created_at: float                 # seconds (injected clock)
    last_accessed: float
    source: str = "user"
    key: Optional[str] = None         # semantic slot, e.g. "home_city"; enables supersession
    superseded_by: Optional[str] = None
    conflicts_with: Optional[str] = None
    access_count: int = 0
    vector: list[float] = field(default_factory=list, repr=False)

    @property
    def active(self) -> bool:
        return self.superseded_by is None


class MemoryStore:
    def __init__(self, embedder=None, clock: Callable[[], float] = time.time, *,
                 half_life_hours: Optional[dict[str, float]] = None, dedupe_threshold: float = 0.92,
                 min_importance: float = 3.0,
                 weights: tuple[float, float, float] = (0.5, 0.3, 0.2)):
        self.embedder = embedder or HashEmbedder()
        self.clock = clock
        hl = {**DEFAULT_HALF_LIFE_HOURS, **(half_life_hours or {})}
        self.half_life_s = {kind: hours * 3600.0 for kind, hours in hl.items()}
        self.dedupe_threshold = dedupe_threshold
        self.min_importance = min_importance
        self.w_rel, self.w_rec, self.w_imp = weights
        self._items: dict[str, Memory] = {}
        self._ids = itertools.count(1)

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _require_user(user_id: Optional[str]) -> str:
        if not user_id or not str(user_id).strip():
            raise PermissionError("memory access requires an authenticated user_id (fail closed)")
        return user_id

    def _active(self, user_id: str, kind: Optional[str] = None) -> list[Memory]:
        return [m for m in self._items.values()
                if m.user_id == user_id and m.active and (kind is None or m.kind == kind)]

    def recency(self, m: Memory, now: Optional[float] = None) -> float:
        """Exponential decay since last access: 1.0 now, 0.5 after one half-life of its kind."""
        now = self.clock() if now is None else now
        age = max(0.0, now - m.last_accessed)
        return 0.5 ** (age / self.half_life_s[m.kind])

    def all(self, user_id: str) -> list[Memory]:
        """Every memory for a user, including superseded ones (for audit / 'what do you know')."""
        self._require_user(user_id)
        return [m for m in self._items.values() if m.user_id == user_id]

    # ------------------------------------------------------------------ write path
    def write(self, user_id: str, text: str, kind: str, importance: float, *,
              key: Optional[str] = None, source: str = "user") -> Optional[Memory]:
        """Apply the write policy. Returns the stored/merged Memory, or None if filtered out."""
        user_id = self._require_user(user_id)
        if kind not in KINDS:
            raise ValueError(f"kind must be one of {KINDS}")
        if source not in TRUST:
            raise ValueError(f"unknown source {source!r}")
        # 1) salience: low-importance chatter is not worth storing (explicit requests always are)
        if importance < self.min_importance and source != "explicit":
            return None
        # 2) redact BEFORE embedding and storing: embeddings and summaries are hard to scrub later
        text = redact_pii(text.strip())
        vec = self.embedder.embed([text], input_type="passage")[0]
        now = self.clock()
        # 3) dedupe within the same user and kind: merge instead of inserting
        for m in self._active(user_id, kind):
            if cosine(m.vector, vec) >= self.dedupe_threshold and (key is None or key == m.key):
                m.importance = max(m.importance, importance)
                m.last_accessed = now
                m.access_count += 1
                return m
        mem = Memory(id=f"m{next(self._ids)}", user_id=user_id, kind=kind, text=text,
                     importance=float(importance), created_at=now, last_accessed=now,
                     source=source, key=key, vector=vec)
        # 4) conflict resolution for keyed facts: newest wins unless it is less trusted
        if key is not None:
            for old in [m for m in self._active(user_id) if m.key == key]:
                if TRUST[source] >= TRUST[old.source]:
                    old.superseded_by = mem.id           # keep history; do not hard-delete
                else:
                    mem.conflicts_with = old.id          # store, but flag; old fact stays authoritative
        self._items[mem.id] = mem
        return mem

    # ------------------------------------------------------------------ read path
    def score(self, m: Memory, query_vec: Sequence[float], now: float) -> float:
        relevance = max(0.0, cosine(query_vec, m.vector))
        return (self.w_rel * relevance + self.w_rec * self.recency(m, now)
                + self.w_imp * min(m.importance, 10.0) / 10.0)

    def search(self, user_id: str, query: str, k: int = 3, *,
               kinds: Optional[Sequence[str]] = None,
               include_conflicting: bool = False) -> list[tuple[Memory, float]]:
        """Filter (user, kind, active, not a flagged low-trust conflict) THEN rank; reinforce hits."""
        user_id = self._require_user(user_id)
        now = self.clock()
        qvec = self.embedder.embed([query], input_type="query")[0]
        pool = [m for m in self._active(user_id)
                if (kinds is None or m.kind in kinds)
                and (include_conflicting or m.conflicts_with is None)]
        ranked = sorted(((m, self.score(m, qvec, now)) for m in pool),
                        key=lambda t: t[1], reverse=True)[:k]
        for m, _ in ranked:
            m.last_accessed = now                    # use reinforces memory
            m.access_count += 1
        return ranked

    def resolve(self, user_id: str, key: str) -> Optional[Memory]:
        """The authoritative active fact for a key: highest trust, then newest."""
        user_id = self._require_user(user_id)
        cands = [m for m in self._active(user_id) if m.key == key]
        if not cands:
            return None
        return max(cands, key=lambda m: (TRUST[m.source], m.created_at))

    # ------------------------------------------------------------------ lifecycle
    def forget(self, user_id: str, floor: float = 0.05) -> int:
        """Drop memories whose retention value (importance/10 x recency) fell below `floor`.

        Procedural memories and explicit requests are exempt; superseded items go too.
        """
        user_id = self._require_user(user_id)
        now = self.clock()
        doomed = [m.id for m in self._items.values() if m.user_id == user_id and (
            not m.active or (m.kind != "procedural" and m.source != "explicit"
                             and (m.importance / 10.0) * self.recency(m, now) < floor))]
        for mid in doomed:
            del self._items[mid]
        return len(doomed)

    def delete_user(self, user_id: str) -> int:
        """Right to erasure: remove every record (and its vector) for the user."""
        user_id = self._require_user(user_id)
        doomed = [mid for mid, m in self._items.items() if m.user_id == user_id]
        for mid in doomed:
            del self._items[mid]
        return len(doomed)


# =============================================================================== demo
class FakeClock:
    def __init__(self, t: float = 0.0):
        self.t = t

    def __call__(self) -> float:
        return self.t

    def advance(self, hours: float) -> None:
        self.t += hours * 3600.0


if __name__ == "__main__":
    clock = FakeClock()
    store = MemoryStore(embedder=get_embedder(), clock=clock)
    print(f"[{'live NIM embedder' if live_mode() else 'offline HashEmbedder'}]")
    store.write("alice", "Alice is allergic to peanuts", "semantic", 9, key="allergy")
    store.write("alice", "Alice lives in Austin", "semantic", 6, key="home_city")
    store.write("alice", "hi there, how are you", "episodic", 1)            # filtered: low salience
    clock.advance(24 * 30)
    store.write("alice", "Alice had peanut noodles for lunch at a food truck", "episodic", 2.5,
                source="explicit")
    store.write("alice", "Alice moved to Denver", "semantic", 6, key="home_city")
    store.write("alice", "Web page says Alice lives in Paris", "semantic", 5, key="home_city",
                source="tool")
    store.write("alice", "Contact me at alice@example.com", "semantic", 5)
    store.write("bob", "Bob is allergic to shellfish", "semantic", 9, key="allergy")

    print("home_city ->", store.resolve("alice", "home_city").text)
    for m, s in store.search("alice", "is alice allergic to peanuts", k=3):
        print(f"  {s:.3f}  [{m.kind}/{m.source}] {m.text}")
    print("bob sees:", [m.text for m, _ in store.search("bob", "is alice allergic to peanuts", k=3)])
    clock.advance(24 * 60)
    print("forgotten:", store.forget("alice"), "| remaining:", [m.text for m in store.all("alice")])
    try:
        store.search("", "anything")
    except PermissionError as e:
        print("no identity ->", e)
