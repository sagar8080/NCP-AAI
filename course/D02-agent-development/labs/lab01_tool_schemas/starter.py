"""Lab 1 (starter): JSON-schema tools, argument validation, hallucinated-tool detection,
parallel tool execution with tool-call IDs, and a validating agent loop.

Run the demo:  cd course/D02-agent-development/labs/lab01_tool_schemas && python solution.py
"""
from __future__ import annotations

import difflib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, get_llm, live_mode, tool_result_message

_JSON_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,), "integer": (int,), "number": (int, float),
    "boolean": (bool,), "object": (dict,), "array": (list,), "null": (type(None),),
}


# --------------------------------------------------------------------------- tool model
@dataclass
class Tool:
    """A tool the runtime can execute. `parameters` is a JSON Schema (type=object)."""
    name: str
    description: str
    parameters: dict[str, Any]
    fn: Callable[..., Any]
    side_effect: str = "read"                       # read | write | destructive
    result_schema: dict[str, Any] | None = None     # optional: validate what the tool returns


def to_openai_tool(tool: Tool) -> dict[str, Any]:
    """Step 1: tool definition in OpenAI/NIM `tools=[...]` format.

    Runtime-only metadata (fn, side_effect, result_schema) must NOT leak to the model API.
    """
    # TODO 1: return {"type": "function", "function": {name, description, parameters}}
    raise NotImplementedError('TODO 1: return {"type": "function", "function": {name, description, parameters}}')


# --------------------------------------------------------------------------- validation
def _type_ok(value: Any, expected: str | list[str]) -> bool:
    names = expected if isinstance(expected, list) else [expected]
    for n in names:
        py = _JSON_TYPES.get(n)
        if py is None:
            continue
        # bool is a subclass of int in Python; JSON does not treat true as a number
        if isinstance(value, bool) and n in ("integer", "number"):
            continue
        if isinstance(value, py):
            return True
    return False


def validate_args(schema: dict[str, Any], value: Any, path: str = "") -> list[str]:
    """Step 2: validate `value` against a JSON-Schema subset; return human-readable errors.

    Supported keywords: type, enum, required, properties, additionalProperties (False),
    items, minimum, maximum, minLength, maxLength. Error strings start with the field path
    (e.g. "include[1]: ...", or "<root>: ..." for the top level) so the model can repair.
    """
    # TODO 2: implement the JSON-Schema subset validator (type, enum, required, additionalProperties, items, bounds)
    raise NotImplementedError('TODO 2: implement the JSON-Schema subset validator (type, enum, required, additionalProperties, items, bounds)')


# --------------------------------------------------------------------------- registry
@dataclass
class CallCheck:
    ok: bool
    errors: list[str] = field(default_factory=list)
    hallucinated_tool: bool = False
    suggestion: str | None = None


class ToolRegistry:
    """Allow-list of executable tools. Dispatch happens ONLY through this registry."""

    def __init__(self, tools: list[Tool]):
        self.tools: dict[str, Tool] = {t.name: t for t in tools}

    def specs(self) -> list[dict[str, Any]]:
        return [to_openai_tool(t) for t in self.tools.values()]

    def check_call(self, call: ToolCall) -> CallCheck:
        """Step 3: detect hallucinated tools (with a closest-match suggestion) and invalid args."""
        # TODO 3: detect unknown (hallucinated) tools with a difflib suggestion, then validate arguments
        raise NotImplementedError('TODO 3: detect unknown (hallucinated) tools with a difflib suggestion, then validate arguments')


# --------------------------------------------------------------------------- execution
def execute_parallel(registry: ToolRegistry, calls: list[ToolCall],
                     max_workers: int = 8) -> list[dict[str, Any]]:
    """Step 4: run calls concurrently; return ONE tool message per call, in EMISSION order.

    * invalid / hallucinated calls are not executed: they get an error payload
    * an exception inside a tool becomes an error payload (never aborts the batch)
    * if the tool has a result_schema, a non-conforming result becomes an error payload
    Payload shape: {"ok": true, "result": ...} or {"ok": false, "error": "..."}
    """
    # TODO 4: execute calls concurrently and return one tool message per call in emission order (errors as payloads)
    raise NotImplementedError('TODO 4: execute calls concurrently and return one tool message per call in emission order (errors as payloads)')


