"""Lab 2 · ReWOO (planner -> worker -> solver) vs ReAct (reference solution).

ReWOO ("Reasoning WithOut Observation", Xu et al. 2023) plans ALL tool calls up front,
using placeholders (#E1, #E2 ...) for results it has not seen yet:

    Plan: find the population of Paris.        #E1 = lookup[population of Paris]
    Plan: find the population of Berlin.       #E2 = lookup[population of Berlin]
    Plan: add them.                            #E3 = calculator[#E1 + #E2]

A worker (no LLM) executes the steps, substituting evidence into later inputs;
a solver LLM call writes the answer from the plan + evidence. That is exactly
2 LLM calls however many tools run, versus N+1 for ReAct. The price: the plan cannot
react to what the tools return (no observation-conditioned replanning).

Because dependencies are explicit, independent steps can run in the same "wave"
(E1 and E2 above), which is the LLMCompiler / DAG-executor idea.

Offline demo:  python solution.py
Live demo:     NVIDIA_API_KEY=nvapi-... python solution.py
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from labs_common.llm import LLM, LLMReply, ScriptedLLM, ToolCall, live_mode, tool_result_message

ToolFn = Callable[[str], str]

PLANNER_PROMPT = """For the task below, make a plan that solves it step by step.
For each step write one line:  Plan: <what and why>  #E<n> = <tool>[<input>]
Inputs may reference earlier evidence as #E<k>. Do not answer the task yet.
Tools:
{tools}
Task: {task}"""

SOLVER_PROMPT = """Solve the task using the plan and the evidence gathered for each step.
{plan_with_evidence}
Task: {task}
Answer concisely."""

STEP_RE = re.compile(r"Plan:\s*(?P<desc>.*?)\s*#(?P<id>E\d+)\s*=\s*(?P<tool>\w+)\s*\[(?P<arg>.*)\]\s*$")
REF_RE = re.compile(r"#(E\d+)")


@dataclass
class PlanStep:
    id: str            # "E1"
    tool: str          # "lookup"
    arg: str           # may contain "#E1"
    description: str


@dataclass
class RewooResult:
    answer: str | None
    plan: list[PlanStep]
    evidence: dict[str, str]
    waves: list[list[str]]
    llm_calls: int
    tool_calls: list[tuple[str, str]] = field(default_factory=list)   # (tool, resolved arg)


# --------------------------------------------------------------------------- TODO 1
def parse_plan(text: str) -> list[PlanStep]:
    """Parse planner output. Every line matching STEP_RE becomes a PlanStep, in order.
    Lines that do not match (preamble, blank lines) are ignored. Raise ValueError if no step
    parses or an id is defined twice."""
    steps: list[PlanStep] = []
    seen: set[str] = set()
    for line in text.splitlines():
        m = STEP_RE.search(line.strip())
        if not m:
            continue
        if m["id"] in seen:
            raise ValueError(f"duplicate evidence id {m['id']}")
        seen.add(m["id"])
        steps.append(PlanStep(m["id"], m["tool"], m["arg"].strip(), m["desc"].strip()))
    if not steps:
        raise ValueError("planner produced no parseable steps")
    return steps


def dependencies(step: PlanStep) -> set[str]:
    return set(REF_RE.findall(step.arg))


# --------------------------------------------------------------------------- TODO 2
def execution_waves(steps: list[PlanStep]) -> list[list[str]]:
    """Group steps into waves: a step runs in the first wave after all its dependencies.
    Keeps plan order within a wave. Raise ValueError when a step references an id that is
    not defined EARLIER in the plan (unknown id, forward reference, or self-reference)."""
    level: dict[str, int] = {}
    for s in steps:
        deps = dependencies(s)
        unknown = [d for d in deps if d not in level]
        if unknown:
            raise ValueError(f"{s.id} references undefined or later evidence: {sorted(unknown)}")
        level[s.id] = 1 + max((level[d] for d in deps), default=-1)
    waves: list[list[str]] = [[] for _ in range(max(level.values()) + 1)]
    for s in steps:
        waves[level[s.id]].append(s.id)
    return waves


# --------------------------------------------------------------------------- TODO 3
def run_worker(steps: list[PlanStep], tools: dict[str, ToolFn],
               log: list[tuple[str, str]] | None = None) -> dict[str, str]:
    """Execute the plan wave by wave (no LLM). Substitute every #Ek in a step's arg with the
    evidence text before calling the tool. Tool errors (unknown tool or exception) are
    stored as the evidence string 'ERROR: ...' and execution continues. Append (tool, arg)
    to `log` for every call."""
    by_id = {s.id: s for s in steps}
    evidence: dict[str, str] = {}
    for wave in execution_waves(steps):
        for sid in wave:                  # a real executor would run a wave concurrently
            s = by_id[sid]
            arg = REF_RE.sub(lambda m: evidence[m.group(1)], s.arg)
            if log is not None:
                log.append((s.tool, arg))
            fn = tools.get(s.tool)
            if fn is None:
                evidence[sid] = f"ERROR: unknown tool '{s.tool}'"
                continue
            try:
                evidence[sid] = str(fn(arg))
            except Exception as e:  # noqa: BLE001
                evidence[sid] = f"ERROR: {type(e).__name__}: {e}"
    return evidence


# --------------------------------------------------------------------------- TODO 4
def rewoo(llm: LLM, task: str, tools: dict[str, ToolFn], tool_descriptions: dict[str, str]) -> RewooResult:
    """Planner call -> parse -> worker -> solver call. Exactly two LLM calls.
    The solver prompt lists every step as 'Plan: <desc>\\n#Ek = <tool>[<arg>] -> <evidence>'."""
    tools_txt = "\n".join(f"- {n}: {d}" for n, d in tool_descriptions.items())
    plan_reply = llm.chat([{"role": "user", "content": PLANNER_PROMPT.format(tools=tools_txt, task=task)}])
    plan = parse_plan(plan_reply.content or "")
    waves = execution_waves(plan)
    log: list[tuple[str, str]] = []
    evidence = run_worker(plan, tools, log)
    pwe = "\n".join(f"Plan: {s.description}\n#{s.id} = {s.tool}[{s.arg}] -> {evidence[s.id]}" for s in plan)
    answer = llm.chat([{"role": "user", "content": SOLVER_PROMPT.format(plan_with_evidence=pwe, task=task)}])
    return RewooResult(answer.content, plan, evidence, waves, llm_calls=2, tool_calls=log)


# --------------------------------------------------------------------------- baseline (given)
def react_baseline(llm: LLM, task: str, tools: dict[str, ToolFn], tool_schemas: list[dict],
                   max_steps: int = 10) -> tuple[str | None, int]:
    """Minimal ReAct for comparison: one LLM call per tool step plus one to answer."""
    messages = [{"role": "user", "content": task}]
    for calls in range(1, max_steps + 1):
        reply = llm.chat(messages, tools=tool_schemas)
        if not reply.tool_calls:
            return reply.content, calls
        messages.append(reply.to_message())
        for c in reply.tool_calls:
            fn = tools.get(c.name)
            obs = fn(next(iter(c.arguments.values()), "")) if fn else f"ERROR: unknown tool {c.name}"
            messages.append(tool_result_message(c, obs))
    return None, max_steps


# --------------------------------------------------------------------------- demo
POP = {"population of paris": "2100000", "population of berlin": "3800000", "population of rome": "2800000"}
TOOLS: dict[str, ToolFn] = {
    "lookup": lambda q: POP.get(q.lower().strip(), "no result"),
    "calculator": lambda e: str(eval(e, {"__builtins__": {}}, {})),  # noqa: S307 - demo only
}
TOOL_DESCRIPTIONS = {"lookup": "look up a fact, input is a short query",
                     "calculator": "evaluate arithmetic, input is an expression"}
TOOL_SCHEMAS = [{"type": "function", "function": {"name": n, "description": d, "parameters": {
    "type": "object", "properties": {"input": {"type": "string"}}, "required": ["input"]}}}
    for n, d in TOOL_DESCRIPTIONS.items()]

DEMO_PLAN = """Plan: Find the population of Paris. #E1 = lookup[population of Paris]
Plan: Find the population of Berlin. #E2 = lookup[population of Berlin]
Plan: Find the population of Rome. #E3 = lookup[population of Rome]
Plan: Add the three. #E4 = calculator[#E1 + #E2 + #E3]"""

