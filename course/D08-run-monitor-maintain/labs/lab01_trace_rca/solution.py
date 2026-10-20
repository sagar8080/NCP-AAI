"""Lab 1 · Trace an agent run and root-cause the failure (reference solution).

A dependency-free, in-process tracer that mimics the OpenTelemetry data model closely
enough to teach the exam concepts:

* one **trace** per request, one **span** per unit of work (agent turn, LLM call, tool call)
* parent/child links build a span tree; the **trace ID** is shared by every span of the request
* W3C ``traceparent`` headers carry the context across a process/agent boundary
* span names and attribute keys follow the OpenTelemetry GenAI semantic conventions
  (``chat {model}``, ``execute_tool {tool}``, ``invoke_agent {agent}``,
  ``gen_ai.usage.input_tokens`` ...). Those conventions are still marked "Development".
* message/argument **content capture is opt-in** and passes through a PII redactor
* ``diagnose()`` walks a finished trace and returns the *first causal fault*
  (tool error, bad retrieval, wrong tool, loop) rather than the loudest symptom.

Run the demo:  PYTHONPATH=../../.. python solution.py
"""
from __future__ import annotations

import contextvars
import hashlib
import json
import random
import re
import time
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Mapping

from labs_common.llm import (LLMReply, ScriptedLLM, ToolCall, get_llm, live_mode,
                             tool_result_message)

# --------------------------------------------------------------------------- data model
TRACEPARENT_RE = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
SPAN_KINDS = ("agent", "llm", "tool", "retrieval", "internal")


@dataclass(frozen=True)
class SpanContext:
    """The part of a span that crosses process boundaries (what ``traceparent`` carries)."""
    trace_id: str   # 32 hex chars, shared by every span in the request
    span_id: str    # 16 hex chars, identifies the *parent* span on the receiving side


@dataclass
class Span:
    name: str
    kind: str
    trace_id: str
    span_id: str
    parent_id: str | None
    service: str
    start: float
    end: float | None = None
    attributes: dict[str, Any] = field(default_factory=dict)
    status: str = "UNSET"          # OpenTelemetry status codes: UNSET | OK | ERROR
    events: list[dict[str, Any]] = field(default_factory=list)

    @property
    def duration_ms(self) -> float:
        return 0.0 if self.end is None else (self.end - self.start) * 1000.0

    @property
    def context(self) -> SpanContext:
        return SpanContext(self.trace_id, self.span_id)

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value

    def set_error(self, error_type: str, message: str = "") -> None:
        """Mark the span failed without raising (e.g. a guard stopped the agent)."""
        self.status = "ERROR"
        self.attributes["error.type"] = error_type
        if message:
            self.events.append({"name": "exception", "exception.message": redact(message)})


