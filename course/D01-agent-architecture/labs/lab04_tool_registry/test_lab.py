from labs_common.testing import load_target
lab = load_target(__file__)

import pytest  # noqa: E402

SE = lab.SideEffect


def fresh():
    store = lab.TicketStore()
    return store, lab.build_registry(store)


def test_side_effect_classes_map_to_mcp_annotations():
    ro = lab.annotations_for(SE.READ_ONLY)
    assert ro["readOnlyHint"] is True and ro["openWorldHint"] is False
    iw = lab.annotations_for(SE.IDEMPOTENT_WRITE)
    assert (iw["readOnlyHint"], iw["destructiveHint"], iw["idempotentHint"]) == (False, False, True)
    nw = lab.annotations_for(SE.NON_IDEMPOTENT_WRITE)
    assert (nw["readOnlyHint"], nw["destructiveHint"], nw["idempotentHint"]) == (False, False, False)
    de = lab.annotations_for(SE.DESTRUCTIVE, open_world=True)
    assert de["destructiveHint"] is True and de["readOnlyHint"] is False and de["openWorldHint"] is True


def test_validate_args_catches_the_mistakes_models_actually_make():
    schema = {"type": "object", "additionalProperties": False, "required": ["ticket_id", "status"],
              "properties": {"ticket_id": {"type": "string", "maxLength": 5},
                             "status": {"type": "string", "enum": ["open", "resolved"]},
                             "priority": {"type": "integer", "minimum": 1}}}
    assert lab.validate_args(schema, {"ticket_id": "T-1", "status": "open"}) == []
    errs = " | ".join(lab.validate_args(schema, {"status": "closed", "urgent": True}))
    assert "missing required argument 'ticket_id'" in errs
    assert "'status' must be one of" in errs
    assert "unexpected argument 'urgent'" in errs
    assert lab.validate_args(schema, {"ticket_id": "T-1", "status": "open", "priority": True})   # bool is not int
    assert lab.validate_args(schema, {"ticket_id": "T-1", "status": "open", "priority": 0})      # minimum
    assert lab.validate_args(schema, {"ticket_id": "T-12345", "status": "open"})                 # maxLength
    assert lab.validate_args(schema, {"ticket_id": 7, "status": "open"})                          # type


def test_tools_list_has_the_mcp_shape():
    _, reg = fresh()
    tools = reg.list_tools()["tools"]
    assert [t["name"] for t in tools] == ["get_ticket", "set_ticket_status", "add_ticket_comment", "delete_ticket"]
    assert set(tools[0]) == {"name", "description", "inputSchema", "annotations"}
    assert tools[3]["annotations"]["destructiveHint"] is True
    assert reg.to_openai_tools()[1]["function"]["parameters"]["properties"]["status"]["enum"] == \
        ["open", "pending", "resolved"]


def test_non_idempotent_write_needs_a_key_and_retries_execute_once():
    store, reg = fresh()
    r = reg.call_tool("add_ticket_comment", {"ticket_id": "T-1", "text": "hi"})
    assert r["isError"] and "idempotency_key required" in r["content"][0]["text"]
    assert store.tickets["T-1"]["comments"] == []
    a = reg.call_tool("add_ticket_comment", {"ticket_id": "T-1", "text": "hi"}, idempotency_key="k1")
    b = reg.call_tool("add_ticket_comment", {"ticket_id": "T-1", "text": "hi"}, idempotency_key="k1")
    assert a == b and not a["isError"]
    assert store.tickets["T-1"]["comments"] == ["hi"]                  # the retry did not duplicate
    reg.call_tool("add_ticket_comment", {"ticket_id": "T-1", "text": "hi"}, idempotency_key="k2")
    assert len(store.tickets["T-1"]["comments"]) == 2                  # a new key is a new operation
    # idempotent writes need no key and are safe to repeat
    for _ in range(2):
        assert not reg.call_tool("set_ticket_status", {"ticket_id": "T-1", "status": "pending"})["isError"]
    assert store.tickets["T-1"]["status"] == "pending"


def test_destructive_tool_is_gated_by_confirmation():
    store, reg = fresh()
    r = reg.call_tool("delete_ticket", {"ticket_id": "T-2"})
    assert r["isError"] and "confirmation required" in r["content"][0]["text"]
    assert "T-2" in store.tickets and "delete_ticket" not in reg.executions
    ok = reg.call_tool("delete_ticket", {"ticket_id": "T-2"}, confirmed=True)
    assert not ok["isError"] and "T-2" not in store.tickets


def test_protocol_errors_vs_tool_execution_errors():
    _, reg = fresh()
    with pytest.raises(lab.ProtocolError) as e1:
        reg.call_tool("drop_database", {})
    assert e1.value.code == -32602
    with pytest.raises(lab.ProtocolError) as e2:
        reg.call_tool("set_ticket_status", {"ticket_id": "T-1", "status": "closed"})
    assert "must be one of" in e2.value.message
    # the tool ran but failed: reported in-band so the model can recover
    r = reg.call_tool("get_ticket", {"ticket_id": "T-404"})
    assert r["isError"] is True and r["content"][0]["text"].startswith("KeyError")


def test_register_rejects_badly_designed_tools():
    _, reg = fresh()
    good_schema = {"type": "object", "properties": {}}
    with pytest.raises(ValueError):
        reg.register(lab.ToolSpec("bad name!", "x", good_schema, SE.READ_ONLY, lambda: 1))
    with pytest.raises(ValueError):
        reg.register(lab.ToolSpec("nodesc", "  ", good_schema, SE.READ_ONLY, lambda: 1))