if __name__ == "__main__":
    task = "What is the combined population of Paris, Berlin and Rome?"
    if live_mode():
        from labs_common.llm import get_llm
        llm_a: LLM = get_llm()
        llm_b: LLM = get_llm()
        print("LIVE mode")
    else:
        print("OFFLINE mode (ScriptedLLM)")
        llm_a = ScriptedLLM([DEMO_PLAN, "About 8.7 million people."])
        llm_b = ScriptedLLM([
            LLMReply(None, [ToolCall("lookup", {"input": "population of Paris"}, "a")]),
            LLMReply(None, [ToolCall("lookup", {"input": "population of Berlin"}, "b")]),
            LLMReply(None, [ToolCall("lookup", {"input": "population of Rome"}, "c")]),
            LLMReply(None, [ToolCall("calculator", {"input": "2100000+3800000+2800000"}, "d")]),
            "About 8.7 million people.",
        ])
    r = rewoo(llm_a, task, TOOLS, TOOL_DESCRIPTIONS)
    print("ReWOO plan waves:", r.waves)
    for s in r.plan:
        print(f"  #{s.id} {s.tool}[{s.arg}] -> {r.evidence[s.id]}")
    print(f"ReWOO answer: {r.answer!r}  (LLM calls: {r.llm_calls}, tool calls: {len(r.tool_calls)})")
    ans, n = react_baseline(llm_b, task, TOOLS, TOOL_SCHEMAS)
    print(f"ReAct answer: {ans!r}  (LLM calls: {n})")
