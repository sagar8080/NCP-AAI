"""Lab 1 · A bounded ReAct loop (STARTER — fill in the TODOs; see README Steps).

A ReAct agent alternates Thought -> Action -> Observation until the model answers
without calling a tool. Left unbounded, that loop is the #1 source of runaway cost
in production agents. This implementation adds four guards:

1. max_steps        - hard cap on LLM calls (like `max_tool_calls` / `max_iterations`
                      in NeMo Agent Toolkit's react_agent / tool_calling_agent).
2. max_tokens       - cumulative token budget across the whole run.
3. loop detection   - the same tool with the same (canonicalised) arguments repeated
                      more than `max_repeat` times means the agent is stuck.
4. errors-as-observations - a failing or unknown tool does not crash the run; the
                      error text becomes the Observation so the model can recover.

Offline demo:  python solution.py
Live demo:     NVIDIA_API_KEY=nvapi-... python solution.py
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from labs_common.llm import LLM, LLMReply, ScriptedLLM, ToolCall, live_mode, tool_result_message

ToolFn = Callable[..., Any]

SYSTEM_PROMPT = (
    "You are a careful assistant. Think step by step. Use a tool when you need facts "
    "or arithmetic; when you know the answer, reply with the final answer and no tool call."
)


# --------------------------------------------------------------------------- data types
@dataclass
class Budget:
    max_steps: int = 8          # max LLM calls in one run
    max_tokens: int = 20_000    # prompt + completion tokens summed over the run
    max_repeat: int = 2         # identical (tool, args) calls allowed before we call it a loop


@dataclass
class Step:
    thought: str | None
    action: str
    args: dict[str, Any]
    observation: str


@dataclass
class RunResult:
    answer: str | None
    stop_reason: str            # final_answer | max_steps | budget | loop_detected
    steps: list[Step] = field(default_factory=list)
    llm_calls: int = 0
    tokens: int = 0


# --------------------------------------------------------------------------- TODO 1
def execute_tool(registry: dict[str, ToolFn], call: ToolCall) -> str:
    """Run one tool call and ALWAYS return a string observation.

    Unknown tool  -> "ERROR: unknown tool '<name>'. Available: a, b"
    Tool raises   -> "ERROR: <ExceptionType>: <message>"
    Success       -> str(result) (JSON-encode dicts/lists so the model sees valid JSON)
    """
    # TODO 1: look up the tool; unknown -> error string listing available tools (sorted);
    #         call it with **call.arguments; any exception -> "ERROR: <Type>: <msg>";
    #         dict/list results -> json.dumps, everything else -> str().
    raise NotImplementedError("TODO 1: execute_tool")


# --------------------------------------------------------------------------- TODO 2
class LoopDetector:
    """Flags an agent that keeps issuing the same action.

    Arguments are canonicalised (sorted keys) so {"a":1,"b":2} == {"b":2,"a":1}.
    record() returns True once a (name, args) pair has been seen MORE than max_repeat times.
    """

    def __init__(self, max_repeat: int):
        self.max_repeat = max_repeat
        self.counts: dict[str, int] = {}

    @staticmethod
    def key(name: str, args: dict[str, Any]) -> str:
        return name + ":" + json.dumps(args, sort_keys=True, separators=(",", ":"))

    def record(self, name: str, args: dict[str, Any]) -> bool:
        # TODO 2: count occurrences of self.key(name, args); return True when count > max_repeat.
        raise NotImplementedError("TODO 2: LoopDetector.record")


# --------------------------------------------------------------------------- TODO 3
def run_react(llm: LLM, question: str, registry: dict[str, ToolFn],
              tool_schemas: list[dict], budget: Budget | None = None) -> RunResult:
    """The bounded ReAct loop.

    Each iteration:
      1. stop with 'max_steps' if llm_calls == budget.max_steps (checked BEFORE calling)
      2. call the model with the full history + tool schemas; add usage to tokens
      3. no tool calls -> final answer ('final_answer')
      4. otherwise, for every tool call: loop-check ('loop_detected'), execute, append
         the assistant message once and one tool message per call (matching tool_call_id)
      5. after the observations, stop with 'budget' if tokens >= budget.max_tokens
    """
    budget = budget or Budget()
    # TODO 3: build [system, user] messages, a LoopDetector and a RunResult, then loop:
    #   max_steps check -> llm.chat(messages, tools=tool_schemas) -> count calls + tokens
    #   -> final answer? -> append reply.to_message() -> per call: loop check, execute_tool,
    #   append tool_result_message(call, obs), record a Step -> budget check.
    raise NotImplementedError("TODO 3: run_react")


# --------------------------------------------------------------------------- demo tools
def calculator(expression: str) -> str:
    """Tiny safe arithmetic: digits, + - * / ( ) . and spaces only."""
    if not set(expression) <= set("0123456789+-*/(). "):
        raise ValueError("only arithmetic is allowed")
    return str(eval(expression, {"__builtins__": {}}, {}))  # noqa: S307 - input is whitelisted


_FACTS = {"eiffel tower height": "The Eiffel Tower is about 330 m tall.",
          "burj khalifa height": "The Burj Khalifa is about 828 m tall."}


def lookup(query: str) -> str:
    return _FACTS.get(query.lower().strip(), "no result")


REGISTRY: dict[str, ToolFn] = {"calculator": calculator, "lookup": lookup}
TOOL_SCHEMAS: list[dict] = [
    {"type": "function", "function": {
        "name": "calculator", "description": "Evaluate an arithmetic expression, e.g. '828/330'.",
        "parameters": {"type": "object", "properties": {"expression": {"type": "string"}},
                       "required": ["expression"], "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "lookup", "description": "Look up a short encyclopedic fact, e.g. 'eiffel tower height'.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                       "required": ["query"], "additionalProperties": False}}},
]


def _demo_llm() -> ScriptedLLM:
    return ScriptedLLM([
        LLMReply("I need both heights.", [ToolCall("lookup", {"query": "burj khalifa height"}, "c1")]),
        LLMReply("Now the Eiffel Tower.", [ToolCall("lookup", {"query": "eiffel tower height"}, "c2")]),
        LLMReply("Divide.", [ToolCall("calculator", {"expression": "828/330"}, "c3")]),
        "The Burj Khalifa is about 2.5 times as tall as the Eiffel Tower.",
    ])


if __name__ == "__main__":
    q = "How many times taller is the Burj Khalifa than the Eiffel Tower?"
    if live_mode():
        from labs_common.llm import get_llm
        llm: LLM = get_llm()
        print("LIVE mode:", getattr(llm, "model", "?"))
    else:
        llm = _demo_llm()
        print("OFFLINE mode (ScriptedLLM)")
    res = run_react(llm, q, REGISTRY, TOOL_SCHEMAS, Budget(max_steps=6))
    for i, s in enumerate(res.steps, 1):
        print(f"[{i}] thought={s.thought!r}\n    action={s.action}({s.args})\n    obs={s.observation}")
    print(f"answer={res.answer!r}\nstop={res.stop_reason} llm_calls={res.llm_calls} tokens={res.tokens}")

    # Show the guard firing: a model that keeps asking the same thing.
    stuck = ScriptedLLM([LLMReply("Search again.", [ToolCall("lookup", {"query": "moon height"})])], loop=True)
    res2 = run_react(stuck, "How tall is the moon?", REGISTRY, TOOL_SCHEMAS, Budget(max_steps=10, max_repeat=2))
    print(f"stuck agent -> stop={res2.stop_reason} after {res2.llm_calls} LLM calls")
