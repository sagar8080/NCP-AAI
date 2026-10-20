from labs_common.testing import load_target
from labs_common.llm import LLMReply, ScriptedLLM

lab = load_target(__file__)


def test_parse_verdict_uses_last_verdict_and_flags_garbage():
    assert lab.parse_verdict("I will output VERDICT: A or VERDICT: B.\n...\nVERDICT: B") == "B"
    assert lab.parse_verdict("verdict = tie") == "TIE"
    assert lab.parse_verdict("**VERDICT:** A") == "A"          # markdown bold tolerated
    assert lab.parse_verdict("VERDICT: a") == "A"
    assert lab.parse_verdict("Answer A is better.") == "INVALID"
    assert lab.parse_verdict(None) == "INVALID"


def test_always_slot_a_judge_is_neutralised_by_swapping():
    always_a = ScriptedLLM(["VERDICT: A"], loop=True)
    r = lab.judge_debiased(always_a, "q", "x", "y")
    assert r.label == "tie" and r.consistent is False and r.raw == ("A", "A")
    # and the naive single-order judge would have crowned answer 1
    assert lab.judge_once(always_a, "q", "x", "y") == "1"


def test_consistent_preference_survives_the_swap_and_is_unswapped_correctly():
    # judge that always prefers the answer text "good", whichever slot it is in
    def prefers_good(messages, tools):
        u = messages[-1]["content"]
        return LLMReply(content="VERDICT: A" if "[Answer A]\ngood" in u else "VERDICT: B")
    judge = ScriptedLLM([prefers_good], loop=True)
    assert lab.judge_debiased(judge, "q", "bad", "good").label == "2"
    r = lab.judge_debiased(judge, "q", "good", "bad")
    assert r.label == "1" and r.consistent and r.raw == ("A", "B")
    assert len(judge.calls) == 4          # two calls per debiased judgement
    assert all(c["kwargs"].get("temperature") == 0.0 for c in judge.calls)


def test_cohens_kappa_corrects_for_chance():
    assert lab.cohens_kappa(["1", "2", "tie"], ["1", "2", "tie"]) == 1.0
    # 80% raw agreement but both raters say "1" most of the time -> modest kappa
    a = ["1"] * 8 + ["2"] * 2
    b = ["1"] * 7 + ["2"] + ["1", "2"]
    k = lab.cohens_kappa(a, b)
    assert abs(k - 0.375) < 1e-9          # p_o=0.8, p_e=0.68
    assert lab.cohens_kappa(["1", "1"], ["1", "1"]) == 1.0      # degenerate p_e == 1
    assert lab.cohens_kappa(["1", "2", "1", "2"], ["2", "1", "2", "1"]) < 0   # worse than chance


def test_debiasing_improves_agreement_with_humans_on_the_calibration_set():
    m = lab.run_calibration(lab.make_demo_judge())
    assert m["kappa_debiased"] > m["kappa_naive"] + 0.3
    assert m["kappa_debiased"] < 1.0      # verbosity bias is NOT fixed by swapping
    assert m["candidate_win_rate_naive"] < m["candidate_win_rate_human"]
    assert 0.0 < m["position_consistency"] < 1.0


def test_win_rate_counts_ties_as_half():
    assert lab.win_rate(["2", "tie", "1", "2"]) == 0.625
    assert lab.position_consistency([]) == 0.0
