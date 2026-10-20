"""Lab 2 (solution) - Hybrid retrieval: BM25 + dense, Reciprocal Rank Fusion, then rerank.

Pipeline (the same shape as the NVIDIA RAG Blueprint with hybrid search + reranker):

    query ─┬─> BM25 (sparse, lexical)  ── top-N ranking ─┐
           └─> dense (embeddings)       ── top-N ranking ─┴─> RRF fuse ─> top-C candidates ─> rerank ─> top-k

* BM25 is implemented from scratch (Okapi BM25 with k1 / b).
* Dense search embeds passages with input_type="passage" and queries with
  input_type="query" (required by asymmetric NeMo Retriever embedding models).
* RRF fuses RANKS, not scores: score(d) = sum_i 1 / (k + rank_i(d)).
* The reranker scores (query, passage) PAIRS jointly, like a cross-encoder. It can
  only reorder the candidates it is given: recall is capped by the first stage.

Run the demo:  python solution.py      (offline; set NVIDIA_API_KEY / NIM_BASE_URL for live embed+rerank)
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol, Sequence

import numpy as np

STOPWORDS = frozenset(
    "a an and are as at be by do does for from how i in is it my of on or the this to what when "
    "where which who why with you your can".split())
_TOK = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [t for t in _TOK.findall(text.lower()) if t not in STOPWORDS]


class Embedder(Protocol):
    def embed(self, texts: Sequence[str], input_type: str = "passage") -> list[list[float]]: ...


class Reranker(Protocol):
    def score(self, query: str, passages: Sequence[str]) -> list[float]: ...


@dataclass
class Hit:
    idx: int
    score: float
    text: str


# --------------------------------------------------------------------------- TODO 1
class BM25:
    """Okapi BM25.

    score(q, d) = sum_{t in q} idf(t) * tf(t,d) * (k1 + 1) / (tf(t,d) + k1 * (1 - b + b * |d| / avgdl))
    idf(t)      = ln( (N - df(t) + 0.5) / (df(t) + 0.5) + 1 )          (the "+1" keeps idf > 0)

    k1 controls term-frequency saturation (tf 1 -> 2 matters, tf 10 -> 11 barely does);
    b controls document-length normalisation (b=0 off, b=1 full).
    """

    def __init__(self, docs: Sequence[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.doc_tokens = [tokenize(d) for d in docs]
        self.tf = [Counter(toks) for toks in self.doc_tokens]
        self.doc_len = [len(toks) for toks in self.doc_tokens]
        self.N = len(docs)
        self.avgdl = (sum(self.doc_len) / self.N) if self.N else 0.0
        self.df: Counter[str] = Counter()
        for toks in self.doc_tokens:
            self.df.update(set(toks))

    def idf(self, term: str) -> float:
        df = self.df.get(term, 0)
        return math.log((self.N - df + 0.5) / (df + 0.5) + 1.0)

    def score(self, query: str, i: int) -> float:
        tf, dl = self.tf[i], self.doc_len[i]
        norm = self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1.0))
        s = 0.0
        for term in tokenize(query):
            f = tf.get(term, 0)
            if f:
                s += self.idf(term) * f * (self.k1 + 1) / (f + norm)
        return s

    def search(self, query: str, n: int = 10) -> list[tuple[int, float]]:
        """Top-n (doc index, score), best first. Documents with score 0 are NOT returned."""
        scored = [(i, self.score(query, i)) for i in range(self.N)]
        scored = [x for x in scored if x[1] > 0]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:n]


# --------------------------------------------------------------------------- TODO 2
class DenseIndex:
    """Exact (flat) cosine search over passage embeddings. Passages are embedded ONCE, at build time."""

    def __init__(self, docs: Sequence[str], embedder: Embedder):
        self.embedder = embedder
        m = np.asarray(embedder.embed(list(docs), input_type="passage"), dtype=float)
        self.matrix = m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-12)

    def search(self, query: str, n: int = 10) -> list[tuple[int, float]]:
        q = np.asarray(self.embedder.embed([query], input_type="query")[0], dtype=float)
        norm = np.linalg.norm(q)
        if norm == 0:
            return []                                     # nothing the model can represent
        sims = self.matrix @ (q / norm)
        order = np.argsort(-sims, kind="stable")[:n]
        return [(int(i), float(sims[i])) for i in order if sims[i] > 0]


# --------------------------------------------------------------------------- TODO 3
def rrf(rankings: Sequence[Sequence[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion (Cormack et al., 2009). Ranks are 1-based.

    Only positions matter, so BM25 scores (unbounded) and cosine similarities
    ([-1, 1]) can be fused without any normalisation. k dampens the head: with
    k=60 the gap between rank 1 and rank 2 is small, so agreement between
    retrievers beats a single first place.
    """
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            fused[doc] = fused.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda x: (-x[1], x[0]))


def weighted_fusion(scored_lists: Sequence[Sequence[tuple[int, float]]],
                    weights: Sequence[float]) -> list[tuple[int, float]]:
    """Min-max normalise each list's scores to [0,1], then weighted sum (the 'weighted' ranker alternative)."""
    fused: dict[int, float] = {}
    for lst, w in zip(scored_lists, weights):
        if not lst:
            continue
        vals = [s for _, s in lst]
        lo, hi = min(vals), max(vals)
        for doc, s in lst:
            norm = 1.0 if hi == lo else (s - lo) / (hi - lo)
            fused[doc] = fused.get(doc, 0.0) + w * norm
    return sorted(fused.items(), key=lambda x: (-x[1], x[0]))


