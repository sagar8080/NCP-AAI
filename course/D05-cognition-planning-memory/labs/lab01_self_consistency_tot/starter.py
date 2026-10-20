"""Lab 1 (STARTER: fill in the TODOs): self-consistency voting and Tree-of-Thoughts BFS.

Part A  self_consistency(): sample N reasoning paths, vote on the *normalised final answer*,
        report agreement as a confidence signal, abstain below a threshold, stop early when
        the leader can no longer be overtaken.
Part B  tot_bfs(): breadth-first Tree-of-Thoughts over the Game of 24 with a pluggable
        state scorer (the "evaluator") and a beam that bounds cost.

Run the demo:  cd course/D05-cognition-planning-memory/labs/lab01_self_consistency_tot && python solution.py
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import combinations
from typing import Callable, Optional

from labs_common.llm import LLM, ScriptedLLM, live_mode, get_llm

# =============================================================================== Part A
SC_SYSTEM = ("Solve the problem. Think step by step, then finish with a final line "
             "'ANSWER: <value>'. The value must be a single number or short label.")

_ANSWER_RE = re.compile(r"ANSWER\s*[:=]", re.IGNORECASE)


def extract_answer(text: Optional[str]) -> Optional[str]:
    """Return the normalised final answer from a reasoning trace, or None if absent.

    * uses the LAST 'ANSWER:' line (models sometimes restate intermediate answers)
    * ignores anything inside <think>...</think> (reasoning traces are not answers)
    * numbers are canonicalised: '42.0', '42', ' 42 ' and '$42' all become '42'; '0.50' -> '0.5'
    * labels are lower-cased and stripped of trailing punctuation
    """
    # TODO 1: extract and normalise the final answer
    # - strip <think>...</think> blocks first; return None if no 'ANSWER:' marker
    # - take the text after the LAST marker (first line only), strip '*', '.', spaces
    # - numbers: drop ',' and '$', parse with Fraction; integers -> str(int), else format(float, 'g')
    # - labels: lower-case
    raise NotImplementedError("TODO 1: extract and normalise the final answer")


@dataclass
class VoteResult:
    answer: Optional[str]            # None when abstaining
    agreement: float                 # top votes / samples drawn (unparseable samples count)
    votes: dict[str, int]
    samples: int                     # how many LLM calls were actually made
    tokens: int                      # total tokens spent (prompt + completion)
    abstained: bool = False


def self_consistency(llm: LLM, question: str, n: int = 5, temperature: float = 0.7,
                     min_agreement: float = 0.5, early_stop: bool = True) -> VoteResult:
    """Majority vote over n sampled chains of thought.

    Real deployments issue the n requests in parallel (latency ~ one call). Here they are
    sequential so early stopping can be demonstrated: we stop as soon as the leader has more
    votes than the runner-up could reach with every remaining sample.
    """
    # TODO 2: sample n chains of thought and majority-vote the final answer
    # - ValueError if n < 1, or n > 1 with temperature <= 0 (greedy = no diversity)
    # - call llm.chat(messages, temperature=temperature) with SC_SYSTEM + question; sum reply.usage into tokens
    # - tally extract_answer() votes; unparseable samples count in `samples` but get no vote
    # - early stop: break when lead > runner_up + (n - samples)
    # - agreement = top / samples; abstain (answer=None, abstained=True) below min_agreement or with no votes
    raise NotImplementedError("TODO 2: sample n chains of thought and majority-vote the final answer")


# =============================================================================== Part B
Item = tuple[Fraction, str]          # (value, expression that produced it)
State = tuple[Item, ...]             # remaining numbers; a solved state has one item == 24
TARGET = Fraction(24)


def start_state(numbers: list[int]) -> State:
    return tuple((Fraction(x), str(x)) for x in numbers)


def canonical(state: State) -> tuple[Fraction, ...]:
    """States with the same multiset of values are equivalent for the search (dedupe key)."""
    return tuple(sorted(v for v, _ in state))


def propose(state: State) -> list[State]:
    """Thought generator: combine any two numbers with + - * / into one.

    In an LLM ToT this is a 'propose' prompt returning k next steps; here it is exhaustive
    so the lab is deterministic. Exact Fractions avoid float error (1/5 must stay exact).
    """
    # TODO 3: generate every child state by merging two numbers with + - * /
    # - for each pair (i, j): a+b, a*b, a-b, b-a, a/b (b != 0), b/a (a != 0)
    # - child = remaining items + ((value, '(expr)'),) ; keep values as Fraction
    raise NotImplementedError("TODO 3: generate every child state by merging two numbers with + - * /")


def is_goal(state: State) -> bool:
    return len(state) == 1 and state[0][0] == TARGET


def closeness_score(state: State) -> float:
    """WEAK evaluator in [0, 1]: 'how close to 24 does anything look right now?'.

    A plausible-sounding heuristic with no real lookahead. It ranks states by the value
    nearest to 24 among the numbers and their one-step combinations. Compare it with
    lookahead_score to see why evaluator quality matters more than beam width.
    """
    values = [v for v, _ in state]
    if len(values) == 1:
        return 1.0 if values[0] == TARGET else 0.0
    candidates = list(values) + [c[-1][0] for c in propose(state)]
    best = min(abs(v - TARGET) for v in candidates)
    return 0.9 / (1.0 + float(best) / 4.0)


def lookahead_score(state: State) -> float:
    """STRONG evaluator in [0, 1], like ToT's 'sure / likely / impossible' value prompt.

    1 number  -> 1.0 if it is 24 else 0.0                          (sure / impossible)
    2 numbers -> 1.0 if one operation reaches 24 else 0.0          (one-step lookahead)
    3+        -> fraction of child states that are 'sure' (score 1.0). 0.0 means no child
                 can finish, so the branch is pruned as impossible.
    """
    # TODO 4: strong evaluator ('sure / likely / impossible')
    # - 1 number: 1.0 if == 24 else 0.0
    # - 2 numbers: 1.0 if any child is_goal else 0.0
    # - 3+ numbers: fraction of children whose lookahead_score == 1.0
    raise NotImplementedError("TODO 4: strong evaluator ('sure / likely / impossible')")


@dataclass
class ToTResult:
    expression: Optional[str]
    evaluations: int                 # scorer calls (an LLM call each in a real ToT)
    expansions: int                  # propose calls
    frontier_sizes: list[int] = field(default_factory=list)


def tot_bfs(numbers: list[int], beam: int = 5,
            scorer: Callable[[State], float] = lookahead_score) -> ToTResult:
    """Tree-of-Thoughts BFS: propose -> dedupe -> evaluate -> keep top-`beam` -> repeat.

    Depth is len(numbers) - 1 (each step merges two numbers). Returns the first goal found.
    """
    # TODO 5: BFS with a beam
    # - depth = len(numbers) - 1; frontier starts as [start_state(numbers)]
    # - expand each frontier state with propose() (count expansions); return ToTResult on the first is_goal child
    # - dedupe children with canonical() before scoring; count one evaluation per scorer call
    # - keep the top-`beam` by score, dropping score 0.0 (impossible); append len(frontier) to frontier_sizes
    # - return ToTResult(None, ...) when the frontier empties or depth is exhausted; ValueError if beam < 1
    raise NotImplementedError("TODO 5: BFS with a beam")


# =============================================================================== demo
def _offline_llm() -> ScriptedLLM:
    return ScriptedLLM([
        "15 apples, 3 eaten... 12 left, twice as many pears = 24. ANSWER: 36",
        "12 apples left, 24 pears. 12+24 = 36. ANSWER: 36",
        "I think pears = 12. 12+12 = 24. ANSWER: 24",
        "Apples 12, pears 24, total ANSWER: 36.0",
        "Total fruit: ANSWER: 36",
    ])


if __name__ == "__main__":
    q = ("A basket has 15 apples. 3 are eaten. There are twice as many pears as remaining "
         "apples. How many fruits are in the basket now?")
    llm = get_llm() if live_mode() else _offline_llm()
    print(f"[{'live' if live_mode() else 'offline'}] self-consistency, n=5")
    res = self_consistency(llm, q, n=5, temperature=0.7, min_agreement=0.6)
    print(f"  answer={res.answer} agreement={res.agreement:.2f} votes={res.votes} "
          f"samples={res.samples} tokens={res.tokens} abstained={res.abstained}")

    print("\nTree-of-Thoughts BFS on Game of 24")
    for nums in ([4, 9, 10, 13], [2, 3, 5, 12], [1, 1, 1, 1]):
        for name, scorer, b in (("lookahead", lookahead_score, 1), ("closeness", closeness_score, 1),
                                ("closeness", closeness_score, 40)):
            r = tot_bfs(nums, beam=b, scorer=scorer)
            print(f"  {nums} {name:9s} beam={b:2d}: {r.expression or 'no solution':20s} "
                  f"evaluations={r.evaluations}")
