"""Lab 1 · Trajectory evaluation vs final-answer evaluation (reference solution).

An agent can reach the right final answer through a wrong path (it guessed an exchange
rate instead of calling the tool) or a wasteful path (it called the same tool twice).
Final-answer scoring cannot see either; trajectory scoring can. This module implements
a deterministic, reference-based trajectory evaluator:

* final-answer match after normalisation          (outcome)
* tool-call precision / recall / F1 (with args)    (did it call the right tools, right args?)
* order score (LCS of tool names / gold length)    (did dependent calls happen in order?)
* redundant steps (repeated identical calls)       (efficiency / loop smell)
* a combined verdict with explicit failure reasons

Run `python solution.py` for an offline demo (ScriptedLLM agents); live mode runs the
same tiny agent loop against a real NIM endpoint and scores its trajectory.
"""
from __future__ import annotations

import json
import re
import string
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable

from labs_common.llm import LLM, LLMReply, ScriptedLLM, ToolCall, live_mode, tool_result_message


# --------------------------------------------------------------------------- data model
@dataclass(frozen=True)
class Step:
    """One tool call made by the agent (the 'action' part of a ReAct step)."""
    tool: str
    args: tuple[tuple[str, Any], ...] = ()

    @staticmethod
    def of(tool: str, **args: Any) -> "Step":
        return Step(tool, tuple(sorted(args.items())))

    @property
    def arg_dict(self) -> dict[str, Any]:
        return dict(self.args)


@dataclass
class Trajectory:
    steps: list[Step]
    final_answer: str


@dataclass
class TrajectoryReport:
    final_answer_score: float          # 1.0 / 0.0
    precision: float                   # matched calls / predicted calls
    recall: float                      # matched calls / gold calls
    f1: float
    order_score: float                 # LCS(pred tool names, gold tool names) / len(gold)
    redundant_steps: int               # identical (tool, args) repeats
    passed: bool
    reasons: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- helpers (given)
def _norm_value(v: Any) -> Any:
    """Normalise one argument value: numbers compare as floats, strings case/space-insensitive."""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    if isinstance(v, str):
        s = v.strip().lower()
        try:
            return round(float(s), 6)
        except ValueError:
            return re.sub(r"\s+", " ", s)
    return v


def args_match(pred: Step, gold: Step, keys: set[str] | None = None) -> bool:
    """Same tool and same (normalised) values on the gold step's argument keys.

    Extra optional args in the prediction are tolerated; missing or different gold args are not.
    `keys` restricts the comparison (e.g. ignore a free-text `reason` argument).
    """
    if pred.tool != gold.tool:
        return False
    p, g = pred.arg_dict, gold.arg_dict
    check = keys if keys is not None else set(g)
    return all(k in p and _norm_value(p[k]) == _norm_value(g[k]) for k in check if k in g)


# --------------------------------------------------------------------------- TODO 1
_ARTICLES = re.compile(r"\b(a|an|the)\b")


def normalize_answer(s: str) -> str:
    """SQuAD/GAIA-style normalisation: lowercase, drop punctuation (keep decimal points and
    minus signs inside numbers), drop articles, collapse whitespace, drop thousands separators."""
    s = s.lower()
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)                 # 1,234 -> 1234
    keep = {".", "-"}
    s = "".join(ch if (ch not in string.punctuation or ch in keep) else " " for ch in s)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)                  # '.' only survives inside numbers
    s = _ARTICLES.sub(" ", s)
    return " ".join(s.split())


def final_answer_match(pred: str, gold: str) -> float:
    """1.0 if the normalised answers are equal, else 0.0 (exact match — the GAIA convention)."""
    return 1.0 if normalize_answer(pred) == normalize_answer(gold) else 0.0


