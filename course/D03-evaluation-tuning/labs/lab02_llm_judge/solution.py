"""Lab 2 · LLM-as-a-judge with position-swap debiasing, calibrated against human labels
(reference solution).

A pairwise judge sees (question, answer in slot A, answer in slot B) and names a winner.
Real judges show *position bias*: when the two answers are close they tend to pick the one
in a fixed slot. The standard mitigation (Zheng et al., MT-Bench paper) is to ask twice with
the slots swapped and only accept a verdict that survives the swap; inconsistent pairs are
scored as a tie. Before trusting any judge you measure its agreement with human labels —
Cohen's kappa, which corrects raw agreement for chance.

Offline, `BiasedJudge` simulates a judge that recognises clearly better answers but breaks
close calls in favour of slot A. Live mode uses a real NIM as the judge.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Sequence

from labs_common.llm import LLM, LLMReply, ScriptedLLM, live_mode

Label = str   # "1" (first answer better), "2" (second better), "tie"


# --------------------------------------------------------------------------- prompt (given)
JUDGE_SYSTEM = (
    "You are an impartial judge. Compare two answers to the user's question using the rubric. "
    "Do not let answer order, length, or style influence you. Think briefly, then end with a "
    "final line exactly of the form 'VERDICT: A', 'VERDICT: B' or 'VERDICT: TIE'.")

DEFAULT_RUBRIC = ("1) Factually correct and consistent with the question. "
                  "2) Complete: answers every part. 3) Concise: no padding.")


def build_pairwise_messages(question: str, answer_a: str, answer_b: str,
                            rubric: str = DEFAULT_RUBRIC) -> list[dict[str, Any]]:
    user = (f"Rubric:\n{rubric}\n\n[Question]\n{question}\n\n"
            f"[Answer A]\n{answer_a}\n[End of Answer A]\n\n"
            f"[Answer B]\n{answer_b}\n[End of Answer B]")
    return [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}]


# --------------------------------------------------------------------------- TODO 1
_VERDICT = re.compile(r"verdict\s*[:=]\s*\**\s*(a|b|tie)\b", re.IGNORECASE)


def parse_verdict(text: str | None) -> str:
    """Return 'A', 'B', 'TIE' from the LAST 'VERDICT: x' line, or 'INVALID'.

    Using the last occurrence matters: judges often restate the format ("I must answer
    VERDICT: A or VERDICT: B") in their reasoning before committing.
    """
    if not text:
        return "INVALID"
    hits = _VERDICT.findall(text)
    return hits[-1].upper() if hits else "INVALID"


# --------------------------------------------------------------------------- TODO 2
@dataclass
class PairResult:
    label: Label            # "1", "2" or "tie" in terms of the ORIGINAL order
    consistent: bool        # both orderings agreed (ties agreeing count as consistent)
    raw: tuple[str, str]    # (verdict with 1 in slot A, verdict with 2 in slot A)


def judge_once(llm: LLM, question: str, ans1: str, ans2: str, rubric: str = DEFAULT_RUBRIC) -> Label:
    """Single ordering: ans1 in slot A. Maps A->'1', B->'2', TIE/INVALID->'tie'."""
    v = parse_verdict(llm.chat(build_pairwise_messages(question, ans1, ans2, rubric),
                               temperature=0.0).content)
    return {"A": "1", "B": "2"}.get(v, "tie")


def judge_debiased(llm: LLM, question: str, ans1: str, ans2: str,
                   rubric: str = DEFAULT_RUBRIC) -> PairResult:
    """Ask twice, swapping slots; keep the winner only if both orderings agree.

    Pass 1: ans1 in A, ans2 in B.  Pass 2: ans2 in A, ans1 in B (so 'A' now means ans2).
    Disagreement (e.g. 'A' both times = the judge just likes slot A) -> tie, inconsistent.
    """
    v1 = parse_verdict(llm.chat(build_pairwise_messages(question, ans1, ans2, rubric),
                                temperature=0.0).content)
    v2 = parse_verdict(llm.chat(build_pairwise_messages(question, ans2, ans1, rubric),
                                temperature=0.0).content)
    l1 = {"A": "1", "B": "2"}.get(v1, "tie")
    l2 = {"A": "2", "B": "1"}.get(v2, "tie")          # un-swap the second verdict
    if l1 == l2:
        return PairResult(l1, True, (v1, v2))
    return PairResult("tie", False, (v1, v2))


# --------------------------------------------------------------------------- TODO 3
def cohens_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Cohen's kappa for two raters over the same items: (p_o - p_e) / (1 - p_e).

    p_o = observed agreement; p_e = chance agreement from each rater's marginal label
    frequencies. If p_e == 1 (both raters used one identical label everywhere) return 1.0.
    """
    if len(a) != len(b) or not a:
        raise ValueError("need two equal-length, non-empty label lists")
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    p_e = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if p_e == 1.0:
        return 1.0
    return (p_o - p_e) / (1 - p_e)


# --------------------------------------------------------------------------- TODO 4
def position_consistency(results: Sequence[PairResult]) -> float:
    """Fraction of pairs whose verdict survived the swap (a judge-quality KPI to track)."""
    if not results:
        return 0.0
    return sum(r.consistent for r in results) / len(results)


def win_rate(labels: Sequence[Label], candidate: str = "2") -> float:
    """Candidate win rate with ties counted as half a win (the usual pairwise convention)."""
    if not labels:
        return 0.0
    return sum(1.0 if l == candidate else 0.5 if l == "tie" else 0.0 for l in labels) / len(labels)


# --------------------------------------------------------------------------- offline fake judge
class BiasedJudge:
    """Callable script step for ScriptedLLM that behaves like a position-biased judge.

    Each answer's hidden quality is looked up in `quality`. If one answer is better by more
    than `margin` the judge picks it; otherwise it picks slot A (position bias).
    """

    def __init__(self, quality: dict[str, float], margin: float = 0.15):
        self.quality, self.margin = quality, margin

    @staticmethod
    def _slot(text: str, slot: str) -> str:
        m = re.search(rf"\[Answer {slot}\]\n(.*?)\n\[End of Answer {slot}\]", text, re.S)
        return m.group(1) if m else ""

    def __call__(self, messages: list[dict], tools: Any = None) -> LLMReply:
        user = messages[-1]["content"]
        qa, qb = (self.quality.get(self._slot(user, s), 0.5) for s in ("A", "B"))
        if qa - qb > self.margin:
            v = "A"
        elif qb - qa > self.margin:
            v = "B"
        else:
            v = "A"                                  # close call -> favour the first slot
        return LLMReply(content=f"Both answers are plausible. Weighing the rubric...\nVERDICT: {v}")


# (question, answer_1 = baseline, answer_2 = candidate, human label, hidden quality 1, quality 2)
DEMO_PAIRS: list[tuple[str, str, str, Label, float, float]] = [
    ("Capital of Australia?", "Sydney.", "Canberra.", "2", 0.1, 0.9),
    ("2^10?", "1024", "1000", "1", 0.9, 0.1),
    ("Who wrote Dune?", "Frank Herbert wrote Dune (1965).", "Frank Herbert.", "tie", 0.8, 0.75),
    ("Boiling point of water at sea level in C?", "100 C", "About 100 degrees Celsius.", "tie", 0.8, 0.8),
    ("Largest planet?", "Saturn", "Jupiter", "2", 0.05, 0.9),
    ("HTTP status for Not Found?", "404", "It is 404 Not Found.", "tie", 0.85, 0.8),
    ("Speed of light (km/s, approx)?", "300,000 km/s", "3,000 km/s", "1", 0.9, 0.05),
    ("Chemical symbol for gold?", "Ag", "Au", "2", 0.1, 0.9),
    ("Primary colour mix: blue+yellow?", "Green.", "Green (subtractive mixing).", "tie", 0.8, 0.85),
    ("Author of 'The Selfish Gene'?", "Richard Dawkins", "Richard Dawkins (1976).", "tie", 0.8, 0.8),
    # Verbosity bias: humans call it a tie, the judge 'likes' the longer answer in BOTH orders,
    # so swapping cannot fix it -- only rubric design and human calibration catch it.
    ("Is 17 prime?", "Yes.", "Yes. 17 has no divisors other than 1 and itself; it is also a "
     "Fermat prime, and primes like it matter in number theory.", "tie", 0.7, 0.95),
]


def make_demo_judge() -> ScriptedLLM:
    quality: dict[str, float] = {}
    for _, a1, a2, _, q1, q2 in DEMO_PAIRS:
        quality[a1], quality[a2] = q1, q2
    return ScriptedLLM([BiasedJudge(quality)], loop=True)


def run_calibration(llm: LLM) -> dict[str, float]:
    """Judge every demo pair naively and debiased; compare both with the human labels."""
    human = [p[3] for p in DEMO_PAIRS]
    naive = [judge_once(llm, q, a1, a2) for q, a1, a2, *_ in DEMO_PAIRS]
    deb = [judge_debiased(llm, q, a1, a2) for q, a1, a2, *_ in DEMO_PAIRS]
    return {
        "kappa_naive": cohens_kappa(naive, human),
        "kappa_debiased": cohens_kappa([r.label for r in deb], human),
        "position_consistency": position_consistency(deb),
        "candidate_win_rate_naive": win_rate(naive),
        "candidate_win_rate_debiased": win_rate([r.label for r in deb]),
        "candidate_win_rate_human": win_rate(human),
    }


if __name__ == "__main__":
    print(f"Offline biased judge vs {len(DEMO_PAIRS)} human-labelled pairs:")
    for k, v in run_calibration(make_demo_judge()).items():
        print(f"  {k:30s} {v:.3f}")
    print("Naive judging hands every close call to slot A (the baseline), deflating the "
          "candidate's win rate; swap-debiasing turns those into ties and raises kappa. "
          "The remaining disagreement is verbosity bias, which survives the swap.")
    if live_mode():
        from labs_common.llm import get_llm
        print("\nLive NIM judge:")
        for k, v in run_calibration(get_llm()).items():
            print(f"  {k:30s} {v:.3f}")
