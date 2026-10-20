"""Lab 4 · Tool schema design + an MCP-style tool registry (reference solution).

Tools are the agent's hands. Design decisions that matter on the exam:

* granularity  - `set_ticket_status(ticket_id, status: enum)` beats a generic
                 `update_ticket(fields: object)`: smaller blast radius, easier validation,
                 the model picks from an enum instead of inventing values.
* side effects - classify every tool: read-only, idempotent write, non-idempotent write,
                 destructive. The class drives retries, approvals and caching.
* idempotency  - a retry of a NON-idempotent write (add a comment, charge a card) must not
                 execute twice -> require an idempotency key and dedupe on it.
* confirmation - destructive tools need an explicit human/policy confirmation.

The registry mimics the Model Context Protocol server surface:
  tools/list  -> {"tools": [{name, description, inputSchema, annotations}]}
  tools/call  -> {"content": [{"type": "text", "text": ...}], "isError": bool}
Unknown tools / invalid arguments are PROTOCOL errors (JSON-RPC error, code -32602);
failures while running the tool are reported IN the result with isError=true so the
model can see them and recover. MCP annotations (readOnlyHint, destructiveHint,
idempotentHint, openWorldHint) are hints: clients must not trust them from untrusted servers.

Offline demo: python solution.py   (no LLM needed; live mode lets a real model call the tools)
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, live_mode, tool_result_message

NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
INVALID_PARAMS = -32602          # JSON-RPC "Invalid params" (MCP uses it for unknown tool too)


class SideEffect(str, Enum):
    READ_ONLY = "read_only"
    IDEMPOTENT_WRITE = "idempotent_write"          # set X to Y: repeating it changes nothing
    NON_IDEMPOTENT_WRITE = "non_idempotent_write"  # append/charge/send: repeating duplicates
    DESTRUCTIVE = "destructive"                    # delete/overwrite/irreversible


class ProtocolError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any]
    side_effect: SideEffect
    fn: Callable[..., Any]
    open_world: bool = False        # talks to external systems / the internet


# --------------------------------------------------------------------------- TODO 1
def annotations_for(side_effect: SideEffect, open_world: bool = False) -> dict[str, bool]:
    """Map our classification to MCP ToolAnnotations hints.

    read_only            -> readOnlyHint True  (destructive/idempotent hints are meaningless then,
                                                emit destructiveHint False, idempotentHint True)
    idempotent_write     -> readOnlyHint False, destructiveHint False, idempotentHint True
    non_idempotent_write -> readOnlyHint False, destructiveHint False, idempotentHint False
    destructive          -> readOnlyHint False, destructiveHint True,  idempotentHint False
    openWorldHint = open_world in every case.
    """
    table = {
        SideEffect.READ_ONLY: (True, False, True),
        SideEffect.IDEMPOTENT_WRITE: (False, False, True),
        SideEffect.NON_IDEMPOTENT_WRITE: (False, False, False),
        SideEffect.DESTRUCTIVE: (False, True, False),
    }
    ro, de, idem = table[side_effect]
    return {"readOnlyHint": ro, "destructiveHint": de, "idempotentHint": idem, "openWorldHint": open_world}


# --------------------------------------------------------------------------- TODO 2
_JSON_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,), "integer": (int,), "number": (int, float), "boolean": (bool,),
    "object": (dict,), "array": (list,),
}


def validate_args(schema: dict[str, Any], args: dict[str, Any]) -> list[str]:
    """Validate arguments against a flat JSON-Schema object. Return a list of error strings
    (empty = valid). Support: required, properties.type, enum, minimum, maxLength and
    additionalProperties False. Note bool is a subclass of int in Python: True must NOT pass
    as an integer/number."""
    errors: list[str] = []
    if not isinstance(args, dict):
        return ["arguments must be an object"]
    props: dict[str, Any] = schema.get("properties", {})
    for r in schema.get("required", []):
        if r not in args:
            errors.append(f"missing required argument '{r}'")
    if schema.get("additionalProperties") is False:
        for k in args:
            if k not in props:
                errors.append(f"unexpected argument '{k}'")
    for k, v in args.items():
        p = props.get(k)
        if p is None:
            continue
        t = p.get("type")
        if t:
            ok = isinstance(v, _JSON_TYPES[t]) and not (t in ("integer", "number") and isinstance(v, bool))
            if not ok:
                errors.append(f"'{k}' must be of type {t}")
                continue
        if "enum" in p and v not in p["enum"]:
            errors.append(f"'{k}' must be one of {p['enum']}")
        if "minimum" in p and isinstance(v, (int, float)) and v < p["minimum"]:
            errors.append(f"'{k}' must be >= {p['minimum']}")
        if "maxLength" in p and isinstance(v, str) and len(v) > p["maxLength"]:
            errors.append(f"'{k}' must be at most {p['maxLength']} characters")
    return errors


# --------------------------------------------------------------------------- registry
def _text(text: str, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}
        self._idem_cache: dict[tuple[str, str], dict[str, Any]] = {}
        self.executions: list[str] = []            # names of tools actually executed (for tests)

    def register(self, spec: ToolSpec) -> None:
        """(given) Reject bad names, empty descriptions and non-object schemas up front."""
        if not NAME_RE.match(spec.name):
            raise ValueError(f"invalid tool name {spec.name!r}")
        if not spec.description.strip():
            raise ValueError("a tool needs a description: it IS the prompt the model reads")
        if spec.input_schema.get("type") != "object":
            raise ValueError("inputSchema must be a JSON Schema object")
        if spec.name in self._tools:
            raise ValueError(f"duplicate tool {spec.name}")
        self._tools[spec.name] = spec

    # ----------------------------------------------------------------------- TODO 3
    def list_tools(self) -> dict[str, Any]:
        """MCP tools/list result: {"tools": [{"name", "description", "inputSchema", "annotations"}]}
        in registration order."""
        return {"tools": [{"name": s.name, "description": s.description, "inputSchema": s.input_schema,
                           "annotations": annotations_for(s.side_effect, s.open_world)}
                          for s in self._tools.values()]}

    # ----------------------------------------------------------------------- TODO 4
    def call_tool(self, name: str, arguments: dict[str, Any], *, idempotency_key: str | None = None,
                  confirmed: bool = False) -> dict[str, Any]:
        """MCP tools/call with policy enforcement, in this order:
        1. unknown tool          -> raise ProtocolError(INVALID_PARAMS, "Unknown tool: <name>")
        2. invalid arguments     -> raise ProtocolError(INVALID_PARAMS, "; ".join(errors))
        3. DESTRUCTIVE and not confirmed -> isError result containing "confirmation required",
                                    tool NOT executed
        4. NON_IDEMPOTENT_WRITE without idempotency_key -> isError result containing
                                    "idempotency_key required", NOT executed
        5. NON_IDEMPOTENT_WRITE with a key already seen for this tool -> return the cached
                                    result, NOT executed again
        6. execute: append name to self.executions; exception -> isError result
                                    "<Type>: <msg>"; dict/list -> JSON text; else str.
           Cache the result under (name, key) when a key was given.
        """
        spec = self._tools.get(name)
        if spec is None:
            raise ProtocolError(INVALID_PARAMS, f"Unknown tool: {name}")
        errors = validate_args(spec.input_schema, arguments)
        if errors:
            raise ProtocolError(INVALID_PARAMS, "; ".join(errors))
        if spec.side_effect is SideEffect.DESTRUCTIVE and not confirmed:
            return _text(f"{name} is destructive: confirmation required before it can run", True)
        if spec.side_effect is SideEffect.NON_IDEMPOTENT_WRITE:
            if not idempotency_key:
                return _text(f"{name} is not idempotent: idempotency_key required", True)
            cached = self._idem_cache.get((name, idempotency_key))
            if cached is not None:
                return cached
        self.executions.append(name)
        try:
            out = spec.fn(**arguments)
            result = _text(json.dumps(out) if isinstance(out, (dict, list)) else str(out))
        except Exception as e:  # noqa: BLE001 - execution errors go back to the model
            result = _text(f"{type(e).__name__}: {e}", True)
        if idempotency_key:
            self._idem_cache[(name, idempotency_key)] = result
        return result

    def to_openai_tools(self) -> list[dict[str, Any]]:
        """(given) Same tools in OpenAI function-calling format for a chat model."""
        return [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                  "parameters": t["inputSchema"]}}
                for t in self.list_tools()["tools"]]


# --------------------------------------------------------------------------- demo domain
class TicketStore:
    def __init__(self) -> None:
        self.tickets: dict[str, dict[str, Any]] = {
            "T-1": {"id": "T-1", "title": "VPN drops", "status": "open", "comments": []},
            "T-2": {"id": "T-2", "title": "Printer jam", "status": "open", "comments": []},
        }

    def get(self, ticket_id: str) -> dict[str, Any]:
        if ticket_id not in self.tickets:
            raise KeyError(f"no ticket {ticket_id}")
        return self.tickets[ticket_id]

    def set_status(self, ticket_id: str, status: str) -> dict[str, Any]:
        self.get(ticket_id)["status"] = status
        return {"id": ticket_id, "status": status}

    def add_comment(self, ticket_id: str, text: str) -> dict[str, Any]:
        t = self.get(ticket_id)
        t["comments"].append(text)
        return {"id": ticket_id, "comments": len(t["comments"])}

    def delete(self, ticket_id: str) -> str:
        self.get(ticket_id)
        del self.tickets[ticket_id]
        return f"deleted {ticket_id}"


_ID = {"type": "string", "description": "Ticket id like 'T-1'", "maxLength": 16}


def build_registry(store: TicketStore) -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(ToolSpec("get_ticket", "Read one ticket by id. Safe to call any time.",
                          {"type": "object", "properties": {"ticket_id": _ID},
                           "required": ["ticket_id"], "additionalProperties": False},
                          SideEffect.READ_ONLY, store.get))
    reg.register(ToolSpec("set_ticket_status", "Set a ticket's status. Repeating the same call has no further effect.",
                          {"type": "object", "properties": {
                              "ticket_id": _ID,
                              "status": {"type": "string", "enum": ["open", "pending", "resolved"]}},
                           "required": ["ticket_id", "status"], "additionalProperties": False},
                          SideEffect.IDEMPOTENT_WRITE, store.set_status))
    reg.register(ToolSpec("add_ticket_comment", "Append a comment to a ticket. Each call adds a new comment.",
                          {"type": "object", "properties": {
                              "ticket_id": _ID, "text": {"type": "string", "maxLength": 2000}},
                           "required": ["ticket_id", "text"], "additionalProperties": False},
                          SideEffect.NON_IDEMPOTENT_WRITE, store.add_comment))
    reg.register(ToolSpec("delete_ticket", "Permanently delete a ticket. Irreversible; requires confirmation.",
                          {"type": "object", "properties": {"ticket_id": _ID},
                           "required": ["ticket_id"], "additionalProperties": False},
                          SideEffect.DESTRUCTIVE, store.delete))
    return reg


if __name__ == "__main__":
    store = TicketStore()
    reg = build_registry(store)
    print("tools/list:")
    for t in reg.list_tools()["tools"]:
        print(f"  {t['name']:<20} {t['annotations']}")

    print("\nretrying a non-idempotent write with the same key executes once:")
    for attempt in (1, 2):
        r = reg.call_tool("add_ticket_comment", {"ticket_id": "T-1", "text": "Rebooted router"},
                          idempotency_key="req-123")
        print(f"  attempt {attempt}: {r['content'][0]['text']}")
    print("  comments stored:", store.tickets["T-1"]["comments"])

    print("\ndestructive tool without confirmation:", reg.call_tool("delete_ticket", {"ticket_id": "T-2"}))
    try:
        reg.call_tool("set_ticket_status", {"ticket_id": "T-1", "status": "closed"})
    except ProtocolError as e:
        print(f"invalid enum -> ProtocolError {e.code}: {e.message}")

    # A model driving the registry. Offline it is scripted; live it is a real NIM.
    if live_mode():
        from labs_common.llm import get_llm
        llm = get_llm()
    else:
        llm = ScriptedLLM([
            LLMReply(None, [ToolCall("get_ticket", {"ticket_id": "T-1"}, "a")]),
            LLMReply(None, [ToolCall("set_ticket_status", {"ticket_id": "T-1", "status": "resolved"}, "b")]),
            "Ticket T-1 is now resolved.",
        ])
    msgs: list[dict[str, Any]] = [{"role": "user", "content": "Mark ticket T-1 as resolved."}]
    for _ in range(5):
        reply = llm.chat(msgs, tools=reg.to_openai_tools())
        if not reply.tool_calls:
            print("\nagent:", reply.content)
            break
        msgs.append(reply.to_message())
        for c in reply.tool_calls:
            try:   # the host decides policy: here writes get a key derived from the call id, no auto-confirm
                res = reg.call_tool(c.name, c.arguments, idempotency_key=f"conv-1:{c.id}")
                text = res["content"][0]["text"] if not res["isError"] else "ERROR: " + res["content"][0]["text"]
            except ProtocolError as e:
                text = f"ERROR {e.code}: {e.message}"
            print(f"  {c.name}({c.arguments}) -> {text}")
            msgs.append(tool_result_message(c, text))