# --------------------------------------------------------------------------- redaction
_REDACTIONS: list[tuple[str, re.Pattern[str]]] = [
    ("API_KEY", re.compile(r"\b(?:nvapi|sk)-[A-Za-z0-9_\-]{8,}\b")),
    ("BEARER", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{8,}")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("PHONE", re.compile(r"(?<!\w)\+?\d{1,3}[ .-]?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b")),
]


def redact(text: str) -> str:
    """Replace secrets and common PII with typed placeholders. (TODO 3)

    Order matters: API keys before generic patterns, cards (13-16 digits) before phones.
    Typed placeholders (``[REDACTED:EMAIL]``) keep traces debuggable ("the user sent an
    e-mail address here") without keeping the value.
    """
    for label, pattern in _REDACTIONS:
        text = pattern.sub(f"[REDACTED:{label}]", text)
    return text


def args_fingerprint(arguments: Mapping[str, Any]) -> str:
    """Stable short hash of tool arguments: lets RCA spot repeats without storing content."""
    blob = json.dumps(arguments, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:12]


# --------------------------------------------------------------------------- tracer
class Tracer:
    """Minimal OpenTelemetry-style tracer for one *service* (one agent process).

    Each tracer has its own "current span" context variable, so two tracers in one
    Python process behave like two separate services: the only way to link their spans
    is to pass a ``traceparent`` header, exactly as across a network hop.
    """

    def __init__(self, service: str, exporter: list[Span] | None = None, *,
                 clock: Callable[[], float] = time.perf_counter, seed: int | None = None,
                 capture_content: bool = False) -> None:
        self.service = service
        self.spans: list[Span] = exporter if exporter is not None else []
        self.clock = clock
        self.capture_content = capture_content
        self._rng = random.Random(seed)
        self._current: contextvars.ContextVar[Span | None] = contextvars.ContextVar(
            f"current_span_{service}_{id(self)}", default=None)

    # ---- ids
    def _new_id(self, nbytes: int) -> str:
        while True:  # all-zero IDs are invalid in W3C Trace Context
            value = self._rng.getrandbits(nbytes * 8)
            if value:
                return f"{value:0{nbytes * 2}x}"

    @property
    def current_span(self) -> Span | None:
        return self._current.get()

    # ---- TODO 1: start_span
    @contextmanager
    def start_span(self, name: str, kind: str = "internal",
                   attributes: Mapping[str, Any] | None = None,
                   parent: SpanContext | None = None) -> Iterator[Span]:
        """Open a span, make it current, close + export it on exit.

        Parent resolution: explicit remote ``parent`` (from a traceparent header) wins,
        else the tracer's current span, else start a brand-new trace (root span).
        On an exception the span is marked ERROR with ``error.type`` and the exception
        is re-raised: tracing must never swallow errors.
        """
        if kind not in SPAN_KINDS:
            raise ValueError(f"unknown span kind {kind!r}")
        current = self._current.get()
        if parent is not None:
            trace_id, parent_id = parent.trace_id, parent.span_id
        elif current is not None:
            trace_id, parent_id = current.trace_id, current.span_id
        else:
            trace_id, parent_id = self._new_id(16), None
        span = Span(name=name, kind=kind, trace_id=trace_id, span_id=self._new_id(8),
                    parent_id=parent_id, service=self.service, start=self.clock(),
                    attributes=dict(attributes or {}))
        token = self._current.set(span)
        try:
            yield span
        except Exception as exc:
            span.set_error(type(exc).__name__, str(exc))
            raise
        finally:
            span.end = self.clock()
            self._current.reset(token)
            self.spans.append(span)   # "export" (a real SDK batches this off the hot path)

    # ---- TODO 2: inject / extract
    def inject(self) -> dict[str, str]:
        """Serialize the current span context as a W3C ``traceparent`` header."""
        span = self._current.get()
        if span is None:
            return {}
        return {"traceparent": f"00-{span.trace_id}-{span.span_id}-01"}

    @staticmethod
    def extract(headers: Mapping[str, str]) -> SpanContext | None:
        """Parse ``traceparent`` (header names are case-insensitive). Invalid -> None,
        which makes the receiver start a new trace instead of crashing."""
        value = next((v for k, v in headers.items() if k.lower() == "traceparent"), None)
        if not value:
            return None
        m = TRACEPARENT_RE.match(value.strip().lower())
        if not m or set(m.group(1)) == {"0"} or set(m.group(2)) == {"0"}:
            return None
        return SpanContext(trace_id=m.group(1), span_id=m.group(2))

    # ---- content capture (opt-in, redacted)
    def record_content(self, span: Span, key: str, value: Any) -> None:
        """Attach prompts/arguments/results only when capture is enabled, always redacted."""
        if not self.capture_content:
            return
        text = value if isinstance(value, str) else json.dumps(value, default=str)
        span.set_attribute(key, redact(text))


# --------------------------------------------------------------------------- instrumented calls
def traced_chat(tracer: Tracer, llm: Any, messages: list[dict[str, Any]],
                tools: list[dict] | None = None, *, model: str = "scripted") -> LLMReply:
    """One LLM call = one ``chat {model}`` span with token usage and finish reason. (TODO 4)"""
    attrs = {"gen_ai.operation.name": "chat", "gen_ai.request.model": model}
    with tracer.start_span(f"chat {model}", "llm", attrs) as span:
        tracer.record_content(span, "gen_ai.input.messages", messages)
        reply = llm.chat(messages, tools)
        span.set_attribute("gen_ai.usage.input_tokens", int(reply.usage.get("prompt_tokens", 0)))
        span.set_attribute("gen_ai.usage.output_tokens", int(reply.usage.get("completion_tokens", 0)))
        span.set_attribute("gen_ai.response.finish_reasons",
                           ["tool_calls"] if reply.tool_calls else ["stop"])
        tracer.record_content(span, "gen_ai.output.messages", reply.to_message())
        return reply


def traced_tool(tracer: Tracer, call: ToolCall, tools: Mapping[str, Callable[..., Any]]) -> Any:
    """One tool call = one ``execute_tool {name}`` span. (TODO 5)

    * Unknown tool -> KeyError (a hallucinated tool name is a *model* fault).
    * A tool returning ``{"documents": [...], "scores": [...]}`` is a retriever: the span
      kind becomes ``retrieval`` and gets ``retrieval.num_documents`` / ``retrieval.top_score``
      so RCA can tell "bad retrieval" from "bad reasoning over good retrieval".
    """
    attrs = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": call.name,
             "gen_ai.tool.call.id": call.id, "tool.args_fingerprint": args_fingerprint(call.arguments)}
    with tracer.start_span(f"execute_tool {call.name}", "tool", attrs) as span:
        tracer.record_content(span, "gen_ai.tool.call.arguments", call.arguments)
        fn = tools.get(call.name)
        if fn is None:
            raise KeyError(f"unknown tool {call.name!r}")
        result = fn(**call.arguments)
        if isinstance(result, dict) and "scores" in result:
            span.kind = "retrieval"
            scores = [float(s) for s in result.get("scores", [])]
            span.set_attribute("retrieval.num_documents", len(result.get("documents", [])))
            span.set_attribute("retrieval.top_score", max(scores) if scores else 0.0)
        tracer.record_content(span, "gen_ai.tool.call.result", result)
        return result


