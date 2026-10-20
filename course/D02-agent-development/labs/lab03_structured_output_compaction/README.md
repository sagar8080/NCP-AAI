---
id: D02-LAB03
title: "Structured output (guided_json + repair) and in-loop context compaction"
subtopics: [D2.2, D2.9, D2.11]
minutes: 50
live: optional
---
# Lab 3 · Structured output (guided_json + repair) and in-loop context compaction

## Goal

Part A: turn free-form model output into a validated `TicketTriage` record. Use Pydantic as the single source of truth, extract JSON robustly, return field-level validation errors to the model in a **bounded** repair loop, and build the NIM request that enforces the schema at decode time (`extra_body={"nvext": {"guided_json": schema}}`).

Part B: keep an agent's history inside a token budget while tool outputs pile up. Truncate old outputs with an explicit marker, then fold the oldest turns into a summary note, **without ever orphaning a tool message** from its `tool_calls`.

## Exam mapping

- D2.2: prompt-only vs parse-and-repair vs constrained decoding. `guided_json` guarantees conformance but not correctness, so you still validate. Repair loops must be capped.
- D2.9: truncation vs summarization vs dropping. Keep the task and the latest observations. Compaction is a cost control and must stay protocol-safe.
- D2.11: validation errors become observations the model can act on. Extra fields (`extra="forbid"`) catch hallucinated keys.

## Setup

```bash
cd course && pip install -r labs_common/requirements.txt
cd D02-agent-development/labs/lab03_structured_output_compaction
```

## Steps

1. **TODO 1, `guided_json_kwargs`**: return the kwargs for `llm.chat(...)` that carry `nvext.guided_json` (the Pydantic model's JSON Schema) and a `max_tokens` large enough for a valid object.
2. **TODO 2, `extract_json`**: find the first *balanced* top-level `{...}`, ignoring braces inside strings and escaped quotes. Return `None` for truncated output.
3. **TODO 3, `parse_structured`**: extract, then `json.loads`, then `model_validate`. Convert failures into short `field: message` strings.
4. **TODO 4, `structured_call`**: call the model, parse, and on failure append the bad reply plus a user message listing the exact errors, then retry, at most `max_repairs` times. Pass the guided kwargs when `guided=True`.
5. **TODO 5, `truncate_middle`**: head + `…[truncated N chars]…` + tail, total ≤ `max_chars`.
6. **TODO 6, `compact_history`**: never mutate the input. Protect the system message(s), the first user message and the last `keep_last_units` units. Pass 1 truncates older tool outputs (content-only, always safe) and hard-caps all tool outputs. Pass 2 removes the oldest *whole units* (assistant `tool_calls` + their tool messages) into one `[compacted history]` system note until the estimate fits. `group_units`, `summarize_unit`, `estimate_tokens` and `orphaned_tool_messages` are provided.

## Run & grade

```bash
cd course
LAB_TARGET=starter python -m pytest D02-agent-development/labs/lab03_structured_output_compaction
python -m pytest D02-agent-development/labs/lab03_structured_output_compaction
cd D02-agent-development/labs/lab03_structured_output_compaction && PYTHONPATH=../../.. python solution.py
```

The demo shows a model reply wrapped in prose and a code fence with `priority: 0`, the exact repair prompt it receives, the corrected record, and a 14-message history compacted from about 7,300 to under 2,800 estimated tokens with zero protocol problems.

## Live mode

```bash
export NVIDIA_API_KEY=nvapi-...     # or NIM_BASE_URL=http://localhost:8000/v1 for a self-hosted NIM
PYTHONPATH=../../.. python solution.py
```

In live mode `structured_call(..., guided=True)` sends `extra_body={"nvext": {"guided_json": ...}}` to the NIM. Observe that:

- `attempts` is normally 1: the decoder can't emit invalid JSON or out-of-enum values.
- The values can still be wrong. Try a ticket that mentions no order and see whether `order_id` comes back `null` (it's nullable) or invented. Then make `order_id` a required non-null `str` and watch the constrained decoder force a fabricated ID. That's the "conformance ≠ correctness" trap.
- Compare `guided=False` with the same prompt, and count repairs over 10 runs at `temperature=0.7` (pass `temperature` through `llm.chat`).

## Checkpoints

1. Which of `parse_structured`'s error cases can still occur with `guided_json`? (Hint: `max_tokens`.)
2. Why does the repair message include the *exact* validator error rather than "please fix the JSON"?
3. Why is truncating a tool message's *content* always protocol-safe, while deleting a *message* is not?
4. The demo keeps the latest units verbatim. When would you instead offload a large latest result to storage and keep only a reference?

## Stretch goals

- Replace `summarize_unit` with an LLM call (one extra call per compaction). Pin exact values (IDs, amounts) by extracting them with a regex before summarizing.
- Use `guided_choice` for the `category` field alone in a two-stage pipeline and compare latency with one `guided_json` call.
- Add a per-tool output shaper (top-k items + total count + `next_page_token`) so compaction rarely triggers.