# --------------------------------------------------------------------------- TODO 2
def tool_call_prf(pred: list[Step], gold: list[Step], *, match_args: bool = True
                  ) -> tuple[float, float, float]:
    """Multiset precision/recall/F1 of tool calls, order-insensitive.

    Each gold call can be matched by at most one predicted call (so a duplicated call is a
    false positive, not a second true positive). With match_args=False only tool names count.
    Conventions: both empty -> (1, 1, 1) (the agent correctly used no tools); exactly one
    empty -> (0, 0, 0).
    """
    if not pred and not gold:
        return 1.0, 1.0, 1.0
    if not pred or not gold:
        return 0.0, 0.0, 0.0
    unmatched = list(gold)
    tp = 0
    for p in pred:
        for i, g in enumerate(unmatched):
            ok = args_match(p, g) if match_args else p.tool == g.tool
            if ok:
                tp += 1
                del unmatched[i]
                break
    precision = tp / len(pred)
    recall = tp / len(gold)
    f1 = 0.0 if tp == 0 else 2 * precision * recall / (precision + recall)
    return precision, recall, f1


# --------------------------------------------------------------------------- TODO 3
def order_score(pred: list[Step], gold: list[Step]) -> float:
    """Longest common subsequence of tool names divided by gold length.

    1.0 means every gold call appears in the prediction in the gold order (extra calls in
    between are allowed — they are penalised by precision/redundancy instead).
    """
    if not gold:
        return 1.0
    a = [s.tool for s in pred]
    b = [s.tool for s in gold]
    # classic O(len(a)*len(b)) DP
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            dp[i][j] = dp[i - 1][j - 1] + 1 if a[i - 1] == b[j - 1] else max(dp[i - 1][j], dp[i][j - 1])
    return dp[len(a)][len(b)] / len(b)


# --------------------------------------------------------------------------- TODO 4
def redundant_steps(pred: list[Step]) -> int:
    """Number of calls that exactly repeat an earlier (tool, normalised args) call."""
    seen: Counter = Counter()
    for s in pred:
        key = (s.tool, tuple((k, _norm_value(v)) for k, v in s.args))
        seen[key] += 1
    return sum(c - 1 for c in seen.values())


# --------------------------------------------------------------------------- TODO 5
def evaluate_trajectory(pred: Trajectory, gold: Trajectory, *, min_recall: float = 1.0,
                        min_precision: float = 0.5, require_order: bool = True,
                        max_redundant: int = 0) -> TrajectoryReport:
    """Combine outcome and process metrics into one report with human-readable reasons.

    Passing requires: correct final answer AND recall >= min_recall AND precision >=
    min_precision AND (order_score == 1 if require_order) AND redundant <= max_redundant.
    The order reason is only added when every gold tool name is present (otherwise the
    problem is a missing call, already reported), but order_score still counts toward `passed`.
    """
    fa = final_answer_match(pred.final_answer, gold.final_answer)
    p, r, f1 = tool_call_prf(pred.steps, gold.steps)
    order = order_score(pred.steps, gold.steps)
    red = redundant_steps(pred.steps)
    reasons: list[str] = []
    if fa < 1.0:
        reasons.append("wrong final answer")
    if r < min_recall:
        reasons.append(f"missing required tool calls (recall {r:.2f})")
    if p < min_precision:
        reasons.append(f"too many unnecessary/incorrect calls (precision {p:.2f})")
    names_present = tool_call_prf(pred.steps, gold.steps, match_args=False)[1] == 1.0
    if require_order and order < 1.0 and names_present:   # missing calls already reported above
        reasons.append(f"required calls out of order (order {order:.2f})")
    if red > max_redundant:
        reasons.append(f"{red} redundant repeated call(s)")
    passed = not reasons and (not require_order or order == 1.0)
    return TrajectoryReport(fa, p, r, f1, order, red, passed=passed, reasons=reasons)


# --------------------------------------------------------------------------- tiny agent (given)
ToolFn = Callable[..., Any]


def run_agent(llm: LLM, question: str, tools: dict[str, ToolFn], tool_schemas: list[dict],
              *, max_steps: int = 6) -> Trajectory:
    """Minimal tool-calling loop that RECORDS its trajectory (what `nat eval` calls
    intermediate steps). Stops on a text answer or at max_steps."""
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "Use the tools. Answer with just the final value."},
        {"role": "user", "content": question}]
    steps: list[Step] = []
    for _ in range(max_steps):
        reply: LLMReply = llm.chat(messages, tools=tool_schemas)
        if not reply.tool_calls:
            return Trajectory(steps, reply.content or "")
        messages.append(reply.to_message())
        for call in reply.tool_calls:
            steps.append(Step.of(call.name, **call.arguments))
            fn = tools.get(call.name)
            result = fn(**call.arguments) if fn else {"error": f"unknown tool {call.name}"}
            messages.append(tool_result_message(call, result))
    return Trajectory(steps, "")