# --------------------------------------------------------------------------- the agent (given)
def run_agent(tracer: Tracer, llm: Any, tools: Mapping[str, Callable[..., Any]], question: str, *,
              agent_name: str, max_steps: int = 6, parent: SpanContext | None = None,
              tool_schemas: list[dict] | None = None, model: str = "scripted") -> str:
    """Bounded tool-calling loop, fully instrumented. Tool errors are fed back to the model
    as observations (the span still records ERROR), like NeMo Agent Toolkit's
    ``pass_tool_call_errors_to_agent`` default."""
    attrs = {"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": agent_name}
    with tracer.start_span(f"invoke_agent {agent_name}", "agent", attrs, parent=parent) as span:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": f"You are {agent_name}. Use tools when needed."},
            {"role": "user", "content": question}]
        for step in range(1, max_steps + 1):
            reply = traced_chat(tracer, llm, messages, tool_schemas, model=model)
            messages.append(reply.to_message())
            if not reply.tool_calls:
                span.set_attribute("agent.steps", step)
                span.set_attribute("agent.stop_reason", "final_answer")
                return reply.content or ""
            for call in reply.tool_calls:
                try:
                    result: Any = traced_tool(tracer, call, tools)
                except Exception as exc:  # observation, not crash
                    result = f"ERROR {type(exc).__name__}: {exc}"
                messages.append(tool_result_message(call, result))
        span.set_attribute("agent.steps", max_steps)
        span.set_attribute("agent.stop_reason", "max_steps")
        span.set_error("MaxStepsExceeded", f"no final answer after {max_steps} steps")
        return "I could not finish this task within my step budget."


def make_delegate_tool(parent_tracer: Tracer, child_tracer: Tracer, child_llm: Any,
                       child_tools: Mapping[str, Callable[..., Any]], child_name: str,
                       **kwargs: Any) -> Callable[..., str]:
    """A tool that calls another agent 'over the wire': only the traceparent header crosses."""
    def delegate(query: str) -> str:
        headers = parent_tracer.inject()           # sender side, inside the tool span
        remote_parent = Tracer.extract(headers)    # receiver side (other service)
        return run_agent(child_tracer, child_llm, child_tools, query,
                         agent_name=child_name, parent=remote_parent, **kwargs)
    return delegate


# --------------------------------------------------------------------------- analysis
def build_tree(spans: list[Span]) -> list[dict[str, Any]]:
    """Nest spans by parent_id; returns root nodes sorted by start time."""
    nodes = {s.span_id: {"span": s, "children": []} for s in spans}
    roots = []
    for s in sorted(spans, key=lambda x: x.start):
        if s.parent_id in nodes:
            nodes[s.parent_id]["children"].append(nodes[s.span_id])
        else:
            roots.append(nodes[s.span_id])
    return roots