# --------------------------------------------------------------------------- TODO 4
class OverlapReranker:
    """Offline stand-in for a cross-encoder: scores each (query, passage) PAIR jointly.

    score = query-term coverage + 0.5 * query-bigram (phrase) coverage.
    Unlike BM25 it rewards covering *all* distinct query terms and exact phrases,
    and unlike a bi-encoder it looks at query and passage together. A real
    cross-encoder (e.g. a NeMo Retriever reranking NIM) does this with a
    transformer over the concatenated pair and returns a relevance logit.
    """

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        q = tokenize(query)
        q_terms = set(q)
        q_bigrams = set(zip(q, q[1:]))
        out = []
        for p in passages:
            toks = tokenize(p)
            terms, bigrams = set(toks), set(zip(toks, toks[1:]))
            cov = len(q_terms & terms) / (len(q_terms) or 1)
            phr = len(q_bigrams & bigrams) / (len(q_bigrams) or 1) if q_bigrams else 0.0
            out.append(cov + 0.5 * phr)
        return out


class NIMReranker:
    """Live reranker: NeMo Retriever reranking NIM, POST /v1/ranking.

    Request : {"model", "query": {"text"}, "passages": [{"text"}...], "truncate": "END"}
    Response: {"rankings": [{"index", "logit"}, ...]}  sorted by logit, descending.
    Set NIM_RERANK_URL (default http://localhost:8000/v1/ranking for a self-hosted NIM;
    for the hosted API use the invoke URL shown on the model's build.nvidia.com page).
    """

    def __init__(self, model: str | None = None, url: str | None = None):
        self.model = model or os.getenv("NIM_RERANK_MODEL", "nvidia/llama-nemotron-rerank-1b-v2")
        self.url = url or os.getenv("NIM_RERANK_URL", "http://localhost:8000/v1/ranking")

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        import urllib.request
        body = json.dumps({"model": self.model, "query": {"text": query},
                           "passages": [{"text": p} for p in passages], "truncate": "END"}).encode()
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if os.getenv("NVIDIA_API_KEY"):
            headers["Authorization"] = f"Bearer {os.environ['NVIDIA_API_KEY']}"
        req = urllib.request.Request(self.url, data=body, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as r:
            rankings = json.load(r)["rankings"]
        scores = [float("-inf")] * len(passages)
        for item in rankings:
            scores[item["index"]] = float(item["logit"])
        return scores


# --------------------------------------------------------------------------- TODO 5
@dataclass
class HybridRetriever:
    docs: Sequence[str]
    embedder: Embedder
    reranker: Reranker | None = None
    rrf_k: int = 60
    last_trace: dict[str, list] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.bm25 = BM25(self.docs)
        self.dense = DenseIndex(self.docs, self.embedder)

    def retrieve(self, query: str, k: int = 3, candidates: int = 10, first_stage_n: int = 20,
                 rerank: bool = True) -> list[Hit]:
        """BM25 top-N + dense top-N -> RRF -> keep `candidates` -> (rerank) -> top-k."""
        sparse = self.bm25.search(query, first_stage_n)
        dense = self.dense.search(query, first_stage_n)
        fused = rrf([[i for i, _ in sparse], [i for i, _ in dense]], k=self.rrf_k)[:candidates]
        self.last_trace = {"bm25": [i for i, _ in sparse], "dense": [i for i, _ in dense],
                           "fused": [i for i, _ in fused]}
        if rerank and self.reranker is not None and fused:
            ids = [i for i, _ in fused]
            scores = self.reranker.score(query, [self.docs[i] for i in ids])
            ranked = sorted(zip(ids, scores), key=lambda x: -x[1])      # stable: ties keep fused order
            self.last_trace["reranked"] = [i for i, _ in ranked]
            return [Hit(i, s, self.docs[i]) for i, s in ranked[:k]]
        return [Hit(i, s, self.docs[i]) for i, s in fused[:k]]


# --------------------------------------------------------------------------- demo corpus
CORPUS = [
    "Error E1043 means the license server is unreachable; check port 27000 on the license host.",
    ("If you have forgotten your password, go to the self-service portal, verify your identity with the "
     "phone number on file, and then choose Reset password to set a new one; the change syncs to email "
     "within ten minutes."),
    "Password policy: passwords expire every 90 days and must contain 12 characters.",
    "Rotate API keys every 90 days from the developer console.",
    "VPN clients disconnect after 8 hours; reconnect from the tray icon.",
    "The license server runs on the host lic01 and serves floating licenses to engineers.",
    "Printer queue stuck: restart the spooler service on the print server.",
    ("Password reset tickets: password reset requests by ticket are closed automatically, "
     "password reset is self-service only."),
    "Error E2001 means the disk quota is exceeded on the home share.",
    "Request a new laptop through the hardware catalog in the service portal.",
]

QUERIES = [
    "E1043",                                   # exact identifier: lexical wins
    "reset password portal",                   # doc 7 repeats the terms, doc 1 answers: reranker fixes it
    "license server host",
]


if __name__ == "__main__":
    from labs_common.llm import HashEmbedder, get_embedder, live_mode

    live = live_mode()
    retriever = HybridRetriever(CORPUS, get_embedder() if live else HashEmbedder(),
                                reranker=NIMReranker() if live and os.getenv("NIM_RERANK_URL") else OverlapReranker())
    print(f"embedder={type(retriever.embedder).__name__} reranker={type(retriever.reranker).__name__}")
    for q in QUERIES:
        hits = retriever.retrieve(q, k=3, candidates=6)
        t = retriever.last_trace
        print(f"\nQ: {q}")
        print(f"   bm25 {t['bm25'][:5]}  dense {t['dense'][:5]}  fused {t['fused'][:5]}  reranked {t.get('reranked', [])[:5]}")
        for h in hits:
            print(f"   [{h.idx}] {h.score:7.3f}  {h.text[:70]}")