# --------------------------------------------------------------------------- demo fixtures
INVOICES = {"INV-7": {"amount": 120.0, "currency": "USD"}}
RATES = {("USD", "EUR"): 0.9}


def lookup_invoice(invoice_id: str) -> dict:
    return INVOICES.get(invoice_id.upper(), {"error": "not found"})


def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    return {"amount": round(amount * RATES[(from_currency.upper(), to_currency.upper())], 2)}


TOOLS: dict[str, ToolFn] = {"lookup_invoice": lookup_invoice, "convert_currency": convert_currency}
TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "lookup_invoice", "description": "Get amount and currency of an invoice by id.",
        "parameters": {"type": "object", "properties": {"invoice_id": {"type": "string"}},
                       "required": ["invoice_id"]}}},
    {"type": "function", "function": {
        "name": "convert_currency", "description": "Convert an amount between ISO currencies "
        "using today's rate. Always use this; never guess a rate.",
        "parameters": {"type": "object", "properties": {
            "amount": {"type": "number"}, "from_currency": {"type": "string"},
            "to_currency": {"type": "string"}}, "required": ["amount", "from_currency", "to_currency"]}}},
]
QUESTION = "What is the total of invoice INV-7 in EUR?"
GOLD = Trajectory([Step.of("lookup_invoice", invoice_id="INV-7"),
                   Step.of("convert_currency", amount=120, from_currency="USD", to_currency="EUR")],
                  final_answer="108")


def _tc(name: str, i: int, **args: Any) -> LLMReply:
    return LLMReply(tool_calls=[ToolCall(name, args, id=f"call_{i}")])


def demo_agents() -> dict[str, ScriptedLLM]:
    """Three scripted 'agents' that all end with a plausible answer."""
    good = ScriptedLLM([_tc("lookup_invoice", 0, invoice_id="INV-7"),
                        _tc("convert_currency", 1, amount=120, from_currency="USD", to_currency="EUR"),
                        "108"])
    # Right answer, wrong process: skipped the rate tool and "knew" the rate (hallucination risk).
    lucky = ScriptedLLM([_tc("lookup_invoice", 0, invoice_id="INV-7"), "108"])
    # Right answer, wasteful process: looked the invoice up twice.
    loopy = ScriptedLLM([_tc("lookup_invoice", 0, invoice_id="INV-7"),
                         _tc("lookup_invoice", 1, invoice_id="inv-7"),
                         _tc("convert_currency", 2, amount=120, from_currency="usd", to_currency="eur"),
                         "108."])
    return {"good": good, "lucky_guess": lucky, "loopy": loopy}


def _print_report(name: str, t: Trajectory, rep: TrajectoryReport) -> None:
    print(f"\n[{name}] steps={[s.tool for s in t.steps]} answer={t.final_answer!r}")
    print(f"  final={rep.final_answer_score:.0f} P={rep.precision:.2f} R={rep.recall:.2f} "
          f"F1={rep.f1:.2f} order={rep.order_score:.2f} redundant={rep.redundant_steps} "
          f"-> {'PASS' if rep.passed else 'FAIL'} {rep.reasons}")


if __name__ == "__main__":
    print("Final-answer accuracy says all three agents are perfect. Trajectory eval disagrees:")
    for name, llm in demo_agents().items():
        traj = run_agent(llm, QUESTION, TOOLS, TOOL_SCHEMAS)
        _print_report(name, traj, evaluate_trajectory(traj, GOLD))

    if live_mode():
        from labs_common.llm import get_llm
        traj = run_agent(get_llm(), QUESTION, TOOLS, TOOL_SCHEMAS)
        _print_report("live NIM", traj, evaluate_trajectory(traj, GOLD))
        print(json.dumps([{"tool": s.tool, "args": s.arg_dict} for s in traj.steps], indent=2))
