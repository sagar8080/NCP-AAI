from labs_common.testing import load_target
lab = load_target(__file__)

Step, Trajectory = lab.Step, lab.Trajectory
LOOKUP = Step.of("lookup_invoice", invoice_id="INV-7")
CONVERT = Step.of("convert_currency", amount=120, from_currency="USD", to_currency="EUR")


def test_final_answer_normalisation_is_lenient_on_format_not_on_value():
    assert lab.final_answer_match("The answer is 1,234.", "the answer is 1234") == 1.0
    assert lab.final_answer_match("108.", "108") == 1.0
    assert lab.final_answer_match("0.9", "0.90") == 0.0      # exact match: value strings differ
    assert lab.final_answer_match("109", "108") == 0.0


def test_tool_call_prf_counts_duplicates_as_false_positives_and_checks_args():
    gold = [LOOKUP, CONVERT]
    p, r, f1 = lab.tool_call_prf([LOOKUP, LOOKUP, CONVERT], gold)
    assert (round(p, 3), r) == (0.667, 1.0)
    # right tool, wrong argument -> not a match when args are checked, a match when names only
    wrong_arg = Step.of("convert_currency", amount=120, from_currency="USD", to_currency="GBP")
    assert lab.tool_call_prf([LOOKUP, wrong_arg], gold)[1] == 0.5
    assert lab.tool_call_prf([LOOKUP, wrong_arg], gold, match_args=False)[1] == 1.0
    # case / number formatting in args is normalised
    loose = Step.of("convert_currency", amount="120.0", from_currency="usd", to_currency="eur")
    assert lab.tool_call_prf([LOOKUP, loose], gold) == (1.0, 1.0, 1.0)
    assert lab.tool_call_prf([], []) == (1.0, 1.0, 1.0)
    assert lab.tool_call_prf([], gold) == (0.0, 0.0, 0.0)


def test_order_score_detects_dependency_violation_but_tolerates_extra_steps():
    assert lab.order_score([LOOKUP, CONVERT], [LOOKUP, CONVERT]) == 1.0
    assert lab.order_score([CONVERT, LOOKUP], [LOOKUP, CONVERT]) == 0.5
    extra = Step.of("search_web", q="eur rate")
    assert lab.order_score([LOOKUP, extra, CONVERT], [LOOKUP, CONVERT]) == 1.0


def test_redundant_steps_normalises_arguments():
    same_again = Step.of("lookup_invoice", invoice_id="inv-7 ")
    assert lab.redundant_steps([LOOKUP, same_again, CONVERT]) == 1
    assert lab.redundant_steps([LOOKUP, CONVERT]) == 0


def test_right_answer_wrong_path_fails_trajectory_eval():
    gold = Trajectory([LOOKUP, CONVERT], "108")
    lucky = Trajectory([LOOKUP], "108")                # skipped the rate tool, guessed
    rep = lab.evaluate_trajectory(lucky, gold)
    assert rep.final_answer_score == 1.0 and not rep.passed
    assert any("missing" in r for r in rep.reasons)
    swapped = Trajectory([CONVERT, LOOKUP], "108")
    rep2 = lab.evaluate_trajectory(swapped, gold)
    assert not rep2.passed and any("order" in r for r in rep2.reasons)
    assert lab.evaluate_trajectory(Trajectory([LOOKUP, CONVERT], "108"), gold).passed


def test_end_to_end_with_scripted_agents():
    results = {name: lab.evaluate_trajectory(
        lab.run_agent(llm, lab.QUESTION, lab.TOOLS, lab.TOOL_SCHEMAS), lab.GOLD)
        for name, llm in lab.demo_agents().items()}
    assert all(r.final_answer_score == 1.0 for r in results.values())   # outcome-only: 3/3
    assert [n for n, r in results.items() if r.passed] == ["good"]       # process-aware: 1/3
    assert results["loopy"].redundant_steps == 1
