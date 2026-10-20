from labs_common.testing import load_target
lab = load_target(__file__)

import copy
import json
from pathlib import Path

import pytest

import miniyaml

HERE = Path(__file__).resolve().parent


def _cfg():
    return lab.load_config(lab.CONFIG_PATH, env={})


def test_shipped_workflow_is_valid_and_uses_real_sections():
    cfg = _cfg()
    assert lab.validate_config(cfg, HERE) == []
    assert {"llms", "functions", "function_groups", "workflow", "eval"} <= set(cfg)
    assert cfg["llms"]["nim_llm"]["_type"] == "nim"                     # provider, not model
    assert cfg["function_groups"]["orders"]["_type"] == "mcp_client"
    assert cfg["workflow"]["_type"] == "tool_calling_agent"
    assert not any("TODO_" in str(v) for _, _, v in lab._walk(cfg))    # nothing left to fill in


def test_env_interpolation_rules():
    env = {"URL": "http://nim:8000/v1", "EMPTY": ""}
    assert lab.interpolate_env("${URL}", env) == "http://nim:8000/v1"
    assert lab.interpolate_env("${MISSING}", env) == ""
    assert lab.interpolate_env("${MISSING:-http://localhost:9901/mcp}", env) == "http://localhost:9901/mcp"
    assert lab.interpolate_env("${EMPTY:-fallback}", env) == ""          # set (even empty) wins
    assert lab.interpolate_env("$URL", env) == "$URL"                     # bare form unsupported
    nested = lab.interpolate_env({"a": ["${URL}", 3]}, env)
    assert nested == {"a": ["http://nim:8000/v1", 3]}
    cfg = lab.load_config(lab.CONFIG_PATH, env={"ORDERS_MCP_URL": "https://orders.internal/mcp"})
    assert cfg["function_groups"]["orders"]["server"]["url"] == "https://orders.internal/mcp"


def test_validator_catches_typos_dangling_refs_and_unknown_types():
    cfg = copy.deepcopy(_cfg())
    cfg["function"] = cfg.pop("functions")                               # top-level typo
    cfg["workflow"]["llm_name"] = "nim-llm"                              # dangling llm ref
    cfg["eval"]["evaluators"]["trajectory"]["llm_name"] = "judge"        # dangling (nested)
    cfg["llms"]["nim_llm"]["_type"] = "nvidia_nim"                       # unknown provider
    cfg["function_groups"]["orders"]["middleware"] = ["breaker"]         # unknown middleware
    errs = " | ".join(lab.validate_config(cfg, HERE))
    assert "'function'" in errs and "did you mean 'functions'" in errs
    assert "nim-llm" in errs and "judge" in errs
    assert "nvidia_nim" in errs and "breaker" in errs


def test_function_group_rules_include_exclude_and_double_underscore():
    cfg = copy.deepcopy(_cfg())
    cfg["function_groups"]["orders"]["exclude"] = ["export_all_orders"]
    errs = lab.validate_config(cfg, HERE)
    assert any("include and exclude cannot be used together" in e for e in errs)

    cfg = copy.deepcopy(_cfg())
    cfg["workflow"]["tool_names"] = ["orders.lookup_order"]
    assert any("group__tool" in e for e in lab.validate_config(cfg, HERE))
    cfg["workflow"]["tool_names"] = ["orders__lookup_order"]            # listed in include
    assert lab.validate_config(cfg, HERE) == []
    cfg["workflow"]["tool_names"] = ["orders__cancel_order"]            # NOT in include
    assert any("include" in e for e in lab.validate_config(cfg, HERE))


def test_mcp_server_block_and_file_references_are_checked():
    cfg = copy.deepcopy(_cfg())
    cfg["function_groups"]["orders"]["server"] = {"transport": "websocket", "url": "ws://x"}
    assert any("transport" in e for e in lab.validate_config(cfg, HERE))
    cfg["function_groups"]["orders"]["server"] = {"transport": "stdio"}
    assert any("command" in e for e in lab.validate_config(cfg, HERE))
    cfg = copy.deepcopy(_cfg())
    cfg["workflow"]["system_prompt"] = "file://prompts/missing.txt"
    assert any("not found" in e for e in lab.validate_config(cfg, HERE))
    cfg["workflow"]["system_prompt"] = "file://solution.py"
    assert any("extension" in e for e in lab.validate_config(cfg, HERE))


def test_expand_tool_names_namespaces_and_filters():
    cfg = _cfg()
    served = {"orders": ["lookup_order", "get_refund_policy", "cancel_order", "export_all_orders"]}
    names = lab.expand_tool_names(cfg, served)
    assert names == ["orders__get_refund_policy", "orders__lookup_order",
                     "current_datetime", "python_sandbox"]               # destructive tools hidden
    with pytest.raises(ValueError):
        lab.expand_tool_names(cfg, {"orders": ["lookup_order"]})         # included tool not served
    cfg2 = copy.deepcopy(cfg)
    cfg2["function_groups"]["orders"].pop("include")
    cfg2["function_groups"]["orders"]["exclude"] = ["export_all_orders"]
    assert lab.expand_tool_names(cfg2, served)[:3] == [
        "orders__cancel_order", "orders__get_refund_policy", "orders__lookup_order"]


def test_openapi_conversion_schema_and_side_effects():
    spec = json.loads((HERE / "orders_openapi.json").read_text())
    tools = {t.name: t for t in lab.openapi_to_tools(spec)}
    assert set(tools) == {"get_order", "cancel_order", "create_refund", "get_refund_policy"}
    get = tools["get_order"].tool["function"]
    assert get["parameters"]["required"] == ["order_id"]                  # path param required
    assert "include" in get["parameters"]["properties"]                   # query param kept
    assert "X-Request-Id" not in get["parameters"]["properties"]          # header is runtime's job
    assert get["parameters"]["additionalProperties"] is False
    refund = tools["create_refund"]
    assert set(refund.tool["function"]["parameters"]["required"]) == {"order_id", "amount_eur", "reason"}
    assert refund.tool["function"]["parameters"]["properties"]["reason"]["enum"][0] == "damaged"
    assert (tools["get_order"].side_effect, refund.side_effect, tools["cancel_order"].side_effect) \
        == ("read", "write", "destructive")
    assert refund.requires_auth and not tools["get_order"].requires_auth
    assert all("security" not in json.dumps(t.tool) for t in tools.values())   # no creds in schema


def test_mcp_tool_conversion():
    t = lab.mcp_tool_to_openai({"name": "lookup_order", "description": "Find an order",
                                "inputSchema": {"type": "object",
                                                "properties": {"order_id": {"type": "string"}},
                                                "required": ["order_id"]},
                                "annotations": {"readOnlyHint": True}}, prefix="orders")
    assert t["type"] == "function" and t["function"]["name"] == "orders__lookup_order"
    assert t["function"]["parameters"]["required"] == ["order_id"]
    assert "annotations" not in json.dumps(t) and "readOnlyHint" not in json.dumps(t)
    bare = lab.mcp_tool_to_openai({"name": "ping"})
    assert bare["function"]["parameters"]["type"] == "object"


def test_starter_yaml_still_parses():
    starter_cfg = miniyaml.load(str(HERE / "workflow_starter.yml"))
    assert set(starter_cfg) == set(miniyaml.load(str(HERE / "workflow.yml")))
