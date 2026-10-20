from labs_common.testing import load_target
lab = load_target(__file__)

import json

import pytest
from nim_fakes import FakeClock, FakeNIM

SCHEMA = {"type": "object",
          "properties": {"intent": {"type": "string", "enum": ["claim_status", "billing", "other"]},
                         "priority": {"type": "integer"}},
          "required": ["intent", "priority"]}
MSGS = [{"role": "system", "content": "You triage insurance requests."},
        {"role": "user", "content": "Where is claim 42?"}]


def make(nim, **kw):
    clock = FakeClock()
    return lab.NIMClient(nim, sleep=clock.sleep, clock=clock.clock, **kw), clock


def test_readiness_polls_with_capped_exponential_backoff():
    nim = FakeNIM(ready_after=5, connection_errors=1)
    client, clock = make(nim)
    waited = client.wait_until_ready(timeout_s=600, initial_poll_s=1, max_poll_s=4)
    assert clock.sleeps == [1, 2, 4, 4, 4, 4]           # first poll is a connection error, then 5x 503
    assert waited == sum(clock.sleeps)
    assert all(p == "/v1/health/ready" for _, p, _ in nim.requests)   # readiness, not liveness


def test_readiness_times_out_instead_of_hanging():
    client, clock = make(FakeNIM(ready_after=10_000))
    with pytest.raises(lab.NIMNotReady):
        client.wait_until_ready(timeout_s=60, initial_poll_s=1, max_poll_s=8)
    assert clock.now <= 60


def test_lora_adapter_is_selected_by_model_name():
    client, _ = make(FakeNIM())
    models = client.list_models()
    assert [m.id for m in models if m.is_adapter] == ["llama3-8b-claims-lora", "llama3-8b-billing-lora"]
    assert client.resolve_model() == "meta/llama-3.1-8b-instruct"
    assert client.resolve_model("llama3-8b-billing-lora") == "llama3-8b-billing-lora"
    with pytest.raises(lab.UnknownModel):
        client.resolve_model("llama3-8b-legal-lora")
    assert client.resolve_model("llama3-8b-legal-lora", strict=False) == "meta/llama-3.1-8b-instruct"


def test_guided_json_placement_nvext_vs_top_level():
    nv, _ = make(FakeNIM(), guided_style="nvext")
    top, _ = make(FakeNIM(), guided_style="top_level")
    p1 = nv.build_chat_payload("m", MSGS, schema=SCHEMA)
    p2 = top.build_chat_payload("m", MSGS, schema=SCHEMA)
    assert p1["nvext"]["guided_json"] == SCHEMA and "guided_json" not in p1
    assert p2["guided_json"] == SCHEMA and "nvext" not in p2
    for p in (p1, p2):
        assert "response_format" not in p            # json_object mode would allow any JSON
    assert "guided_json" not in top.build_chat_payload("m", MSGS)


def test_reasoning_toggle_uses_the_family_mechanism():
    client, _ = make(FakeNIM())
    v1 = client.build_chat_payload("m", MSGS, reasoning=True, family="llama-nemotron-v1")
    assert v1["messages"][0] == {"role": "system", "content": "detailed thinking on"}
    assert v1["messages"][1]["content"].startswith("You triage insurance requests.")   # moved to user turn
    assert MSGS[0]["content"] == "You triage insurance requests."                        # caller's list untouched
    tags = client.build_chat_payload("m", MSGS, reasoning=False, family="nemotron-think-tags")
    assert tags["messages"][0]["content"] == "/no_think"
    n3 = client.build_chat_payload("m", MSGS, reasoning=False, family="nemotron-3")
    assert n3["chat_template_kwargs"] == {"enable_thinking": False}
    assert n3["messages"][0]["content"] == "You triage insurance requests."
    with pytest.raises(ValueError):
        client.build_chat_payload("m", MSGS, reasoning=True, family="gpt-x")


def test_chat_retries_transient_errors_but_not_caller_errors():
    nim = FakeNIM(chat_failures=[503, 429], chat_handler=lambda p: "fine")
    client, clock = make(nim)
    res = client.chat("meta/llama-3.1-8b-instruct", MSGS)
    assert res.content == "fine" and res.attempts == 3
    assert len(clock.sleeps) == 2 and clock.sleeps[1] > clock.sleeps[0]
    bad, clock2 = make(FakeNIM())
    with pytest.raises(lab.NIMError) as e:
        bad.chat("no-such-model", MSGS)
    assert e.value.status == 404 and clock2.sleeps == []


def test_schema_output_is_parsed_and_validated():
    ok, _ = make(FakeNIM(chat_handler=lambda p: json.dumps({"intent": "billing", "priority": 1})))
    assert ok.chat("meta/llama-3.1-8b-instruct", MSGS, schema=SCHEMA).parsed["intent"] == "billing"
    bad, _ = make(FakeNIM(chat_handler=lambda p: json.dumps({"intent": "refund", "priority": 1})))
    with pytest.raises(lab.SchemaViolation):
        bad.chat("meta/llama-3.1-8b-instruct", MSGS, schema=SCHEMA)
    missing, _ = make(FakeNIM(chat_handler=lambda p: json.dumps({"intent": "billing"})))
    with pytest.raises(lab.SchemaViolation):
        missing.chat("meta/llama-3.1-8b-instruct", MSGS, schema=SCHEMA)


def test_rerank_request_shape_and_index_mapping():
    passages = ["office hours", "claims are paid in 30 days", "claim appeals process"]
    nim = FakeNIM(rank_scores={"claims are paid in 30 days": 5.0, "claim appeals process": 1.5,
                               "office hours": -3.0})
    client, _ = make(nim)
    top = client.rerank("how fast are claims paid?", passages, model="rerank", top_n=2)
    assert [i for i, _, _ in top] == [1, 2]
    assert top[0][2] == "claims are paid in 30 days"
    method, path, body = nim.requests[-1]
    assert (method, path) == ("POST", "/v1/ranking")
    assert body["query"] == {"text": "how fast are claims paid?"}
    assert body["passages"][0] == {"text": "office hours"}
