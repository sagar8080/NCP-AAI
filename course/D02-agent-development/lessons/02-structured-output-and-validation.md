---
id: D02-L02
title: "Structured Output, Guided Decoding and Validation"
subtopics: [D2.2, D2.11]
minutes: 35
---
# Structured Output, Guided Decoding and Validation

> After this lesson you can choose between prompting, parse-and-repair, and constrained decoding (NIM `guided_json`/`guided_regex`/`guided_choice`/`guided_grammar`) for a given output, and build the validation layer that catches hallucinated tools, invalid arguments and malformed tool results.

## Scope and prerequisites

**Prerequisites:** JSON Schema and native function-calling lifecycle. Preparatory readings: [D02-L01 · Function Calling, Parallel Tool Calls and Tool Prompts](01-function-calling-and-tool-prompts.md).

**Official study-guide objective references:** supporting technical depth. **Local course tags:** D2.2, D2.11. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Three levels of output control
2. The four NIM guided-decoding modes
3. Parse-and-repair
4. Validation inside the agent loop (D2.11)

## Problem and design context

An agent passes structured data between components at every step. LLM → tool arguments, tool → observation, agent → downstream API, agent → UI. Every hop has to be *parseable* and *semantically valid*. A model that is "usually" right about JSON makes an agent that fails intermittently, and intermittent failures are the most expensive kind to debug. The exam expects you to know the three levels of enforcement (ask, check, constrain), what each can and cannot guarantee, and where validation belongs in the loop.

## Three levels of output control

```text
 Level 1  PROMPT          "Reply only with JSON like {...}"
          └─ no guarantee; fails on long outputs, prose preambles, code fences

 Level 2  PARSE + REPAIR  generate freely → extract JSON → validate (Pydantic/JSON Schema)
          └─ guarantees validity *if it terminates*; costs retries on failure

 Level 3  CONSTRAIN       guided / constrained decoding: at each step the server masks
                          logits of tokens that would violate the schema/regex/grammar
          └─ guarantees syntactic conformance of the generated text
```

**Constrained (guided) decoding** works inside the inference server. A grammar engine compiles the JSON Schema, regex or context-free grammar into a state machine. At each decoding step it computes which tokens are legal continuations and masks every other token's logit to −∞ before sampling. The model can't produce an invalid token, so the output is *syntactically* valid by construction. Implementations include xgrammar, Outlines and lm-format-enforcer.

What constrained decoding does **not** guarantee:

- **Semantic correctness.** `{"priority": 3}` can be schema-valid and still wrong. Business rules (the refund is ≤ order total, the end date is after the start date) need a validator.
- **Good content under a bad schema.** If the schema forces a field the model has no information for, the model will fill it. Constraint turns "I don't know" into a confident fabrication. Make such fields nullable, or add an explicit `"unknown"` enum value.
- **Truncation safety.** If `max_tokens` cuts off generation, you get an unterminated object. Size `max_tokens` for the largest valid output and bound array and string lengths in the schema.
- **Quality parity.** Masking tokens pushes the model off its preferred distribution. Very deep or permissive schemas can reduce quality and add latency (grammar compilation, especially on the first request with a new schema). Put a short natural-language description of the format in the prompt as well. Constraint works best when the model is already trying to produce that shape.

## The four NIM guided-decoding modes

NIM for LLMs exposes structured generation through the `nvext` extension of the OpenAI request body:

| `nvext` field | Constrains output to | Typical agent use |
|---|---|---|
| `guided_json` | A JSON Schema | Extraction, planner outputs, triage records, tool-argument generation |
| `guided_regex` | A regular expression | IDs, dates, a single-line command format |
| `guided_choice` | One of a list of strings | Classification and routing labels ("billing" / "tech" / "sales") |
| `guided_grammar` | A context-free grammar (EBNF) | DSLs, restricted SQL subsets, custom query languages |

With the OpenAI Python client, `nvext` is passed through `extra_body`:

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="not-used")   # or build.nvidia.com

schema = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["billing", "bug", "how_to", "other"]},
        "priority": {"type": "integer", "minimum": 1, "maximum": 4},
        "summary":  {"type": "string", "maxLength": 200},
        "needs_human": {"type": "boolean"},
    },
    "required": ["category", "priority", "summary", "needs_human"],
    "additionalProperties": False,
}
resp = client.chat.completions.create(
    model="meta/llama-3.3-70b-instruct",
    messages=[{"role": "system", "content": "Triage the ticket. Output the triage JSON."},
              {"role": "user", "content": ticket_text}],
    extra_body={"nvext": {"guided_json": schema}},
    max_tokens=400,
)
triage = Triage.model_validate_json(resp.choices[0].message.content)   # still validate
```

The NIM documentation recommends `guided_json` over `response_format={"type": "json_object"}`. JSON mode only guarantees *some* JSON object, while `guided_json` enforces *your* schema. The docs also note that the xgrammar backend is the fastest but does not support every guided-decoding configuration, and that falling back to Outlines can cost performance, especially on the first inference.

## Parse-and-repair

When the server can't constrain (a hosted model without guided decoding, or a free-text answer with embedded JSON), use a bounded repair loop:

```text
generate ─▶ extract JSON (strip code fences / prose, find balanced {...})
         ─▶ parse ─▶ validate against Pydantic model
              │ ok ──────────────────────────────▶ return object
              └ error ─▶ append a user/tool message with the exact validation errors
                         ("summary: String should have at most 200 characters")
                         ─▶ regenerate (max N repairs) ─▶ else fail loudly / escalate
