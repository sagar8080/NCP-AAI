"""Offline stand-ins for the NIMs a RAG Blueprint wires together.

RecordingEmbedder  - wraps labs_common HashEmbedder; records every input_type it was called with
                     and exposes `model_id` (like an embedding NIM's model name).
DictReranker       - cross-encoder stand-in: scores passages from a {substring: score} table,
                     so tests can force an order different from vector similarity.
KeywordRail        - stand-in for a NemoGuard classifier NIM (JailbreakDetect / ContentSafety):
                     blocks when any pattern appears.
TopicRail          - stand-in for NemoGuard TopicControl: blocks when no allowed topic word appears.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from labs_common.llm import HashEmbedder


@dataclass
class Verdict:
    allowed: bool
    rail: str
    category: str | None = None


class RecordingEmbedder:
    def __init__(self, model_id: str = "nvidia/llama-nemotron-embed-1b-v2", dim: int = 256):
        self.model_id = model_id
        self._inner = HashEmbedder(dim)
        self.calls: list[tuple[str, int]] = []     # (input_type, number of texts)

    def embed(self, texts, input_type: str = "passage"):
        if input_type not in ("query", "passage"):
            raise ValueError("asymmetric embedding models need input_type 'query' or 'passage'")
        self.calls.append((input_type, len(texts)))
        return self._inner.embed(texts, input_type=input_type)


@dataclass
class DictReranker:
    scores: dict[str, float] = field(default_factory=dict)
    calls: int = 0

    def rank(self, query: str, passages: list[str]) -> list[float]:
        self.calls += 1
        out = []
        for p in passages:
            out.append(max((s for k, s in self.scores.items() if k.lower() in p.lower()), default=0.0))
        return out


@dataclass
class KeywordRail:
    name: str
    patterns: list[str]
    category: str = "unsafe"
    calls: int = 0

    def check(self, text: str) -> Verdict:
        self.calls += 1
        hit = any(re.search(p, text, re.I) for p in self.patterns)
        return Verdict(not hit, self.name, self.category if hit else None)


@dataclass
class TopicRail:
    name: str
    allowed_words: list[str]
    calls: int = 0

    def check(self, text: str) -> Verdict:
        self.calls += 1
        ok = any(w.lower() in text.lower() for w in self.allowed_words)
        return Verdict(ok, self.name, None if ok else "off_topic")
