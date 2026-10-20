"""Lab 4 (starter): a NeMo Agent Toolkit workflow config, checked structurally without `nat`,
plus the two tool-wrapping conversions agents rely on: MCP tool -> tool definition and
OpenAPI operation -> tool definition (with side-effect classification).

Run the demo:  cd course/D02-agent-development/labs/lab04_nat_workflow && python solution.py
Real check (optional):  pip install "nvidia-nat[langchain,mcp]" && nat validate --config_file workflow.yml
"""
from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Mapping

import miniyaml
from labs_common.llm import get_llm, live_mode

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "workflow_starter.yml"   # TODO 0: fill in every TODO_* value in this file

# Top-level sections of the NeMo Agent Toolkit `Config` model (it forbids unknown keys);
# `base` is the config-inheritance key.
ALLOWED_TOP_LEVEL = {
    "general", "llms", "embedders", "functions", "function_groups", "middleware", "memory",
    "object_stores", "retrievers", "workflow", "eval", "authentication", "optimizer",
    "ttc_strategies", "trainers", "trainer_adapters", "trajectory_builders", "finetuning", "base",
}
# `_type` values verified in the toolkit docs/source. Real registries are larger (plugins add
# more); pass `extra_types` for your own registered components.
KNOWN_TYPES: dict[str, set[str]] = {
    "llms": {"nim", "openai"},
    "embedders": {"nim", "openai"},
    "functions": {"current_datetime", "code_execution", "react_agent", "tool_calling_agent",
                  "rewoo_agent", "reasoning_agent", "router_agent", "sequential_executor",
                  "parallel_executor"},
    "function_groups": {"mcp_client"},
    "middleware": {"timeout", "circuit_breaker", "cache"},
}
COMPONENT_SECTIONS = ("llms", "embedders", "functions", "function_groups", "middleware",
                      "memory", "retrievers", "object_stores")
MCP_TRANSPORTS = {"stdio", "sse", "streamable-http"}
FILE_EXTENSIONS = {".txt", ".md", ".j2", ".jinja2", ".jinja", ".prompt", ".tpl", ".template"}
_ENV = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


# --------------------------------------------------------------------------- loading
def interpolate_env(value: Any, env: Mapping[str, str]) -> Any:
    """Step 1: NeMo Agent Toolkit env interpolation, applied recursively to every string.

    ${VAR}          -> env[VAR], or "" if unset
    ${VAR:-default} -> env[VAR] if set, else "default" (may be empty: ${VAR:-})
    bare $VAR       -> left untouched (not supported by the toolkit)
    """
    # TODO 1: recursively replace ${VAR} and ${VAR:-default} in strings (bare $VAR stays)
    raise NotImplementedError('TODO 1: recursively replace ${VAR} and ${VAR:-default} in strings (bare $VAR stays)')


def load_config(path: Path | str = CONFIG_PATH, env: Mapping[str, str] | None = None) -> dict[str, Any]:
    cfg = miniyaml.load(str(path))
    return interpolate_env(cfg, os.environ if env is None else env)


def _walk(node: Any, path: str = "") -> Iterator[tuple[str, str, Any]]:
    """Yield (path, key, value) for every mapping entry in the config tree."""
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}" if path else k
            yield p, k, v
            yield from _walk(v, p)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")


# --------------------------------------------------------------------------- validation
def validate_config(cfg: dict[str, Any], base_dir: Path | str = HERE,
                    extra_types: Mapping[str, set[str]] | None = None) -> list[str]:
    """Step 2: structural checks for the most common config mistakes.

    Checks 1-3 and 6 are schema errors `nat validate` also reports; 4-5 (references) are only
    resolved by the toolkit when the workflow is BUILT (nat run/serve/eval), so checking them
    here catches them earlier.

    1. unknown top-level section (suggest the closest allowed one)
    2. `workflow` missing or without `_type`
    3. every component in COMPONENT_SECTIONS is a mapping with `_type`; for sections in
       KNOWN_TYPES (+extra_types) the `_type` must be known. The workflow `_type` must be a
       known *functions* type.
    4. references anywhere in the tree: `llm_name` -> llms, `embedder_name` -> embedders,
       `middleware: [..]` -> middleware
    5. `tool_names` of the workflow and of every function: each entry is a function, a function
       group, or `group__fn` where fn is listed in that group's `include`
    6. function groups: `include` and `exclude` together is an error; `mcp_client` needs a valid
       `server.transport`, plus `url` (sse / streamable-http) or `command` (stdio)
    7. `file://` values: allowed extension and the file exists relative to base_dir
    Returns a list of error strings (empty == valid).
    """
    # TODO 2: structural checks: top-level keys, _type, refs, tool_names, include/exclude, mcp server, file://
    raise NotImplementedError('TODO 2: structural checks: top-level keys, _type, refs, tool_names, include/exclude, mcp server, file://')


