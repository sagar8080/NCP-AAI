import math

from labs_common.testing import load_target

lab = load_target(__file__)

REL = {"d1", "d4"}


def test_recall_and_precision_at_k():
    ranked = ["d3", "d1", "d2", "d4", "d5"]
    assert lab.recall_at_k(ranked, REL, 2) == 0.5
    assert lab.recall_at_k(ranked, REL, 4) == 1.0
    assert lab.precision_at_k(ranked, REL, 4) == 0.5
    assert lab.precision_at_k(["d1"], REL, 5) == 0.2       # denominator is k, not list length
    assert lab.recall_at_k(ranked, set(), 3) == 0.0


def test_mrr_only_cares_about_the_first_relevant_hit():
    assert lab.reciprocal_rank(["d3", "d2", "d1", "d4"], REL) == 1 / 3
    assert lab.reciprocal_rank(["d2", "d3"], REL) == 0.0
    runs = [(["d1", "d2"], REL), (["d2", "d4"], REL), (["d2", "d3"], REL)]
    assert math.isclose(lab.mean_reciprocal_rank(runs), (1 + 0.5 + 0) / 3)


def test_ndcg_sees_order_and_grades_where_recall_does_not():
    grades = {"d1": 3, "d4": 2, "d5": 1}
    good, bad = ["d1", "d4", "d5"], ["d5", "d4", "d1"]
    assert lab.recall_at_k(good, set(grades), 3) == lab.recall_at_k(bad, set(grades), 3) == 1.0
    assert math.isclose(lab.ndcg_at_k(good, grades, 3), 1.0)
    assert lab.ndcg_at_k(bad, grades, 3) < 0.8
    # ideal DCG includes judged docs that were never retrieved -> missing d1 is penalised
    assert lab.ndcg_at_k(["d4", "d5", "d2"], grades, 3) < lab.ndcg_at_k(["d1", "d5", "d2"], grades, 3)
    # exact value check: gains [0,3] -> (2^3-1)/log2(3) ; ideal [3,2]
    expected = (7 / math.log2(3)) / (7 / 1 + 3 / math.log2(3))
    assert math.isclose(lab.ndcg_at_k(["d2", "d1"], grades, 2), expected)


def test_context_precision_rewards_relevant_chunks_first():
    assert lab.context_precision([True, True, False]) == 1.0
    assert math.isclose(lab.context_precision([False, True, True]), (1 / 2 + 2 / 3) / 2)
    assert lab.context_precision([False, False]) == 0.0


def test_faithfulness_catches_a_changed_number_and_is_relative_to_context():
    ctx = [lab.CHUNKS["d1"], lab.CHUNKS["d4"]]
    assert lab.faithfulness("The H100 SXM has 80 GB of HBM3 memory.", ctx) == 1.0
    assert lab.faithfulness("The H100 SXM has 96 GB of HBM3 memory.", ctx) == 0.0
    # a TRUE statement that the retrieved context does not contain is still unfaithful
    assert lab.faithfulness("NVLink connects GPUs within a server.", ctx) == 0.0
    mixed = "The H100 SXM has 80 GB of HBM3 memory. It was designed on Mars."
    assert lab.faithfulness(mixed, ctx) == 0.5


def test_full_report_separates_retrieval_failure_from_generation_failure():
    good_rank = ["d1", "d4", "d3", "d2", "d5"]
    bad_rank = ["d3", "d2", "d4", "d1", "d5"]
    wrong = "The H100 SXM has 96 GB of HBM3 memory. Its memory bandwidth is 3.35 TB/s."
    gen_fail = lab.evaluate_rag_sample(good_rank, lab.CHUNKS, lab.GRADES, wrong, lab.REFERENCE)
    assert gen_fail.context_recall == 1.0 and gen_fail.faithfulness == 0.5   # retrieval fine, LLM wrong
    ret_fail = lab.evaluate_rag_sample(bad_rank, lab.CHUNKS, lab.GRADES, lab.REFERENCE, lab.REFERENCE)
    assert ret_fail.context_recall < 1.0 and ret_fail.mrr < 1.0             # retrieval is the culprit
