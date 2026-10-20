"""Lab 3 · Intent router, supervisor and swarm over scripted specialists (reference solution).

Three ways to put several specialists behind one entry point:

* Intent router (single pass)  - classify once, dispatch to ONE branch, done.
                                 Cheapest; cannot combine specialists.
                                 (NeMo Agent Toolkit: `_type: router_agent`, `branches: [...]`.)
* Supervisor (hub-and-spoke)   - a coordinator LLM repeatedly picks the next worker (or FINISH),
                                 sends it a focused sub-task, and gets the result back.
                                 Workers see ONLY their sub-task: context isolation.
                                 Every hop goes through the supervisor: +1 LLM call per hop.
* Swarm (peer-to-peer handoff) - the ACTIVE agent answers or hands off control to a peer
                                 via a handoff tool. No coordinator; agents share one
                                 conversation history (a blackboard). Fewer calls, but
                                 ping-pong handoffs need a guard.

Offline demo:  python solution.py
Live demo:     NVIDIA_API_KEY=nvapi-... python solution.py   (supervisor uses a real model)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

from labs_common.llm import LLM, LLMReply, ScriptedLLM, ToolCall, live_mode, tool_result_message

FINISH = "FINISH"


# --------------------------------------------------------------------------- shared types
@dataclass
class Specialist:
    """A worker. `fn(task)` returns its result; `seen` records every input it received."""
    name: str
    description: str
    keywords: tuple[str, ...]
    fn: Callable[[str], str]
    seen: list[str] = field(default_factory=list)

    def run(self, task: str) -> str:
        self.seen.append(task)
        return self.fn(task)


@dataclass
class TeamResult:
    answer: str | None
    stop_reason: str                       # finish | max_turns | max_handoffs | answered
    trace: list[str] = field(default_factory=list)   # agent names in the order they acted
    llm_calls: int = 0


# --------------------------------------------------------------------------- TODO 1
def route_intent(request: str, specialists: list[Specialist], fallback: str,
                 min_hits: int = 1) -> str:
    """Single-pass keyword router (a stand-in for a cheap classifier / router_agent).

    Score = number of the specialist's keywords that occur as whole words in the lower-cased
    request. Return the best-scoring name; ties go to the specialist listed first. If the best
    score is < min_hits, return `fallback` (e.g. a generalist agent) instead of guessing."""
    words = set(re.findall(r"[a-z0-9]+", request.lower()))
    best, best_score = fallback, 0
    for s in specialists:
        score = sum(1 for k in s.keywords if k in words)
        if score > best_score:
            best, best_score = s.name, score
    return best if best_score >= min_hits else fallback


# --------------------------------------------------------------------------- TODO 2
def make_route_tool(specialists: list[Specialist]) -> dict[str, Any]:
    """OpenAI-format tool the supervisor must call every turn.

    name 'route'; parameters: worker (string enum of specialist names + FINISH), task (string),
    answer (string, only used with FINISH). worker and task are required;
    additionalProperties false. The enum constrains routing to real workers, and the
    description lists each worker's description so the model knows who does what."""
    roster = "; ".join(f"{s.name}: {s.description}" for s in specialists)
    return {"type": "function", "function": {
        "name": "route",
        "description": f"Delegate a focused sub-task to one worker, or FINISH with the final answer. Workers: {roster}",
        "parameters": {
            "type": "object",
            "properties": {
                "worker": {"type": "string", "enum": [s.name for s in specialists] + [FINISH]},
                "task": {"type": "string", "description": "self-contained instruction for the worker"},
                "answer": {"type": "string", "description": "final answer to the user (FINISH only)"},
            },
            "required": ["worker", "task"],
            "additionalProperties": False,
        }}}


# --------------------------------------------------------------------------- TODO 3
def run_supervisor(llm: LLM, request: str, specialists: list[Specialist],
                   max_turns: int = 6) -> TeamResult:
    """Supervisor loop.

    Each turn (at most max_turns LLM calls, else stop_reason 'max_turns'):
      - call llm with the supervisor history and tools=[make_route_tool(...)]
      - no tool call -> treat content as the answer, stop 'finish'
      - worker == FINISH -> answer = args['answer'] (or task), stop 'finish'
      - unknown worker -> tool message 'ERROR: unknown worker ...' and continue
      - else run the worker on args['task'] ONLY (not the user conversation: context
        isolation), append the result as the tool message, add worker name to trace.
    """
    by_name = {s.name: s for s in specialists}
    tools = [make_route_tool(specialists)]
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "You are a supervisor. Break the request into sub-tasks, "
                                      "delegate each with the route tool, then FINISH."},
        {"role": "user", "content": request},
    ]
    res = TeamResult(answer=None, stop_reason="")
    while res.llm_calls < max_turns:
        reply = llm.chat(messages, tools=tools)
        res.llm_calls += 1
        res.trace.append("supervisor")
        if not reply.tool_calls:
            res.answer, res.stop_reason = reply.content, "finish"
            return res
        call = reply.tool_calls[0]
        messages.append(LLMReply(reply.content, [call]).to_message())
        worker = call.arguments.get("worker")
        if worker == FINISH:
            res.answer = call.arguments.get("answer") or call.arguments.get("task")
            res.stop_reason = "finish"
            return res
        spec = by_name.get(worker)
        if spec is None:
            out = f"ERROR: unknown worker '{worker}'. Valid: {', '.join(by_name)}, {FINISH}"
        else:
            out = spec.run(call.arguments.get("task", ""))
            res.trace.append(spec.name)
        messages.append(tool_result_message(call, out))
    res.stop_reason = "max_turns"
    return res


