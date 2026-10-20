"""Lab 4 (solution): a NeMo Agent Toolkit workflow config, checked structurally without `nat`,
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
CONFIG_PATH = HERE / "workflow.yml"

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
    if isinstance(value, str):
        return _ENV.sub(lambda m: env[m.group(1)] if m.group(1) in env
                        else (m.group(2) if m.group(2) is not None else ""), value)
    if isinstance(value, dict):
        return {k: interpolate_env(v, env) for k, v in value.items()}
    if isinstance(value, list):
        return [interpolate_env(v, env) for v in value]
    return value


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
    errors: list[str] = []
    types = {k: set(v) for k, v in KNOWN_TYPES.items()}
    for k, v in (extra_types or {}).items():
        types.setdefault(k, set()).update(v)

    for key in cfg:                                                          # 1
        if key not in ALLOWED_TOP_LEVEL:
            near = difflib.get_close_matches(key, sorted(ALLOWED_TOP_LEVEL), n=1)
            errors.append(f"unknown top-level section '{key}'"
                          + (f" (did you mean '{near[0]}'?)" if near else ""))

    wf = cfg.get("workflow")                                                 # 2
    if not isinstance(wf, dict) or "_type" not in wf:
        errors.append("workflow: missing section or missing _type")
    elif wf["_type"] not in types["functions"]:
        errors.append(f"workflow: unknown _type '{wf['_type']}'")

    for section in COMPONENT_SECTIONS:                                       # 3
        for name, comp in (cfg.get(section) or {}).items():
            if not isinstance(comp, dict) or "_type" not in comp:
                errors.append(f"{section}.{name}: missing _type")
            elif section in types and comp["_type"] not in types[section]:
                errors.append(f"{section}.{name}: unknown _type '{comp['_type']}' "
                              f"(not registered: install its plugin package or fix the spelling)")

    llms, embedders = cfg.get("llms") or {}, cfg.get("embedders") or {}      # 4
    middleware = cfg.get("middleware") or {}
    for path, key, value in _walk(cfg):
        if key == "llm_name" and value not in llms:
            errors.append(f"{path}: llm '{value}' is not defined in llms")
        elif key == "embedder_name" and value not in embedders:
            errors.append(f"{path}: embedder '{value}' is not defined in embedders")
        elif key == "middleware" and isinstance(value, list):
            errors += [f"{path}: middleware '{m}' is not defined" for m in value if m not in middleware]

    functions, groups = cfg.get("functions") or {}, cfg.get("function_groups") or {}   # 5
    owners = [("workflow", wf)] if isinstance(wf, dict) else []
    owners += [(f"functions.{n}", f) for n, f in functions.items() if isinstance(f, dict)]
    for owner, comp in owners:
        for tool in comp.get("tool_names") or []:
            if tool in functions or tool in groups:
                continue
            grp, sep, fn = tool.partition("__")
            if sep and grp in groups:
                if fn not in (groups[grp].get("include") or []):
                    errors.append(f"{owner}.tool_names: '{tool}' must be listed in "
                                  f"function_groups.{grp}.include to be referenced individually")
                continue
            hint = " (function group tools use 'group__tool')" if "." in tool else ""
            errors.append(f"{owner}.tool_names: '{tool}' is not a function or function group{hint}")

    for name, grp in groups.items():                                         # 6
        if not isinstance(grp, dict):
            continue
        if grp.get("include") and grp.get("exclude"):
            errors.append(f"function_groups.{name}: include and exclude cannot be used together")
        if grp.get("_type") == "mcp_client":
            server = grp.get("server") or {}
            transport = server.get("transport")
            if transport not in MCP_TRANSPORTS:
                errors.append(f"function_groups.{name}.server.transport: '{transport}' "
                              f"not one of {sorted(MCP_TRANSPORTS)}")
            elif transport == "stdio" and not server.get("command"):
                errors.append(f"function_groups.{name}.server: stdio transport needs 'command'")
            elif transport != "stdio" and not server.get("url"):
                errors.append(f"function_groups.{name}.server: {transport} transport needs 'url'")

    for path, _key, value in _walk(cfg):                                     # 7
        if isinstance(value, str) and value.startswith("file://"):
            target = Path(base_dir) / value[len("file://"):]
            if target.suffix not in FILE_EXTENSIONS:
                errors.append(f"{path}: file extension '{target.suffix}' not allowed")
            elif not target.is_file():
                errors.append(f"{path}: file not found: {target}")
    return errors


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
    groups = cfg.get("function_groups") or {}
    out: list[str] = []
    for name in cfg["workflow"].get("tool_names") or []:
        if name in groups:
            grp, served = groups[name], list(discovered.get(name, []))
            if grp.get("include"):
                missing = [t for t in grp["include"] if t not in served]
                if missing:
                    raise ValueError(f"function group '{name}' includes tools the server does not "
                                     f"provide: {missing}")
                accessible = grp["include"]
            else:
                accessible = [t for t in served if t not in (grp.get("exclude") or [])]
            out += [f"{name}__{t}" for t in sorted(accessible)]
        else:
            out.append(name)
    return list(dict.fromkeys(out))


# --------------------------------------------------------------------------- tool wrapping
def mcp_tool_to_openai(tool: Mapping[str, Any], prefix: str | None = None) -> dict[str, Any]:
    """Step 4: MCP `tools/list` entry {name, description, inputSchema, annotations?} ->
    OpenAI/NIM tool definition. Optional `prefix` namespaces it as 'prefix__name'.
    Annotations are hints from the server and are NOT forwarded to the model."""
    schema = dict(tool.get("inputSchema") or {"type": "object", "properties": {}})
    schema.setdefault("type", "object")
    name = f"{prefix}__{tool['name']}" if prefix else tool["name"]
    return {"type": "function",
            "function": {"name": name, "description": tool.get("description", ""),
                         "parameters": schema}}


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
    out: list[OpenAPITool] = []
    for path, ops in spec.get("paths", {}).items():
        for method, op in ops.items():
            if method.lower() not in {"get", "head", "post", "put", "patch", "delete"}:
                continue
            props: dict[str, Any] = {}
            required: list[str] = []
            for p in op.get("parameters", []):
                if p.get("in") not in ("path", "query"):
                    continue
                prop = dict(p.get("schema", {}))
                if p.get("description"):
                    prop["description"] = p["description"]
                props[p["name"]] = prop
                if p.get("in") == "path" or p.get("required"):
                    required.append(p["name"])
            body = (op.get("requestBody", {}).get("content", {})
                    .get("application/json", {}).get("schema"))
            if body:
                props.update(body.get("properties", {}))
                required += [r for r in body.get("required", []) if r not in required]
            m = method.lower()
            side = "read" if m in ("get", "head") else "destructive" if m == "delete" else "write"
            name = to_snake(op["operationId"])
            out.append(OpenAPITool(
                name=name, method=m.upper(), path=path, side_effect=side,
                requires_auth=bool(op.get("security")),
                tool={"type": "function", "function": {
                    "name": name, "description": op.get("summary", ""),
                    "parameters": {"type": "object", "properties": props,
                                   "required": required, "additionalProperties": False}}}))
    return out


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