def render_tree(spans: list[Span]) -> str:
    lines: list[str] = []

    def walk(node: dict[str, Any], depth: int) -> None:
        s: Span = node["span"]
        tok = ""
        if s.kind == "llm":
            tok = (f" in={s.attributes.get('gen_ai.usage.input_tokens')}"
                   f" out={s.attributes.get('gen_ai.usage.output_tokens')}")
        err = f" ERROR({s.attributes.get('error.type')})" if s.status == "ERROR" else ""
        lines.append(f"{'  ' * depth}{s.name} [{s.kind}@{s.service}] {s.duration_ms:.1f}ms{tok}{err}")
        for child in node["children"]:
            walk(child, depth + 1)

    for root in build_tree(spans):
        walk(root, 0)
    return "\n".join(lines)


def trace_summary(spans: list[Span]) -> dict[str, Any]:
    """Per-trace roll-up: the numbers you would put on a dashboard for one request."""
    llm = [s for s in spans if s.kind == "llm"]
    tools = [s for s in spans if s.kind in ("tool", "retrieval")]
    roots = [s for s in spans if s.parent_id is None]
    return {
        "trace_ids": sorted({s.trace_id for s in spans}),
        "llm_calls": len(llm),
        "tool_calls": len(tools),
        "input_tokens": sum(s.attributes.get("gen_ai.usage.input_tokens", 0) for s in llm),
        "output_tokens": sum(s.attributes.get("gen_ai.usage.output_tokens", 0) for s in llm),
        "error_spans": sum(1 for s in spans if s.status == "ERROR"),
        "services": sorted({s.service for s in spans}),
        "root_duration_ms": max((s.duration_ms for s in roots), default=0.0),
    }


@dataclass
class Diagnosis:
    label: str               # tool_error | bad_retrieval | wrong_tool | loop | no_fault_found
    span_id: str | None
    detail: str


def diagnose(spans: list[Span], *, allowed_tools: set[str] | None = None,
             min_retrieval_score: float = 0.5, loop_threshold: int = 3) -> Diagnosis:
    """Root-cause a trace by returning the EARLIEST causal fault. (TODO 6)

    Walk tool/retrieval spans in start order; the first one that shows
      * status ERROR                                   -> ``tool_error``
      * retrieval with 0 docs or top_score < minimum   -> ``bad_retrieval``
      * a tool outside ``allowed_tools`` for the task  -> ``wrong_tool``  (a plan/routing fault)
      * the ``loop_threshold``-th identical call (same tool + args fingerprint) -> ``loop``
    wins. If nothing is found but an agent span stopped on ``max_steps``, call it ``loop``
    (the agent spun without repeating exactly). Otherwise ``no_fault_found``: look at
    the LLM spans / final answer, which is a reasoning or grounding problem.

    Why earliest? A loop or a max-steps stop is usually the *symptom* of an earlier tool
    error or empty retrieval that the model kept retrying.
    """
    signatures: Counter[tuple[str, str]] = Counter()
    for s in sorted(spans, key=lambda x: x.start):
        if s.kind not in ("tool", "retrieval"):
            continue
        name = str(s.attributes.get("gen_ai.tool.name", s.name))
        if s.status == "ERROR":
            return Diagnosis("tool_error", s.span_id,
                             f"{name} failed with {s.attributes.get('error.type')}")
        if s.kind == "retrieval":
            n = int(s.attributes.get("retrieval.num_documents", 0))
            top = float(s.attributes.get("retrieval.top_score", 0.0))
            if n == 0 or top < min_retrieval_score:
                return Diagnosis("bad_retrieval", s.span_id,
                                 f"{name} returned {n} docs, top score {top:.2f} < {min_retrieval_score}")
        if allowed_tools is not None and name not in allowed_tools:
            return Diagnosis("wrong_tool", s.span_id, f"{name} is not a valid tool for this task")
        sig = (name, str(s.attributes.get("tool.args_fingerprint", "")))
        signatures[sig] += 1
        if signatures[sig] >= loop_threshold:
            return Diagnosis("loop", s.span_id, f"{name} called {signatures[sig]}x with identical args")
    for s in spans:
        if s.kind == "agent" and s.attributes.get("agent.stop_reason") == "max_steps":
            return Diagnosis("loop", s.span_id, "agent exhausted its step budget without repeating a call")
    return Diagnosis("no_fault_found", None, "inspect LLM spans: reasoning or grounding issue")


