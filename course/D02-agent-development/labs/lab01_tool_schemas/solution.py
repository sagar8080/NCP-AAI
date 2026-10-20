"""Lab 1 (solution): JSON-schema tools, argument validation, hallucinated-tool detection,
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
    return {"type": "function",
            "function": {"name": tool.name, "description": tool.description,
                         "parameters": tool.parameters}}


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
    where = path or "<root>"
    errors: list[str] = []
    if "type" in schema and not _type_ok(value, schema["type"]):
        return [f"{where}: expected {schema['type']}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{where}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{where}: {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{where}: {value} > maximum {schema['maximum']}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{where}: shorter than minLength {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{where}: longer than maxLength {schema['maxLength']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in value:
                errors.append(f"{path + '.' if path else ''}{req}: required field missing")
        if schema.get("additionalProperties") is False:
            for extra in sorted(set(value) - set(props)):
                errors.append(f"{path + '.' if path else ''}{extra}: unexpected argument "
                              f"(allowed: {sorted(props)})")
        for key, sub in props.items():
            if key in value:
                errors += validate_args(sub, value[key], f"{path + '.' if path else ''}{key}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += validate_args(schema["items"], item, f"{where}[{i}]")
    return errors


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
        tool = self.tools.get(call.name)
        if tool is None:
            near = difflib.get_close_matches(call.name, list(self.tools), n=1, cutoff=0.5)
            hint = f" Did you mean '{near[0]}'?" if near else ""
            return CallCheck(ok=False, hallucinated_tool=True, suggestion=near[0] if near else None,
                             errors=[f"Unknown tool '{call.name}'.{hint} "
                                     f"Available tools: {sorted(self.tools)}"])
        if not isinstance(call.arguments, dict):
            return CallCheck(ok=False, errors=["arguments must be a JSON object"])
        errors = validate_args(tool.parameters, call.arguments)
        return CallCheck(ok=not errors, errors=errors)


# --------------------------------------------------------------------------- execution
def execute_parallel(registry: ToolRegistry, calls: list[ToolCall],
                     max_workers: int = 8) -> list[dict[str, Any]]:
    """Step 4: run calls concurrently; return ONE tool message per call, in EMISSION order.

    * invalid / hallucinated calls are not executed: they get an error payload
    * an exception inside a tool becomes an error payload (never aborts the batch)
    * if the tool has a result_schema, a non-conforming result becomes an error payload
    Payload shape: {"ok": true, "result": ...} or {"ok": false, "error": "..."}
    """
    def run(call: ToolCall) -> tuple[str, dict[str, Any]]:
        check = registry.check_call(call)
        if not check.ok:
            return call.id, {"ok": False, "error": "; ".join(check.errors)}
        tool = registry.tools[call.name]
        try:
            result = tool.fn(**call.arguments)
        except Exception as e:  # noqa: BLE001 - errors are observations for the model
            return call.id, {"ok": False, "error": f"{type(e).__name__}: {e}"}
        if tool.result_schema is not None:
            problems = validate_args(tool.result_schema, result)
            if problems:
                return call.id, {"ok": False,
                                 "error": "tool returned an invalid result: " + "; ".join(problems)}
        return call.id, {"ok": True, "result": result}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        by_id = dict(pool.map(run, calls))
    return [tool_result_message(c, by_id[c.id]) for c in calls]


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
    messages: list[dict[str, Any]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user_msg})
    invalid_total, consecutive_invalid = 0, 0
    for step in range(1, max_steps + 1):
        final_turn = step == max_steps
        reply: LLMReply = llm.chat(messages, tools=registry.specs(),
                                   tool_choice="none" if final_turn else "auto")
        messages.append(reply.to_message())
        if not reply.tool_calls:
            return LoopResult(reply.content, step, invalid_total, messages, "answered")
        bad = [c for c in reply.tool_calls if not registry.check_call(c).ok]
        invalid_total += len(bad)
        consecutive_invalid = consecutive_invalid + 1 if len(bad) == len(reply.tool_calls) else 0
        messages += execute_parallel(registry, reply.tool_calls)
        if consecutive_invalid >= max_consecutive_invalid:
            return LoopResult(None, step, invalid_total, messages, "too_many_invalid_calls")
    return LoopResult(None, max_steps, invalid_total, messages, "max_steps")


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