# --------------------------------------------------------------------------- swarm
@dataclass
class SwarmAgent:
    name: str
    llm: LLM
    instructions: str
    peers: list[str]                        # names this agent may hand off to


def handoff_tools(agent: SwarmAgent) -> list[dict[str, Any]]:
    """One zero-argument tool per peer: transfer_to_<peer>. (given)"""
    return [{"type": "function", "function": {
        "name": f"transfer_to_{p}", "description": f"Hand the conversation to {p}.",
        "parameters": {"type": "object", "properties": {}}}} for p in agent.peers]


# --------------------------------------------------------------------------- TODO 4
def run_swarm(agents: dict[str, SwarmAgent], start: str, request: str,
              max_handoffs: int = 4) -> TeamResult:
    """Peer-to-peer handoffs over ONE shared history (the blackboard).

    Loop: the active agent is called with [its own system instructions] + shared history and
    tools=handoff_tools(active). Add its name to trace and count the call.
      - no tool call -> its content is the answer, stop 'answered'
      - transfer_to_<peer> (peer must be in active.peers) -> append the assistant message and a
        tool message 'transferred to <peer>' to the shared history, make peer active
        and count a handoff; if handoffs would exceed max_handoffs -> stop 'max_handoffs'
      - handoff to a non-peer -> tool message 'ERROR: cannot transfer to <x>' and the same
        agent continues.
    """
    history: list[dict[str, Any]] = [{"role": "user", "content": request}]
    active = agents[start]
    handoffs = 0
    res = TeamResult(answer=None, stop_reason="")
    while True:
        msgs = [{"role": "system", "content": f"You are {active.name}. {active.instructions}"}] + history
        reply = active.llm.chat(msgs, tools=handoff_tools(active))
        res.llm_calls += 1
        res.trace.append(active.name)
        if not reply.tool_calls:
            history.append({"role": "assistant", "content": reply.content, "name": active.name})
            res.answer, res.stop_reason = reply.content, "answered"
            return res
        call = reply.tool_calls[0]
        target = call.name.removeprefix("transfer_to_")
        history.append(LLMReply(reply.content, [call]).to_message())
        if target not in active.peers or target not in agents:
            history.append(tool_result_message(call, f"ERROR: cannot transfer to {target}"))
            continue
        handoffs += 1
        if handoffs > max_handoffs:
            res.stop_reason = "max_handoffs"
            return res
        history.append(tool_result_message(call, f"transferred to {target}"))
        active = agents[target]


# --------------------------------------------------------------------------- demo team
def make_specialists() -> list[Specialist]:
    return [
        Specialist("billing", "invoices, refunds, charges", ("invoice", "refund", "charge", "charged", "bill"),
                   lambda t: "Refund of $40 issued for invoice INV-7."),
        Specialist("shipping", "delivery status, tracking, returns shipping", ("delivery", "tracking", "shipped", "package"),
                   lambda t: "Package 1Z999 is out for delivery, ETA today 6pm."),
        Specialist("tech", "login, errors, app crashes", ("login", "error", "crash", "password"),
                   lambda t: "Reset link sent; clear the app cache and retry."),
    ]


def _supervisor_script() -> ScriptedLLM:
    return ScriptedLLM([
        LLMReply(None, [ToolCall("route", {"worker": "billing", "task": "Refund the duplicate charge on INV-7"}, "s1")]),
        LLMReply(None, [ToolCall("route", {"worker": "shipping", "task": "Status of package 1Z999"}, "s2")]),
        LLMReply(None, [ToolCall("route", {"worker": FINISH, "task": "done",
                                            "answer": "Refunded $40 (INV-7); your package arrives today by 6pm."}, "s3")]),
    ])


if __name__ == "__main__":
    team = make_specialists()
    request = "I was charged twice on invoice INV-7 and where is my package 1Z999?"
    print("router ->", route_intent(request, team, fallback="generalist"),
          "| (a router picks ONE branch, so the shipping half of this request would be dropped)")

    sup_llm: LLM = _supervisor_script()
    if live_mode():
        from labs_common.llm import get_llm
        sup_llm = get_llm()
        print("LIVE supervisor")
    r = run_supervisor(sup_llm, request, team)
    print(f"supervisor: {r.stop_reason} calls={r.llm_calls} trace={r.trace}\n  answer={r.answer!r}")
    print("  billing saw only:", team[0].seen)

    agents = {
        "triage": SwarmAgent("triage", ScriptedLLM([LLMReply(None, [ToolCall("transfer_to_billing", {}, "h1")])]),
                             "Route the user to the right specialist.", ["billing", "shipping"]),
        "billing": SwarmAgent("billing", ScriptedLLM([LLMReply("Refund of $40 issued for INV-7; passing the delivery question on.",
                                                          [ToolCall("transfer_to_shipping", {}, "h2")])]),
                              "Handle charges; hand off anything else.", ["triage", "shipping"]),
        "shipping": SwarmAgent("shipping", ScriptedLLM(["As billing noted, $40 was refunded; your package 1Z999 arrives today by 6pm."]),
                               "Handle deliveries.", ["triage", "billing"]),
    }
    s = run_swarm(agents, "triage", request)
    print(f"swarm: {s.stop_reason} calls={s.llm_calls} trace={s.trace}\n  answer={s.answer!r}")
