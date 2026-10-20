from labs_common.testing import load_target
lab = load_target(__file__)

import math

import pytest

from labs_common.llm import HashEmbedder


class ConceptEmbedder:
    """Test double for a *semantic* embedder: synonyms share a dimension, unknown words are ignored."""
    CONCEPTS = {"reset": 0, "recover": 0, "restore": 0, "password": 1, "secret": 1, "passphrase": 1,
                "login": 2, "signin": 2, "vpn": 3, "tunnel": 3, "disconnect": 4, "drops": 4}

    def __init__(self):
        self.calls: list[tuple[int, str]] = []

    def embed(self, texts, input_type="passage"):
        self.calls.append((len(texts), input_type))
        out = []
        for t in texts:
            v = [0.0] * 8
            for tok in lab.tokenize(t):
                if tok in self.CONCEPTS:
                    v[self.CONCEPTS[tok]] += 1.0
            out.append(v)
        return out


MINI = ["Error E1043 means the license server is unreachable.",
        "Password reset is done in the self-service portal.",
        "VPN clients disconnect after 8 hours."]


# ---------------------------------------------------------------- TODO 1: BM25
def test_bm25_idf_rewards_rare_terms():
    bm = lab.BM25(["alpha beta", "alpha gamma", "alpha delta", "omega beta"])
    assert bm.idf("omega") > bm.idf("beta") > bm.idf("alpha") > 0
    assert bm.idf("alpha") == pytest.approx(math.log((4 - 3 + 0.5) / (3 + 0.5) + 1))


def test_bm25_term_frequency_saturates():
    docs = ["cat " * n for n in (1, 2, 10, 11)] + ["dog"]
    bm = lab.BM25(docs, b=0.0)                       # b=0 isolates the k1 saturation effect
    s = [bm.score("cat", i) for i in range(4)]
    assert s[1] - s[0] > 10 * (s[3] - s[2]) > 0      # 1->2 matters, 10->11 barely does


def test_bm25_length_normalisation_controlled_by_b():
    docs = ["apple pie", "apple " + "filler " * 20, "banana"]
    assert lab.BM25(docs, b=0.75).score("apple", 0) > lab.BM25(docs, b=0.75).score("apple", 1)
    assert lab.BM25(docs, b=0.0).score("apple", 0) == pytest.approx(lab.BM25(docs, b=0.0).score("apple", 1))


def test_bm25_search_excludes_non_matching_docs():
    bm = lab.BM25(MINI)
    assert [i for i, _ in bm.search("E1043")] == [0]
    assert bm.search("recover my login secret") == []  # zero lexical overlap -> nothing


# ---------------------------------------------------------------- TODO 2: dense
def test_dense_uses_passage_at_index_time_and_query_at_search_time():
    emb = ConceptEmbedder()
    idx = lab.DenseIndex(MINI, emb)
    idx.search("recover my login secret")
    idx.search("vpn drops")
    assert emb.calls == [(3, "passage"), (1, "query"), (1, "query")]   # passages embedded once


# ---------------------------------------------------------------- TODO 3: fusion
def test_rrf_formula_and_agreement_beats_single_first_place():
    fused = dict(lab.rrf([[10, 20, 30], [20, 40]], k=60))
    assert fused[20] == pytest.approx(1 / 62 + 1 / 61)
    assert fused[10] == pytest.approx(1 / 61)
    assert max(fused, key=fused.get) == 20     # 2nd + 1st beats a lone 1st


def test_weighted_fusion_normalises_scales():
    bm25_scores = [(1, 42.0), (2, 21.0)]        # unbounded BM25 scale
    cos_scores = [(2, 0.90), (1, 0.10)]         # cosine scale
    assert [d for d, _ in lab.weighted_fusion([bm25_scores, cos_scores], [1.0, 0.0])] == [1, 2]
    assert [d for d, _ in lab.weighted_fusion([bm25_scores, cos_scores], [0.0, 1.0])] == [2, 1]


# ---------------------------------------------------------------- TODO 5: hybrid pipeline
def test_hybrid_covers_what_each_retriever_misses():
    r = lab.HybridRetriever(MINI, ConceptEmbedder())
    assert r.dense.search("E1043") == []                     # the embedder cannot represent the code
    assert r.retrieve("E1043", k=1, rerank=False)[0].idx == 0            # BM25 carries it
    assert r.retrieve("recover my login secret", k=1, rerank=False)[0].idx == 1   # dense carries it


# ---------------------------------------------------------------- TODO 4: rerank
def test_reranker_reorders_fused_candidates():
    r = lab.HybridRetriever(lab.CORPUS, HashEmbedder(), reranker=lab.OverlapReranker())
    hits = r.retrieve("reset password portal", k=2, candidates=6)
    assert r.last_trace["fused"][0] == 7                     # keyword-stuffed doc wins first stage
    assert hits[0].idx == 1                                  # the pairwise scorer promotes the answer
    assert r.last_trace["reranked"][:2] == [1, 7]


def test_reranker_cannot_recover_what_first_stage_dropped():
    r = lab.HybridRetriever(lab.CORPUS, HashEmbedder(), reranker=lab.OverlapReranker())
    hits = r.retrieve("reset password portal", k=1, candidates=1)
    assert hits[0].idx == 7                                  # recall ceiling set by the candidate pool
