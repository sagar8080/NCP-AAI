from labs_common.testing import load_target
lab = load_target(__file__)

import re
from fractions import Fraction

import pytest

from labs_common.llm import ScriptedLLM


def _eval_exact(expr: str) -> Fraction:
    """Evaluate a Game-of-24 expression with exact fractions (1/5 stays exact)."""
    assert re.fullmatch(r"[\d+\-*/() ]+", expr), expr
    return eval(re.sub(r"\d+", lambda m: f"Fraction({m.group()})", expr), {"Fraction": Fraction})


# ----------------------------------------------------------------------------- Part A
def test_extract_answer_normalises_and_ignores_think_trace():
    assert lab.extract_answer("so 6*7\nANSWER: 42.0") == "42"
    assert lab.extract_answer("ANSWER: $1,200") == "1200"
    assert lab.extract_answer("first ANSWER: 3 ... wait, recheck. ANSWER: 4") == "4"   # last one wins
    assert lab.extract_answer("<think>ANSWER: 99</think> ANSWER: Refund.") == "refund"
    assert lab.extract_answer("no final line here") is None


def test_majority_vote_on_final_answer_with_agreement_as_confidence():
    llm = ScriptedLLM(["path a ANSWER: 36", "path b ANSWER: 24", "path c ANSWER: 36.0",
                       "garbled, no answer", "path d ANSWER: 36"])
    res = lab.self_consistency(llm, "q", n=5, temperature=0.8, early_stop=False)
    assert res.answer == "36"
    assert res.votes == {"36": 3, "24": 1}
    # unparseable sample still cost a call, so it counts in the denominator
    assert res.samples == 5 and res.agreement == pytest.approx(3 / 5)
    assert res.tokens == 5 * 120
    assert all(c["kwargs"].get("temperature") == 0.8 for c in llm.calls)


def test_abstains_when_agreement_below_threshold():
    llm = ScriptedLLM(["ANSWER: 1", "ANSWER: 2", "ANSWER: 3", "ANSWER: 1", "ANSWER: 4"])
    res = lab.self_consistency(llm, "q", n=5, temperature=0.7, min_agreement=0.6, early_stop=False)
    assert res.abstained and res.answer is None
    assert res.agreement == pytest.approx(0.4)


def test_greedy_sampling_is_rejected():
    with pytest.raises(ValueError):
        lab.self_consistency(ScriptedLLM(["ANSWER: 1"], loop=True), "q", n=5, temperature=0.0)


def test_early_stop_saves_samples_once_leader_is_unbeatable():
    llm = ScriptedLLM(["ANSWER: 7"] * 3 + ["ANSWER: 8"] * 2)
    res = lab.self_consistency(llm, "q", n=5, temperature=0.7, early_stop=True)
    assert res.answer == "7"
    assert res.samples == 3 and len(llm.calls) == 3     # 3 votes > 0 + 2 remaining


# ----------------------------------------------------------------------------- Part B
def test_propose_merges_two_numbers_exactly():
    children = lab.propose(lab.start_state([1, 5]))
    values = sorted({c[0][0] for c in children})
    assert all(len(c) == 1 for c in children)
    assert Fraction(1, 5) in values and Fraction(6) in values and Fraction(-4) in values


def test_tot_with_lookahead_evaluator_solves_with_beam_one():
    for nums in ([4, 9, 10, 13], [1, 5, 5, 5], [3, 3, 8, 8]):
        res = lab.tot_bfs(nums, beam=1)
        assert res.expression is not None, nums
        assert _eval_exact(res.expression) == 24
        assert sorted(int(x) for x in re.findall(r"\d+", res.expression)) == sorted(nums)


def test_impossible_branches_are_pruned():
    res = lab.tot_bfs([1, 1, 1, 1], beam=5)
    assert res.expression is None
    assert res.frontier_sizes[0] == 0            # every 3-number state scored 'impossible'


def test_weak_evaluator_needs_wider_beam_and_more_compute():
    weak_narrow = lab.tot_bfs([2, 3, 5, 12], beam=1, scorer=lab.closeness_score)
    weak_wide = lab.tot_bfs([2, 3, 5, 12], beam=40, scorer=lab.closeness_score)
    strong = lab.tot_bfs([2, 3, 5, 12], beam=1, scorer=lab.lookahead_score)
    assert weak_narrow.expression is None
    assert weak_wide.expression is not None and _eval_exact(weak_wide.expression) == 24
    assert strong.expression is not None
    assert strong.evaluations < weak_wide.evaluations / 3
    assert all(size <= 40 for size in weak_wide.frontier_sizes)