@dataclass
class LoopResult:
    answer: str | None
    steps: int
    invalid_calls: int
    messages: list[dict[str, Any]]
    stopped_reason: str


def run_agent(llm: Any, registry: ToolRegistry, user_msg: str, *, system: str = "",
              max_steps: int = 6, max_consecutive_invalid: int = 2) -> LoopResult:
    """Step 5: tool-calling loop that validates every call before executing it.

    * step budget: at most `max_steps` LLM calls; the LAST allowed call uses tool_choice="none"
    * every tool call gets a tool message (errors included) before the next LLM call
    * stop with reason "too_many_invalid_calls" after `max_consecutive_invalid` consecutive
      LLM turns in which every call was invalid
    """
    # TODO 5: validating tool-calling loop with step budget, tool_choice=none on the last step, invalid-call stop
    raise NotImplementedError('TODO 5: validating tool-calling loop with step budget, tool_choice=none on the last step, invalid-call stop')


# --------------------------------------------------------------------------- demo tools
ORDERS = {"A17": {"order_id": "A17", "status": "shipped", "total_eur": 129.0},
          "A42": {"order_id": "A42", "status": "processing", "total_eur": 58.5}}


def _get_order(order_id: str, include: list[str] | None = None) -> dict[str, Any]:
    if order_id not in ORDERS:
        raise KeyError(f"order {order_id} not found")
    return ORDERS[order_id]


def _get_policy(region: str) -> dict[str, Any]:
    return {"region": region, "refund_window_days": 30 if region == "EU" else 14}


def build_registry() -> ToolRegistry:
    return ToolRegistry([
        Tool("get_order",
             "Look up ONE order by ID (format A + digits). Read-only. Not for refunds.",
             {"type": "object",
              "properties": {"order_id": {"type": "string", "minLength": 2,
                                          "description": "Order ID as written by the user, e.g. A17"},
                             "include": {"type": "array",
                                         "items": {"type": "string",
                                                   "enum": ["items", "shipping", "payments"]}}},
              "required": ["order_id"], "additionalProperties": False},
             _get_order,
             result_schema={"type": "object",
                            "properties": {"order_id": {"type": "string"},
                                           "status": {"type": "string"},
                                           "total_eur": {"type": "number"}},
                            "required": ["order_id", "status", "total_eur"]}),
        Tool("get_policy", "Return the refund policy for a region. Read-only.",
             {"type": "object",
              "properties": {"region": {"type": "string", "enum": ["EU", "US", "APAC"]}},
              "required": ["region"], "additionalProperties": False},
             _get_policy),
    ])


SYSTEM = ("You are an order-support agent. Use get_order for order numbers and get_policy for "
          "refund policy. Call independent tools in parallel. Answer in <= 3 sentences.")

if __name__ == "__main__":
    reg = build_registry()
    if live_mode():
        llm: Any = get_llm()
    else:
        llm = ScriptedLLM([
            # turn 1: a hallucinated tool + an invalid enum, issued in parallel
            LLMReply(tool_calls=[ToolCall("lookup_order", {"order_id": "A17"}, id="call_1"),
                                 ToolCall("get_policy", {"region": "Europe"}, id="call_2")]),
            # turn 2: the model repairs both calls (still in parallel)
            LLMReply(tool_calls=[ToolCall("get_order", {"order_id": "A17"}, id="call_3"),
                                 ToolCall("get_policy", {"region": "EU"}, id="call_4")]),
            "Order A17 has shipped (129 EUR). EU orders can be refunded within 30 days.",
        ])
    res = run_agent(llm, reg, "Where is order A17 and can I still return it? I'm in Germany.",
                    system=SYSTEM)
    for m in res.messages:
        body = m.get("content") or json.dumps(m.get("tool_calls"))
        print(f"{m['role']:>9} {m.get('tool_call_id', ''):>7} | {str(body)[:110]}")
    print(f"\nstopped={res.stopped_reason} steps={res.steps} invalid_calls={res.invalid_calls}")
    print("answer:", res.answer)
