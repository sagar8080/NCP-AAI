"""Lab 3 · Retrieval metrics (recall@k, precision@k, MRR, nDCG) and RAG metrics
(context precision / recall, faithfulness) — reference solution.

Retrieval metrics score the ranked list the retriever returns against relevance labels.
RAG metrics score the generation step: is every claim in the answer supported by the
retrieved context (faithfulness / groundedness), and did the context contain what the
reference answer needed (context recall)?

Production tools (RAGAS, NeMo Evaluator's RAG flow, `nat eval` with `_type: ragas`) use a
judge LLM to split answers into claims and to decide support. Here the claim splitter and
the support check are deterministic (sentence split + lexical coverage) so the maths is
testable offline; live mode swaps in a NIM judge for the support decision.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Callable, Sequence

from labs_common.llm import LLM, live_mode


# --------------------------------------------------------------------------- TODO 1
def recall_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    """Share of ALL relevant docs that appear in the top-k. Rank-blind inside the cut-off."""
    # TODO 1: |top-k ∩ relevant| / |relevant|
    raise NotImplementedError("TODO 1: |top-k ∩ relevant| / |relevant|")


def precision_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    """Share of the top-k slots that hold relevant docs (denominator is k, not len(retrieved))."""
    # TODO 1: relevant docs in top-k / k
    raise NotImplementedError("TODO 1: relevant docs in top-k / k")


# --------------------------------------------------------------------------- TODO 2
def reciprocal_rank(retrieved: Sequence[str], relevant: set[str]) -> float:
    """1 / rank of the FIRST relevant doc (1-based); 0 if none retrieved."""
    # TODO 2: 1 / rank of first relevant doc (0 if none)
    raise NotImplementedError("TODO 2: 1 / rank of first relevant doc (0 if none)")


def mean_reciprocal_rank(runs: Sequence[tuple[Sequence[str], set[str]]]) -> float:
    # TODO 2: average reciprocal_rank over runs
    raise NotImplementedError("TODO 2: average reciprocal_rank over runs")


# --------------------------------------------------------------------------- TODO 3
def dcg(gains: Sequence[float]) -> float:
    """Discounted cumulative gain with exponential gain: sum (2^rel - 1) / log2(rank + 1)."""
    # TODO 3: sum (2^g - 1) / log2(rank + 1)
    raise NotImplementedError("TODO 3: sum (2^g - 1) / log2(rank + 1)")


def ndcg_at_k(retrieved: Sequence[str], grades: dict[str, int], k: int) -> float:
    """nDCG@k with graded relevance (0 = irrelevant, higher = better).

    Ideal DCG uses the best possible ordering of ALL judged docs, not just the retrieved
    ones — so failing to retrieve a highly relevant doc is penalised.
    """
    # TODO 3: DCG of the top-k over DCG of the ideal ordering of ALL judged docs
    raise NotImplementedError("TODO 3: DCG of the top-k over DCG of the ideal ordering of ALL judged docs")


# --------------------------------------------------------------------------- TODO 4
def context_precision(relevance_flags: Sequence[bool]) -> float:
    """RAGAS-style context precision: mean of precision@i over the positions i that hold a
    relevant chunk. Rewards putting the useful chunks FIRST (what the generator reads most)."""
    # TODO 4: mean of precision@i over relevant positions i
    raise NotImplementedError("TODO 4: mean of precision@i over relevant positions i")


# --------------------------------------------------------------------------- claims & support (given)
_STOP = set("a an the of to in on for and or is are was were be by with as at it its this that "
            "from which who what when where how than then".split())
_TOK = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def content_tokens(text: str) -> set[str]:
    return {t for t in _TOK.findall(text.lower()) if t not in _STOP}


def split_claims(answer: str) -> list[str]:
    """Naive claim splitter: one claim per sentence (a judge LLM does this in RAGAS)."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer.strip()) if s.strip()]


def lexical_support(claim: str, contexts: Sequence[str], threshold: float = 0.8) -> bool:
    """A claim is 'supported' if >= threshold of its content tokens occur in ONE context chunk.
    Numbers must match exactly — a changed figure is the classic unfaithful claim."""
    toks = content_tokens(claim)
    if not toks:
        return True
    for c in contexts:
        ctoks = content_tokens(c)
        nums = {t for t in toks if t[0].isdigit()}
        if nums - ctoks:
            continue
        if len(toks & ctoks) / len(toks) >= threshold:
            return True
    return False


SupportFn = Callable[[str, Sequence[str]], bool]


