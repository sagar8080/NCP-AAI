---
id: D01-LAB04
title: "Tool schema design and an MCP-style tool registry"
subtopics: [D1.10, D1.9, D9.4]
minutes: 50
live: optional
---
# Lab 4 · Tool schema design and an MCP-style tool registry

## Goal
Build a small tool server that behaves like the tools side of an MCP server:
- `tools/list` returns each tool's name, description, `inputSchema` and `annotations`.
- `tools/call` returns `content` plus an `isError` flag.

On top of that, it enforces the policies that tool design implies:
- argument validation;
- a side-effect classification (read-only, idempotent write, non-idempotent write, destructive);
- idempotency keys, so a retried write does not run twice;
- a confirmation gate for destructive tools.

## Exam mapping
- **D1.10**: **granularity**. A narrow `set_ticket_status(ticket_id, status∈{open,pending,resolved})` is better than a generic `update_ticket(fields)`: the model picks from an enum and the damage from a bad call is limited.
- **D1.10**: **idempotency**. A retry of "set status to resolved" is harmless. A retry of "add comment" or "charge card" duplicates the action, so it needs an idempotency key that the server deduplicates.
- **D1.10**: **side-effect classification**. The class decides whether a call can be retried automatically, run in parallel, cached, or needs approval.
- **D1.9**: MCP puts tools, resources and prompts on the **server**, which the host's **client** discovers with `tools/list`. The spec separates two kinds of error:
  - **protocol errors** (a JSON-RPC error, e.g. unknown tool or invalid arguments);
  - **tool execution errors**, returned inside the result with `isError: true` so the model can see them and recover.

  `ToolAnnotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) are *hints*. Clients must treat them as untrusted unless the server is trusted.
- **D9.4**: least privilege and confirmation for destructive actions.
- NeMo Agent Toolkit can consume MCP tools with an `mcp_client` function group (`server.transport: streamable-http | sse | stdio`, plus `include`/`exclude` and `tool_overrides`). It can publish a workflow's functions as MCP tools with `nat mcp serve`.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `annotations_for`**: map each `SideEffect` to the four MCP hints, following the table in the docstring.
2. **TODO 2 `validate_args`**: validate the arguments against a flat JSON Schema.
   - Check `required`, `type`, `enum`, `minimum`, `maxLength` and `additionalProperties: false`.
   - Return readable error strings, because the model has to fix its call from them.
   - Watch for the Python trap: `True` is an `int`, but it must not pass as an integer.
3. **TODO 3 `list_tools`**: return the `tools/list` result shape.
4. **TODO 4 `call_tool`**: apply the checks in this order. The order matters because nothing unsafe may run before the checks.
   1. An unknown tool raises `ProtocolError`.
   2. Invalid arguments raise `ProtocolError`.
   3. A destructive tool that is not confirmed returns `isError` and does not run.
   4. A non-idempotent write without a key returns `isError`.
   5. A key that has already been used returns the cached result.
   6. Otherwise execute the tool. If it raises, return `isError` with the exception type and message.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D01-agent-architecture/labs/lab04_tool_registry
python -m pytest D01-agent-architecture/labs/lab04_tool_registry
cd D01-agent-architecture/labs/lab04_tool_registry && PYTHONPATH=../../.. python solution.py
```

## Live mode
With `NVIDIA_API_KEY` or a local `NIM_BASE_URL` set, the last part of the demo gives the four tools, in OpenAI format, to a real model and asks it to resolve a ticket. Try other prompts:
- "Delete ticket T-2". The model gets the "confirmation required" error. Does it ask the user, or retry blindly?
- "Close T-1". `closed` is not in the enum. Does the model recover from the protocol error by choosing `resolved`?

## Checkpoints
1. Why is "unknown tool" a protocol error, but "ticket not found" an in-band `isError` result?
2. An agent retries `add_ticket_comment` after a timeout, but the first call actually succeeded. Without an idempotency key, what happens? Where should the key come from so that retries of the *same* logical action share it?
3. A third-party MCP server marks its `wipe_bucket` tool `readOnlyHint: true`. What should your client do with that hint?
4. Why is `set_ticket_status` safe to run in parallel and retry automatically, while `delete_ticket` is neither?

## Stretch goals
- Add `outputSchema` and `structuredContent` to results, as the 2025-06-18 MCP spec allows, and validate outputs.
- Wrap the registry in a real JSON-RPC 2.0 request handler (`{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{…}}`).
- Add per-tool **scopes** (for example `tickets:read`, `tickets:write`) and a caller token, and refuse calls outside the caller's scopes (D9.4, least privilege).
