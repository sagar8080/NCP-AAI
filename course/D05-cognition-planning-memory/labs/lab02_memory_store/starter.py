"""Lab 2 (STARTER: fill in the TODOs): a long-term memory store with a real write and read policy.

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
        # TODO 1: exponential decay since last access, per kind
        # - age = max(0, now - m.last_accessed); return 0.5 ** (age / self.half_life_s[m.kind])
        # - `now` defaults to self.clock()
        raise NotImplementedError("TODO 1: exponential decay since last access, per kind")

    def all(self, user_id: str) -> list[Memory]:
        """Every memory for a user, including superseded ones (for audit / 'what do you know')."""
        self._require_user(user_id)
        return [m for m in self._items.values() if m.user_id == user_id]

    # ------------------------------------------------------------------ write path
    def write(self, user_id: str, text: str, kind: str, importance: float, *,
              key: Optional[str] = None, source: str = "user") -> Optional[Memory]:
        """Apply the write policy. Returns the stored/merged Memory, or None if filtered out."""
        # TODO 2: apply the write policy
        # - self._require_user(user_id); ValueError for unknown kind or source
        # - salience: return None if importance < self.min_importance and source != 'explicit'
        # - redact_pii() BEFORE embedding (input_type='passage')
        # - dedupe: an active memory of the same user+kind with cosine >= dedupe_threshold (and same key, if keyed)
        #   is merged: importance = max, last_accessed = now, access_count += 1; return it
        # - otherwise create Memory(id=f'm{next(self._ids)}', ...)
        # - keyed facts: for each active same-key memory, supersede it if TRUST[new] >= TRUST[old],
        #   else set new.conflicts_with = old.id; store and return the new memory
        raise NotImplementedError("TODO 2: apply the write policy")

    # ------------------------------------------------------------------ read path
    def score(self, m: Memory, query_vec: Sequence[float], now: float) -> float:
        # TODO 3: weighted retrieval score
        # - w_rel * max(0, cosine(query_vec, m.vector)) + w_rec * recency + w_imp * min(importance, 10) / 10
        raise NotImplementedError("TODO 3: weighted retrieval score")

    def search(self, user_id: str, query: str, k: int = 3, *,
               kinds: Optional[Sequence[str]] = None,
               include_conflicting: bool = False) -> list[tuple[Memory, float]]:
        """Filter (user, kind, active, not a flagged low-trust conflict) THEN rank; reinforce hits."""
        # TODO 4: filter THEN rank, then reinforce
        # - require user; embed the query with input_type='query'
        # - pool = active memories of this user, kind in `kinds` (if given), and no conflicts_with unless include_conflicting
        # - sort by score desc, take k; set last_accessed = now and access_count += 1 on the returned ones
        raise NotImplementedError("TODO 4: filter THEN rank, then reinforce")

    def resolve(self, user_id: str, key: str) -> Optional[Memory]:
        """The authoritative active fact for a key: highest trust, then newest."""
        # TODO 5: authoritative fact for a key
        # - among active memories with this key, pick max by (TRUST[source], created_at); None if none
        raise NotImplementedError("TODO 5: authoritative fact for a key")

    # ------------------------------------------------------------------ lifecycle
    def forget(self, user_id: str, floor: float = 0.05) -> int:
        """Drop memories whose retention value (importance/10 x recency) fell below `floor`.

        Procedural memories and explicit requests are exempt; superseded items go too.
        """
        # TODO 6: forgetting
        # - delete this user's superseded memories, and non-procedural, non-explicit memories whose
        #   (importance / 10) * recency < floor; return how many were removed
        raise NotImplementedError("TODO 6: forgetting")

    def delete_user(self, user_id: str) -> int:
        """Right to erasure: remove every record (and its vector) for the user."""
        # TODO 7: right to erasure
        # - remove every memory of the user (after _require_user); return the count
        raise NotImplementedError("TODO 7: right to erasure")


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