```

Repair works because precise error messages are strong feedback. It costs at least one extra LLM round trip per failure, and it needs a **cap**. Without one, a model that can't satisfy the schema loops forever. Lab 3 builds this loop and the `guided_json` request.

## Validation inside the agent loop (D2.11)

Structured output covers what the model produces. An agent also has to validate what it **routes** and what it **receives**:

| Check | Catches | Response |
|---|---|---|
| Tool name ∈ registry | **Hallucinated tool** (`search_web` when only `search_kb` exists) | Error observation listing valid tools and the closest match; never `getattr(module, name)` |
| Args parse as JSON | Truncation, malformed escapes | Error observation "arguments were not valid JSON" |
| Args validate against schema | Missing required field, wrong type, value outside enum, **hallucinated argument** (extra key) | Error observation with field-level errors; count toward a repair budget |
| Semantic/business rules | Valid but wrong: refund > total, date in the past, ID for another tenant | Reject, or escalate to a human (D10) |
| Tool **result** validates against the tool's output schema | Upstream API changed shape, empty or partial data, HTML error page returned as 200 | Error observation or retry. Don't let the model reason over garbage |
| Result provenance | The model claims an order total that no tool ever returned | Groundedness check: answer values must appear in observations (D3/D9) |

Validating *results* gets overlooked. Upstream APIs drift (D8.8). A 200 response with an error page, or a renamed field, silently turns into a hallucination source, because the model fills the gap with a plausible value. A result schema per tool plus a "required fields present and non-empty" check makes that failure visible.

```python
import difflib
from pydantic import BaseModel, ValidationError

def check_call(call, registry) -> list[str]:
    if call.name not in registry:
        near = difflib.get_close_matches(call.name, registry.keys(), n=1)
        hint = f" Did you mean '{near[0]}'?" if near else ""
        return [f"Unknown tool '{call.name}'.{hint} Available: {sorted(registry)}"]
    try:
        registry[call.name].args_model.model_validate(call.arguments)   # extra='forbid'
    except ValidationError as e:
        return [f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()]
    return []

class OrderResult(BaseModel):
    order_id: str
    status: str
    total_eur: float
```

Errors go back to the model as **observations**, not exceptions. The model usually fixes its call on the next turn. Track the number of consecutive invalid calls, though. Two or three in a row means the tool design or prompt is the problem, and the loop should stop or escalate instead of burning tokens.

## Implementation walkthrough

Use Pydantic as the single source of truth. The same model produces the JSON Schema you send to the server (`model_json_schema()`), validates the response, and types your code:

```python
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict

class Category(str, Enum):
    billing = "billing"; bug = "bug"; how_to = "how_to"; other = "other"

class Triage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Category
    priority: int = Field(ge=1, le=4, description="1 = highest")
    summary: str = Field(max_length=200)
    needs_human: bool

schema = Triage.model_json_schema()          # -> guided_json / tool parameters
```

The decision flow for a new structured output:

```mermaid
flowchart TD
    A[Need structured output] --> B{Server supports guided decoding?}
    B -- yes --> C{Output shape?}
    C -- label from fixed set --> D[guided_choice]
    C -- single token pattern --> E[guided_regex]
    C -- JSON object --> F[guided_json + Pydantic validate]
    C -- DSL / restricted SQL --> G[guided_grammar]
    B -- no --> H[Tool calling with schema, or prompt + parse-and-repair, capped retries]
    F --> I[Semantic validation / business rules]
    H --> I
