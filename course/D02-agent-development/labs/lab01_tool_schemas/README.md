---
id: D02-LAB01
title: "Tool schemas, argument validation and parallel tool calls"
subtopics: [D2.1, D2.3, D2.11]
minutes: 50
live: optional
---
# Lab 1 · Tool schemas, argument validation and parallel tool calls

## Goal

Build the part of an agent runtime that sits between the model's `tool_calls` and your code. You will emit tool definitions in OpenAI/NIM format, validate arguments against JSON Schema (required, types, enums, bounds, extra arguments), detect **hallucinated tools** with a closest-match hint, execute **parallel tool calls** concurrently while keeping `tool_call_id`s and emission order intact, validate **tool results**, and wrap it all in a loop that feeds errors back as observations and knows when to stop.

## Exam mapping

- D2.1: what `required`, `enum` and `additionalProperties: false` buy you, and why `tool_choice` should be `"none"` on the final turn instead of `"required"` everywhere.
- D2.3: one tool message per call, joined by `tool_call_id`. Failed calls still get a message. Emission order beats completion order.
- D2.11: hallucinated tool names and arguments are rejected by an allow-list registry and returned to the model as errors, and tool *results* are validated too.

## Setup

```bash
cd course && pip install -r labs_common/requirements.txt
cd D02-agent-development/labs/lab01_tool_schemas
```

## Steps

1. **TODO 1, `to_openai_tool`**: return `{"type": "function", "function": {"name", "description", "parameters"}}`. Runtime-only fields (`fn`, `side_effect`, `result_schema`) must not leak into what the model sees.
2. **TODO 2, `validate_args`**: implement a recursive validator for the JSON-Schema subset `type`, `enum`, `required`, `properties`, `additionalProperties: false`, `items`, `minimum`/`maximum`, `minLength`/`maxLength`. Prefix every error with the field path (`include[1]: ...`) so the model can repair it. Watch out: in Python `True` is an `int`, but JSON booleans are not integers.
3. **TODO 3, `ToolRegistry.check_call`**: if the tool name is not registered, return `hallucinated_tool=True` with a `difflib.get_close_matches` suggestion and the list of valid tools. Otherwise validate the arguments.
4. **TODO 4, `execute_parallel`**: run all calls in a thread pool. Return exactly one tool message per call (use `tool_result_message`) **in the order the calls were emitted**. Invalid calls are not executed. Exceptions and results that violate `result_schema` become `{"ok": false, "error": ...}` payloads, and one failure must not affect sibling calls.
5. **TODO 5, `run_agent`**: loop up to `max_steps` LLM calls with `tool_choice="auto"`, using `"none"` on the last allowed call. Append the assistant message, then the tool messages. Stop with `"answered"` on a text reply, with `"too_many_invalid_calls"` after `max_consecutive_invalid` turns where every call was invalid, or with `"max_steps"`.

## Run & grade

```bash
cd course
LAB_TARGET=starter python -m pytest D02-agent-development/labs/lab01_tool_schemas   # grade your starter
python -m pytest D02-agent-development/labs/lab01_tool_schemas                      # reference solution
cd D02-agent-development/labs/lab01_tool_schemas && PYTHONPATH=../../.. python solution.py   # demo
```

The demo shows a scripted model that first calls a non-existent tool (`lookup_order`) and an invalid enum (`"Europe"`) in parallel, receives two error observations, then repairs both calls and answers.

## Live mode

```bash
export NVIDIA_API_KEY=nvapi-...            # build.nvidia.com, or NIM_BASE_URL=http://localhost:8000/v1
export NIM_MODEL=meta/llama-3.3-70b-instruct   # any tool-calling model from the catalog
PYTHONPATH=../../.. python solution.py
```

What to observe: whether the model emits both calls in **one** turn (parallel tool calling is model-dependent per NIM's function-calling docs), how often it produces arguments that fail validation, and how it reacts to an error observation. Try making the `get_policy` description vague ("policy tool") and ask about Germany. You will often see `"region": "Germany"`, which your validator catches.

## Checkpoints

1. Why does `execute_parallel` return messages in emission order even though the tools finish in a different order?
2. What would happen at the API level if a failed call got no tool message?
3. Why is `getattr(tools_module, call.name)` a security bug and not only a correctness bug?
4. Which of the validator's checks would `guided_json` / strict mode make unnecessary, and which (like the result schema) would still be needed?

## Stretch goals

- Detect *no-progress loops*: the same tool with identical arguments twice in a row. Return a hint instead of executing again.
- Refuse to run two `side_effect="write"` calls on the same resource in one parallel batch. Serialize them instead.
- Replace `validate_args` with a Pydantic model per tool (`model_validate`) and compare the error messages the model receives.
