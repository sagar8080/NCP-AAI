---
id: D02-LAB04
title: "NeMo Agent Toolkit workflow config + OpenAPI/MCP tool wrapping"
subtopics: [D2.6, D2.7, D2.12]
minutes: 50
live: optional
---
# Lab 4 · NeMo Agent Toolkit workflow config + OpenAPI/MCP tool wrapping

## Goal

Write a real NeMo Agent Toolkit `workflow.yml` for an order-support agent. It uses a NIM LLM, an `mcp_client` function group, a sandboxed `code_execution` function, `timeout` and `circuit_breaker` middleware, a `tool_calling_agent` workflow and an `eval` section. Then build a **structural validator** that catches the common mistakes, so you can check the config without installing `nat`. Some are schema errors `nat validate` rejects (unknown sections, unregistered `_type`, `include`+`exclude`). Others only surface when the workflow is *built* by `nat run`/`serve`/`eval` (dangling `llm_name`, unknown `tool_names`). Finally, implement the two conversions that turn existing services into tools: **MCP `tools/list` entry → tool definition** and **OpenAPI operation → tool definition** with side-effect classification.

Files: `workflow.yml` (reference), `workflow_starter.yml` (yours to fill), `prompts/support_system.txt` (loaded through `file://`), `eval_data.json` (the `nat eval` dataset), `orders_openapi.json` (the API to wrap), and `miniyaml.py` (a provided tiny YAML loader so tests need no PyYAML).

## Exam mapping

- D2.6: section names (`llms`, `embedders`, `functions`, `function_groups`, `middleware`, `workflow`, `eval`), `_type` names a provider or implementation (not a model), references by name, `${VAR:-default}` interpolation, and what `nat validate / run / serve / eval / mcp serve` each do.
- D2.7: agents are functions, and the toolkit wraps framework code rather than replacing it (see Lesson 5 for `framework_wrappers` and `builder.get_llm(..., wrapper_type=...)`).
- D2.12: MCP client config (`transport`, `url`/`command`, `include` allow-list), `group__tool` naming, curated OpenAPI → tools, header/credential parameters stay out of the schema, and side effects are classified by HTTP method.

## Setup

```bash
cd course && pip install -r labs_common/requirements.txt
cd D02-agent-development/labs/lab04_nat_workflow
```

## Steps

0. **TODO 0, `workflow_starter.yml`**: replace every `TODO_*` value (LLM provider, circuit-breaker middleware type, MCP function-group type, MCP transport, native tool-calling agent type, the group name in `tool_names`, the judge LLM name). Use Lesson 5 and compare with `nat info components` if you have `nat` installed.
1. **TODO 1, `interpolate_env`**: `${VAR}` → value or `""`. `${VAR:-default}` → value if set, else the default. Bare `$VAR` stays unchanged. Apply recursively.
2. **TODO 2, `validate_config`**: return error strings for:
   - unknown top-level sections, with a did-you-mean suggestion
   - a missing or unknown workflow `_type`, and components without `_type` or with unknown `_type`
   - dangling `llm_name` / `embedder_name` / `middleware` references anywhere in the tree
   - `tool_names` entries that are not a function, a group or an `include`d `group__tool`
   - `include` together with `exclude`
   - a bad `mcp_client` server block
   - `file://` references with a disallowed extension or a missing file
3. **TODO 3, `expand_tool_names`**: the names the agent actually sees. Groups expand to `group__tool` (the `include` list, or everything discovered minus `exclude`), sorted. Raise if an included tool isn't served.
4. **TODO 4, `mcp_tool_to_openai`**: map `{name, description, inputSchema}` to a function tool, optionally prefixed `group__`. Don't forward `annotations` (they are untrusted hints).
5. **TODO 5, `openapi_to_tools`**: `operationId` → snake_case name. Path and query params become properties (path params always required). Header params are dropped. The JSON body is merged. Side effect: GET/HEAD = read, DELETE = destructive, else write. Record `requires_auth` from `security`. Credentials never become arguments.

## Run & grade

```bash
cd course
LAB_TARGET=starter python -m pytest D02-agent-development/labs/lab04_nat_workflow   # validates YOUR workflow_starter.yml
python -m pytest D02-agent-development/labs/lab04_nat_workflow
cd D02-agent-development/labs/lab04_nat_workflow && PYTHONPATH=../../.. python solution.py
```

The demo validates the shipped config, shows the tools the agent will see (`orders__lookup_order`, `orders__get_refund_policy`, with the destructive `cancel_order` and `export_all_orders` filtered out by `include`), prints the errors for a deliberately broken config, and converts the OpenAPI spec and one MCP tool.

## Live mode

Two optional extras run automatically when available:

- If the `nat` CLI is installed (`pip install "nvidia-nat[langchain,mcp]"`), the demo also runs `nat validate --config_file workflow.yml` and prints the result. Compare its messages with your validator's. The real validator loads the config against the toolkit's schema: it rejects unknown top-level sections and bad field types, but misspelled keys inside a component can be ignored silently, and it does not resolve cross-references. Try a dangling `llm_name`: `nat validate` passes, and `nat run` fails at build time.
- If `NVIDIA_API_KEY` or `NIM_BASE_URL` is set, the read-only OpenAPI tools are sent to a NIM with "What's the refund window in the EU?". Check that it picks `get_refund_policy` with `region: "EU"`.

Going further with a real toolkit install. The builder instantiates every component, so `run`, `serve`, `mcp serve` and `eval` need the configured orders MCP server and Piston sandbox to be reachable, and `validate` does not:

```bash
nat info components -t function_group -q mcp_client        # the real config fields
nat mcp serve --config_file workflow.yml --tool_names current_datetime   # serve a tool (:9901/mcp)
nat mcp client tool list --url http://localhost:9901/mcp   # inspect it as a client
nat run --config_file workflow.yml --input "Where is order A1234?"
nat eval --config_file workflow.yml                        # runs eval_data.json through the workflow
```

## Checkpoints

1. Why does `include: [lookup_order, get_refund_policy]` matter for safety when the orders MCP server also serves `cancel_order`?
2. What is the difference between `_type: nim` under `llms` and `model_name`? What would `_type: meta/llama-3.3-70b-instruct` produce?
3. Why is `X-Request-Id` (a header) excluded from the tool schema, and where should the `refunds:write` OAuth scope come from?
4. Which command would you give an IDE team to consume this agent's tools, and which to a web team calling a REST endpoint?

## Stretch goals

- Scaffold a real plugin with `nat workflow create support_tools`, register a `ticket_triage` function (`FunctionBaseConfig` subclass + `@register_function`), add it under `functions:` and to `extra_types` in your validator.
- Add `base:` inheritance: write `workflow.dev.yml` that overrides only `llms.nim_llm.temperature`, and teach `load_config` to merge the base file first.
- Extend `openapi_to_tools` to skip operations tagged `x-agent-exclude: true`, and produce MCP-style annotations (`readOnlyHint`, `destructiveHint`) from the side-effect class for a server you would publish.

## Sources for the config keys

NeMo Agent Toolkit docs: Workflow Configuration, Function Groups, MCP Client, MCP Server, Middleware, Tool Calling Agent, Code Execution and CLI reference (https://docs.nvidia.com/nemo/agent-toolkit/latest/), and the `nvidia_nat_core` / `nvidia_nat_mcp` / `nvidia_nat_langchain` sources in https://github.com/NVIDIA/NeMo-Agent-Toolkit.