# --------------------------------------------------------------------------- demo
def _demo_tools() -> dict[str, Callable[..., Any]]:
    corpus = {"refund": ("Refunds are issued within 14 days of an approved return.", 0.91),
              "shipping": ("Standard shipping takes 3-5 business days.", 0.88)}

    def search_docs(query: str) -> dict[str, Any]:
        hits = [(t, s) for k, (t, s) in corpus.items() if k in query.lower()]
        return {"documents": [t for t, _ in hits], "scores": [s for _, s in hits]}

    def calculator(expression: str) -> str:
        if not re.fullmatch(r"[\d+\-*/(). ]+", expression):
            raise ValueError("unsupported expression")
        return str(eval(expression, {"__builtins__": {}}, {}))  # demo only: charset-checked

    return {"search_docs": search_docs, "calculator": calculator}


TOOL_SCHEMAS = [
    {"type": "function", "function": {"name": "search_docs", "description": "Search the policy knowledge base.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "calculator", "description": "Evaluate an arithmetic expression.",
     "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}},
]


def _call(name: str, cid: str, **args: Any) -> LLMReply:
    return LLMReply(tool_calls=[ToolCall(name, args, id=cid)])


def main() -> None:
    exporter: list[Span] = []          # both services export to the same "backend"
    supervisor_t = Tracer("supervisor", exporter, seed=1, capture_content=True)
    research_t = Tracer("research-agent", exporter, seed=2, capture_content=True)
    tools = _demo_tools()

    research_llm = ScriptedLLM([_call("search_docs", "r1", query="refund policy"),
                                "Refunds are issued within 14 days."])
    sup_llm = ScriptedLLM([
        _call("ask_research", "s1", query="What is the refund window? my email is ann@example.com"),
        _call("calculator", "s2", expression="14 * 2"),
        "Refunds take up to 14 days; two cycles is 28 days."])
    sup_tools = {**tools, "ask_research": make_delegate_tool(
        supervisor_t, research_t, research_llm, tools, "research_agent")}

    answer = run_agent(supervisor_t, sup_llm, sup_tools, "How long do two refund cycles take?",
                       agent_name="supervisor")
    print("Answer:", answer, "\n")
    print(render_tree(exporter))
    print("\nSummary:", json.dumps(trace_summary(exporter), indent=2))
    print("Redacted content sample:",
          next(s.attributes["gen_ai.tool.call.arguments"] for s in exporter
               if s.attributes.get("gen_ai.tool.name") == "ask_research"))

    print("\n--- RCA on four failed runs ---")
    scenarios = {
        "retry storm on empty search": ScriptedLLM([_call("search_docs", f"c{i}", query="warranty terms")
                                                    for i in range(6)]),
        "calculator blew up": ScriptedLLM([_call("calculator", "c1", expression="import os"),
                                           _call("calculator", "c2", expression="import os"), "Sorry."]),
        "same good search, over and over": ScriptedLLM([_call("search_docs", f"c{i}", query="refund policy")
                                                        for i in range(6)]),
        "wrong tool for a policy question": ScriptedLLM([_call("calculator", "c1", expression="14"),
                                                         "14"]),
    }
    for label, llm in scenarios.items():
        t = Tracer("support-agent", seed=3)
        run_agent(t, llm, tools, "What are the warranty terms?", agent_name="support", max_steps=6)
        print(f"{label:35s} -> {diagnose(t.spans, allowed_tools={'search_docs'})}")

    if live_mode():
        print("\n--- live mode: real NIM, same instrumentation ---")
        t = Tracer("live-agent", seed=4)
        ans = run_agent(t, get_llm(), tools, "What is the refund window, doubled?",
                        agent_name="live", tool_schemas=TOOL_SCHEMAS, model="nim")
        print(ans)
        print(render_tree(t.spans))
        print(trace_summary(t.spans))


if __name__ == "__main__":
    main()