# --------------------------------------------------------------------------- tool naming
def expand_tool_names(cfg: dict[str, Any], discovered: Mapping[str, list[str]]) -> list[str]:
    """Step 3: the tool names the workflow's agent will actually see.

    * a function name stays as is
    * a function group expands to 'group__tool' for its accessible tools:
      `include` if given (every included tool must be served, else ValueError),
      otherwise all `discovered[group]` minus `exclude`; sorted
    * an explicit 'group__tool' reference stays as is
    Duplicates are removed, first occurrence wins.
    """
    # TODO 3: expand function groups to group__tool (include or discovered minus exclude, sorted)
    raise NotImplementedError('TODO 3: expand function groups to group__tool (include or discovered minus exclude, sorted)')


# --------------------------------------------------------------------------- tool wrapping
def mcp_tool_to_openai(tool: Mapping[str, Any], prefix: str | None = None) -> dict[str, Any]:
    """Step 4: MCP `tools/list` entry {name, description, inputSchema, annotations?} ->
    OpenAI/NIM tool definition. Optional `prefix` namespaces it as 'prefix__name'.
    Annotations are hints from the server and are NOT forwarded to the model."""
    # TODO 4: {name, description, inputSchema} -> {type: function, function: {name, description, parameters}}
    raise NotImplementedError('TODO 4: {name, description, inputSchema} -> {type: function, function: {name, description, parameters}}')


@dataclass
class OpenAPITool:
    name: str
    method: str
    path: str
    side_effect: str          # read | write | destructive
    requires_auth: bool       # the RUNTIME injects credentials; never a tool argument
    tool: dict[str, Any]      # what the model sees


def to_snake(op_id: str) -> str:
    s = re.sub(r"[^0-9a-zA-Z]+", "_", op_id)
    s = re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", s)
    return s.strip("_").lower()[:64]


def openapi_to_tools(spec: Mapping[str, Any]) -> list[OpenAPITool]:
    """Step 5: one tool per operation.

    * name = snake_case(operationId)
    * path + query parameters become properties (header/cookie params are runtime concerns);
      path parameters are always required
    * application/json requestBody properties and `required` are merged in
    * additionalProperties: false; description = summary
    * side effect by method: get/head -> read, delete -> destructive, others -> write
    * requires_auth = operation declares `security`
    """
    # TODO 5: one tool per operation: path+query params, JSON body, required, side effect by method, auth flag
    raise NotImplementedError('TODO 5: one tool per operation: path+query params, JSON body, required, side effect by method, auth flag')


# --------------------------------------------------------------------------- demo
if __name__ == "__main__":
    cfg = load_config(env={})
    problems = validate_config(cfg)
    print(f"workflow.yml: {'VALID' if not problems else problems}")
    print("resolved MCP url:", cfg["function_groups"]["orders"]["server"]["url"])
    served = {"orders": ["lookup_order", "get_refund_policy", "cancel_order", "export_all_orders"]}
    print("agent sees tools:", expand_tool_names(cfg, served))

    broken = json.loads(json.dumps(cfg))
    broken["function"] = broken.pop("functions")
    broken["workflow"]["llm_name"] = "nim-llm"
    broken["function_groups"]["orders"]["exclude"] = ["export_all_orders"]
    broken["workflow"]["tool_names"].append("orders.lookup_order")
    print("\nbroken config errors:")
    for e in validate_config(broken):
        print("  -", e)

    spec = json.loads((HERE / "orders_openapi.json").read_text())
    print("\nOpenAPI -> tools:")
    for t in openapi_to_tools(spec):
        print(f"  {t.name:<18} {t.method:<6} {t.path:<28} side_effect={t.side_effect:<11} "
              f"auth={t.requires_auth} required={t.tool['function']['parameters']['required']}")
    print("MCP -> tool:", mcp_tool_to_openai({"name": "lookup_order", "description": "Find an order",
                                               "inputSchema": {"type": "object", "properties": {
                                                   "order_id": {"type": "string"}}},
                                               "annotations": {"readOnlyHint": True}}, prefix="orders"))

    if shutil.which("nat"):                       # optional: the real validator
        r = subprocess.run(["nat", "validate", "--config_file", str(CONFIG_PATH)],
                           capture_output=True, text=True)
        print("\nnat validate exit code:", r.returncode, (r.stdout + r.stderr)[-400:])
    if live_mode():                               # optional: does a real model pick the right tool?
        tools = [t.tool for t in openapi_to_tools(spec) if t.side_effect == "read"]
        reply = get_llm().chat([{"role": "user", "content": "What's the refund window in the EU?"}],
                               tools=tools)
        print("\nlive tool choice:", [(c.name, c.arguments) for c in reply.tool_calls] or reply.content)