# --------------------------------------------------------------------------- TODO 5
def faithfulness(answer: str, contexts: Sequence[str], supports: SupportFn = lexical_support) -> float:
    """Supported claims / total claims. Says nothing about correctness vs. the reference —
    an answer can be perfectly faithful to a wrong or irrelevant chunk."""
    # TODO 5: supported answer claims / all answer claims
    raise NotImplementedError("TODO 5: supported answer claims / all answer claims")


def context_recall(reference_answer: str, contexts: Sequence[str],
                   supports: SupportFn = lexical_support) -> float:
    """Share of the REFERENCE answer's claims that the retrieved context supports — i.e. did
    retrieval bring back what a correct answer needs? Requires a ground-truth answer."""
    # TODO 5: supported reference claims / all reference claims
    raise NotImplementedError("TODO 5: supported reference claims / all reference claims")


@dataclass
class RagReport:
    recall_at_k: float
    mrr: float
    ndcg_at_k: float
    context_precision: float
    context_recall: float
    faithfulness: float


def evaluate_rag_sample(retrieved_ids: Sequence[str], chunks: dict[str, str], grades: dict[str, int],
                        answer: str, reference: str, k: int = 3,
                        supports: SupportFn = lexical_support) -> RagReport:
    """One sample, all metrics. Relevant = grade > 0."""
    relevant = {d for d, g in grades.items() if g > 0}
    top = list(retrieved_ids[:k])
    ctx = [chunks[d] for d in top]
    return RagReport(
        recall_at_k=recall_at_k(retrieved_ids, relevant, k),
        mrr=reciprocal_rank(retrieved_ids, relevant),
        ndcg_at_k=ndcg_at_k(retrieved_ids, grades, k),
        context_precision=context_precision([d in relevant for d in top]),
        context_recall=context_recall(reference, ctx, supports),
        faithfulness=faithfulness(answer, ctx, supports),
    )


# --------------------------------------------------------------------------- live judge (optional)
def llm_support(llm: LLM) -> SupportFn:
    """Judge-based support check (what RAGAS / NeMo Evaluator do with a judge LLM)."""
    def _supports(claim: str, contexts: Sequence[str]) -> bool:
        prompt = ("Context:\n" + "\n---\n".join(contexts) + f"\n\nClaim: {claim}\n"
                  "Is the claim fully supported by the context? Reply SUPPORTED or UNSUPPORTED.")
        out = llm.chat([{"role": "user", "content": prompt}], temperature=0.0, max_tokens=8).content or ""
        return out.strip().upper().startswith("SUPPORTED")
    return _supports


# --------------------------------------------------------------------------- demo data
CHUNKS = {
    "d1": "The H100 GPU has 80 GB of HBM3 memory in the SXM form factor.",
    "d2": "The A100 GPU was released in 2020 with 40 GB or 80 GB of memory.",
    "d3": "NVLink connects GPUs within a server for high-bandwidth communication.",
    "d4": "The H100 SXM delivers memory bandwidth of 3.35 TB/s.",
    "d5": "Grace Hopper pairs a Grace CPU with a Hopper GPU.",
}
GRADES = {"d1": 3, "d4": 2, "d5": 1}         # graded relevance for "H100 memory size and bandwidth"
REFERENCE = "The H100 SXM has 80 GB of HBM3 memory. Its memory bandwidth is 3.35 TB/s."


if __name__ == "__main__":
    good_rank = ["d1", "d4", "d3", "d2", "d5"]
    bad_rank = ["d3", "d2", "d4", "d1", "d5"]
    faithful = "The H100 SXM has 80 GB of HBM3 memory. Its memory bandwidth is 3.35 TB/s."
    unfaithful = "The H100 SXM has 96 GB of HBM3 memory. Its memory bandwidth is 3.35 TB/s."
    for name, rank, ans in [("good ranking + faithful", good_rank, faithful),
                            ("good ranking + wrong figure", good_rank, unfaithful),
                            ("bad ranking + same answer", bad_rank, faithful)]:
        r = evaluate_rag_sample(rank, CHUNKS, GRADES, ans, REFERENCE, k=3)
        print(f"{name:28s} " + " ".join(f"{k}={v:.2f}" for k, v in vars(r).items()))
    print("\nThe same (true) answer scores faithfulness 0.50 on the bad ranking: faithfulness is "
          "measured against the RETRIEVED context, not against the world.")
    print("recall@5 is identical for both rankings; MRR / nDCG / context precision see the order.")
    print(f"recall@5 good={recall_at_k(good_rank, set(GRADES), 5):.2f} "
          f"bad={recall_at_k(bad_rank, set(GRADES), 5):.2f}")
    if live_mode():
        from labs_common.llm import get_llm
        judge = llm_support(get_llm())
        print("\nLive judge faithfulness:",
              faithfulness(unfaithful, [CHUNKS[d] for d in good_rank[:3]], judge))