```

Tool calling and structured output are two ways to get the same thing. Forcing a single "record" tool with `tool_choice` set to that function yields its arguments as structured data. Guided JSON yields the message content as structured data. Pick the one your serving stack enforces most strongly and your framework handles most naturally. In both cases you still run validation.

## NVIDIA implementation

- **NIM for LLMs**: `nvext.guided_json`, `guided_regex`, `guided_choice` and `guided_grammar`, passed via `extra_body` from OpenAI clients. The documentation recommends `guided_json` over `response_format` JSON mode, identifies xgrammar as the fastest backend (not all configurations are supported), and warns that falling back to Outlines can degrade performance, particularly on the first request. There is also an experimental option for a custom guided-decoding backend.
- **NeMo Agent Toolkit**: function inputs and outputs are typed, and a function's input schema is derived from its Pydantic model or type hints, so malformed tool inputs are rejected at the function boundary. `react_agent` exposes `parse_agent_response_max_retries` and `retry_agent_response_parsing_errors` for its text protocol, plus `tool_call_max_retries` and `pass_tool_call_errors_to_agent` (errors become observations). `tool_calling_agent` has `handle_tool_errors` (default true), which returns tool errors to the model as a tool message so it can retry.
- **NeMo Guardrails** output rails can apply further checks (fact-checking, content safety) after syntactic validation (see D9).

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Prompt-only JSON | Prototyping; human reads the output | Anything parsed by code in production | Cheapest, unreliable |
| JSON mode (`response_format: json_object`) | You need *any* JSON and will validate | You need a specific schema (NIM recommends `guided_json`) | Low |
| `guided_json` | Machine-consumed records with a fixed schema | Schema can't represent the output; creative text | Grammar compile on first use; small per-token overhead |
| `guided_choice` | Routing/classification labels | Open label set | Very cheap, short outputs |
| `guided_regex` / `guided_grammar` | IDs, formats, DSLs | Complex nested JSON (use `guided_json`) | Depends on grammar complexity |
| Parse-and-repair | No guided decoding available; mixed prose+JSON | Tight latency SLO (each repair is a round trip) | +1 LLM call per failure |
| Forced tool call as extraction | Framework is built around tools | Server doesn't enforce the schema (validate anyway) | Similar to guided JSON |

## Exam distinctions

- **"Guided decoding makes the output correct."** It makes the output *conform*. Values can still be wrong, and forced fields invite fabrication. Keep semantic validation and allow `null`/`unknown`.
- **"JSON mode = schema enforcement."** JSON mode guarantees a JSON object, not your fields or enums. Use `guided_json` on NIM.
- **"Validation errors should raise and end the run."** In the loop, return them as observations so the model can repair. Cap consecutive failures.
- **"Hallucinated tools can be dispatched by name reflection."** Dispatch only from an explicit allow-list registry. `getattr` on model output is both a correctness and a security bug.
- **"Only inputs need validation."** Tool *results* drift too, and a malformed result silently becomes a fabricated answer.
- **"More retries fix schema failures."** Repeated failures usually mean the schema or prompt is wrong (impossible constraints, missing context). Retries multiply cost without fixing the cause.
- **"`max_tokens` is irrelevant with guided JSON."** Truncation still produces invalid JSON. Bound lengths in the schema and size `max_tokens` for the largest valid output.

## Technical self-assessment

1. A routing step must output exactly one of five department names. Which NIM guided-decoding option fits best, and why not `guided_json`?
   <details><summary>Answer</summary>`guided_choice` with the five strings. It constrains the output to one label with minimal tokens and no JSON wrapper to parse. `guided_json` with an enum would also work but adds structure and overhead for no benefit.</details>
2. With `guided_json`, a model returns `{"order_id": "A0000", ...}` for tickets that mention no order. What went wrong and how do you fix it?
   <details><summary>Answer</summary>The schema requires `order_id` as a non-null string, so the constrained decoder forces the model to fabricate one. Make the field nullable (or optional) and say in its description to use `null` when absent. Then validate semantically, for example that the ID exists.</details>
3. The model calls `lookup_customer_v2`, but the registry has only `lookup_customer`. What should the runtime do?
   <details><summary>Answer</summary>Don't execute anything. Append a tool message for that `tool_call_id` with an error naming the valid tools and the closest match (`lookup_customer`), and count it toward the invalid-call budget. The model normally corrects itself on the next turn. Repeated hallucinations point to a prompt or tool-set problem.</details>

## Applied exam analysis

**Existing course bank Q23 · D2.2.** A NIM 1.10 backend supports guided grammar generation. A Toolkit search function requires a filter language with parentheses, AND/OR operators, and typed comparisons, rather than JSON. Which approach directly constrains the supported output syntax?

- **A.** Supply a grammar through the supported guided-generation interface, then validate field permissions and filter semantics in the search function
- **B.** Use generic JSON-object mode and assume the filter string inside it is grammatically valid
- **C.** Provide three examples and remove the filter parser
- **D.** Accept every grammar-valid filter as authorized for every field

**Answer: A.** Choose the constraint mechanism matching the output language and the selected NIM backend. Structural constraints complement, rather than replace, the Toolkit function's semantic and authorization checks.

NVIDIA implementation reference: [NIM 1.10 structured generation](https://docs.nvidia.com/nim/large-language-models/1.10.0/structured-generation.html).

- **B:** A JSON wrapper does not constrain the embedded language.
- **C:** Examples are not a parser or an enforced grammar.
- **D:** Grammar validity does not establish access to restricted fields or tenants.

## References

- NVIDIA NIM for LLMs, Structured Generation: https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html
- NVIDIA NIM for LLMs, Custom Guided Decoding Backend (experimental): https://docs.nvidia.com/nim/large-language-models/1.8.0/custom-decoding-backend.html
- NeMo Agent Toolkit, ReAct Agent configuration: https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/react-agent/index.html
- XGrammar (MLC): https://github.com/mlc-ai/xgrammar
- Outlines: https://github.com/dottxt-ai/outlines
- Willard & Louf, "Efficient Guided Generation for Large Language Models" (2023): https://arxiv.org/abs/2307.09702
- Pydantic, JSON Schema: https://docs.pydantic.dev/latest/concepts/json_schema/
