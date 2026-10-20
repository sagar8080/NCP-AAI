"""Lab 3 (starter): structured output with schema-constrained parsing + repair, NIM guided_json,
and protocol-safe compaction of tool outputs inside the agent loop.

Run the demo:  cd course/D02-agent-development/labs/lab03_structured_output_compaction && python solution.py
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Type

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from labs_common.llm import LLMReply, ScriptedLLM, ToolCall, get_llm, live_mode, tool_result_message


# =========================================================================== Part A: structured output
class Category(str, Enum):
    billing = "billing"
    bug = "bug"
    how_to = "how_to"
    other = "other"


class TicketTriage(BaseModel):
    """The record downstream code consumes. Single source of truth for schema + validation."""
    model_config = ConfigDict(extra="forbid")
    category: Category
    priority: int = Field(ge=1, le=4, description="1 = highest")
    summary: str = Field(max_length=120)
    order_id: str | None = Field(default=None, description="Order ID if the ticket names one, else null")
    needs_human: bool


def guided_json_kwargs(model: Type[BaseModel], max_tokens: int = 400) -> dict[str, Any]:
    """Step 1: request kwargs that make a NIM enforce the model's JSON Schema during decoding.

    NIM structured generation: extra_body={"nvext": {"guided_json": <schema>}}. Keep max_tokens
    large enough for the biggest valid object, or truncation yields invalid JSON anyway.
    """
    # TODO 1: return {"extra_body": {"nvext": {"guided_json": model.model_json_schema()}}, "max_tokens": max_tokens}
    raise NotImplementedError('TODO 1: return {"extra_body": {"nvext": {"guided_json": model.model_json_schema()}}, "max_tokens": max_tokens}')


def extract_json(text: str) -> str | None:
    """Step 2: pull the first balanced top-level JSON object out of free text.

    Handles ```json fences, prose before/after, and braces inside strings.
    Returns None if no complete object exists (e.g. truncated output).
    """
    # TODO 2: scan for the first balanced {...} (respect strings and escapes); None if truncated/absent
    raise NotImplementedError('TODO 2: scan for the first balanced {...} (respect strings and escapes); None if truncated/absent')


def parse_structured(text: str | None, model: Type[BaseModel]) -> tuple[BaseModel | None, list[str]]:
    """Step 3: extract -> json.loads -> model_validate. Return (object, []) or (None, errors).

    Errors are short, field-addressed strings the model can act on, e.g.
    "priority: Input should be less than or equal to 4".
    """
    # TODO 3: extract_json -> json.loads -> model.model_validate; return (obj, []) or (None, field-level errors)
    raise NotImplementedError('TODO 3: extract_json -> json.loads -> model.model_validate; return (obj, []) or (None, field-level errors)')


@dataclass
class StructuredResult:
    value: BaseModel | None
    attempts: int
    errors: list[str] = field(default_factory=list)


def structured_call(llm: Any, messages: list[dict[str, Any]], model: Type[BaseModel], *,
                    max_repairs: int = 2, guided: bool = False) -> StructuredResult:
    """Step 4: generate -> parse/validate -> on failure append the bad reply + the exact errors
    and ask again, at most `max_repairs` times. Never loop unboundedly.

    With guided=True the request also carries guided_json kwargs (live NIM enforces the schema;
    we STILL validate, because conformance != correctness).
    """
    # TODO 4: bounded generate/validate/repair loop; send guided_json kwargs when guided=True
    raise NotImplementedError('TODO 4: bounded generate/validate/repair loop; send guided_json kwargs when guided=True')


# =========================================================================== Part B: context compaction
def estimate_tokens(messages: list[dict[str, Any]]) -> int:
    """Cheap token estimate (~4 chars/token), counting content and tool-call arguments."""
    n = 0
    for m in messages:
        n += len(m.get("content") or "")
        for tc in m.get("tool_calls") or []:
            n += len(tc["function"]["arguments"]) + len(tc["function"]["name"])
    return n // 4 + 4 * len(messages)


def truncate_middle(text: str, max_chars: int) -> str:
    """Step 5: keep head and tail, replace the middle with an explicit elision marker
    so the model KNOWS data is missing (and can ask for more)."""
    # TODO 5: keep head + tail within max_chars and insert an explicit '[truncated N chars]' marker
    raise NotImplementedError("TODO 5: keep head + tail within max_chars and insert an explicit '[truncated N chars]' marker")


def group_units(messages: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group messages into protocol units: an assistant message with tool_calls together with
    the tool messages that answer it; every other message is its own unit."""
    units: list[list[dict[str, Any]]] = []
    for m in messages:
        if m["role"] == "tool" and units and units[-1][0]["role"] == "assistant" \
                and units[-1][0].get("tool_calls"):
            units[-1].append(m)
        else:
            units.append([m])
    return units


def summarize_unit(unit: list[dict[str, Any]]) -> str:
    """Rule-based stand-in for an LLM summary: which tools ran and a short preview of results."""
    calls = unit[0].get("tool_calls") or []
    parts = []
    for tc in calls:
        res = next((m["content"] for m in unit[1:] if m.get("tool_call_id") == tc["id"]), "")
        parts.append(f"{tc['function']['name']}({tc['function']['arguments']}) -> {res[:60]}")
    return "; ".join(parts) if parts else (unit[0].get("content") or "")[:120]


def compact_history(messages: list[dict[str, Any]], budget_tokens: int, *,
                    keep_last_units: int = 2, max_tool_chars: int = 400,
                    hard_cap_chars: int = 8000) -> list[dict[str, Any]]:
    """Step 6: fit the history into `budget_tokens` WITHOUT breaking the tool-call protocol.

    1. Always keep: the system message(s), the first user message, and the last
       `keep_last_units` units verbatim.
    2. Pass 1 (content-only, always protocol-safe): truncate tool outputs in older units
       to `max_tool_chars` with truncate_middle; cap EVERY tool output (including the kept
       tail) at `hard_cap_chars` as a floor.
    3. Pass 2 (only if still over budget): remove the oldest droppable units one by one and
       record each in a single "[compacted history]" system note placed after the first user msg.
       An assistant(tool_calls) message and its tool results are removed TOGETHER.
    Never mutate the input list/dicts.
    """
    # TODO 6: pass 1 truncate old tool outputs; pass 2 drop oldest whole units into a [compacted history] note
    raise NotImplementedError('TODO 6: pass 1 truncate old tool outputs; pass 2 drop oldest whole units into a [compacted history] note')


def orphaned_tool_messages(messages: list[dict[str, Any]]) -> list[str]:
    """Protocol check: tool_call_ids that don't answer a call in the nearest preceding assistant
    message, plus calls that got no answer. Empty list == valid history."""
    problems, open_ids = [], set()
    for m in messages:
        if m["role"] == "assistant":
            problems += [f"unanswered:{i}" for i in sorted(open_ids)]
            open_ids = {tc["id"] for tc in (m.get("tool_calls") or [])}
        elif m["role"] == "tool":
            if m.get("tool_call_id") not in open_ids:
                problems.append(f"orphan:{m.get('tool_call_id')}")
            open_ids.discard(m.get("tool_call_id"))
        elif open_ids:
            problems += [f"unanswered:{i}" for i in sorted(open_ids)]
            open_ids = set()
    return problems + [f"unanswered:{i}" for i in sorted(open_ids)]


# =========================================================================== demo
TICKET = ("Hi, I was charged twice for order A1234 last week (invoice 99-771). "
          "Please fix this ASAP, I need the money back before Friday.")
SYSTEM = ("Triage the support ticket. Output ONE JSON object with fields: category "
          "(billing|bug|how_to|other), priority (1-4, 1 = highest), summary (<=120 chars), "
          "order_id (string or null), needs_human (bool).")


def _demo_history() -> list[dict[str, Any]]:
    msgs: list[dict[str, Any]] = [{"role": "system", "content": "You are a research agent."},
                                  {"role": "user", "content": "Summarise all incidents for service X."}]
    for i in range(6):
        call = ToolCall("search_logs", {"query": f"service X incident page {i}"}, id=f"call_{i}")
        msgs.append(LLMReply(tool_calls=[call]).to_message())
        msgs.append(tool_result_message(call, "ERROR timeout upstream; " * 200))
    return msgs


if __name__ == "__main__":
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": TICKET}]
    if live_mode():
        res = structured_call(get_llm(), messages, TicketTriage, guided=True)
    else:
        llm = ScriptedLLM([
            'Sure! Here is the triage:\n```json\n{"category": "billing", "priority": 0, '
            '"summary": "Double charge on order A1234", "order_id": "A1234", "needs_human": true}\n```',
            '{"category": "billing", "priority": 1, "summary": "Double charge on order A1234; '
            'customer wants refund before Friday", "order_id": "A1234", "needs_human": true}',
        ])
        res = structured_call(llm, messages, TicketTriage)
        print("repair prompt sent to the model:\n ", llm.calls[1]["messages"][-1]["content"].replace("\n", "\n  "))
    print(f"attempts={res.attempts} value={res.value.model_dump(mode='json') if res.value else None}")
    print("guided_json request kwargs keys:", list(guided_json_kwargs(TicketTriage)["extra_body"]["nvext"]))

    hist = _demo_history()
    before = estimate_tokens(hist)
    compacted = compact_history(hist, budget_tokens=2800)
    print(f"\ncompaction: {len(hist)} msgs / ~{before} tokens -> {len(compacted)} msgs / "
          f"~{estimate_tokens(compacted)} tokens; protocol problems: {orphaned_tool_messages(compacted)}")
    for m in compacted:
        print(f"  {m['role']:>9} {m.get('tool_call_id', ''):>7} | {(m.get('content') or '<tool_calls>')[:80]}")
