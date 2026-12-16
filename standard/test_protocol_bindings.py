"""One operation across discovery, persistence and inert compilation."""

import json
from pathlib import Path

import pytest

from standard.nl_api_models import ApiRegistry
from standard.semantic_adapter import api_contracts, compile_api


def manifest(protocol, **bindings):
    return {
        "schema": "wellmanifest.api-registry/v1",
        "version": "1.0.0",
        "services": [{"id": "quality", "name": "Quality", "protocol": protocol}],
        "endpoints": [{
            "id": "quality.check", "title": "Check", "service": "quality",
            "readOnly": True, "protocol": protocol, **bindings,
            "parameters": [{"name": "tool", "type": "string", "location": "body", "required": True}],
        }],
    }


@pytest.mark.parametrize("binding", [
    {"tool": "portalhub_resources_list", "readOnlyHint": True},
    {"tool": "quality_check", "name": "quality_check", "server": "quality", "destructiveHint": False},
])
def test_mcp_target_dialects_preserve_metadata_and_digest_binding(binding):
    registry = ApiRegistry.from_dict(manifest("mcp", mcp=binding))
    assert registry.to_dict()["endpoints"][0]["mcp"] == binding
    effects = {"quality.check": ["read"]}
    before = api_contracts(registry, effects)[0]["digest"]
    registry.endpoints[0].mcp.update(tool="other", name="other")
    assert before != api_contracts(registry, effects)[0]["digest"]
    assert api_contracts(registry, {}) == []


@pytest.mark.parametrize("binding", [
    {"name": "one", "tool": "two"}, {"name": "one", "tool": None},
    {"name": None, "tool": "one"}, {"tool": "not valid"}, {"tool": 1},
    {"tool": "one", "server": " "}, {"tool": "one", "server": []},
    {"tool": "one", "readOnlyHint": 1}, {"tool": "one", "destructiveHint": "false"},
    {"tool": "one", "outputSchema": []},
])
def test_invalid_mcp_aliases_and_hints(binding):
    with pytest.raises(ValueError):
        ApiRegistry.from_dict(manifest("mcp", mcp=binding))


def test_conflicting_target_after_load_is_rejected_at_compile_boundary():
    registry = ApiRegistry.from_dict(manifest("mcp", mcp={"tool": "quality_check"}))
    registry.endpoints[0].mcp["name"] = "other"
    with pytest.raises(ValueError, match="Conflicting"):
        api_contracts(registry, {"quality.check": ["read"]})


def test_transport_roundtrip_keeps_policy_and_detaches_input():
    raw = manifest(
        "mcp", mcp={"name": "quality_check", "inputSchema": {"type": "object"}},
        uri={"uri": "proc://quality/check", "ephemeral": True, "allowedRoles": ["operator"]},
        a2a={"agentCard": "/agent.json", "skill": "check", "dataPart": False},
    )
    registry = ApiRegistry.from_dict(raw)
    exported = registry.to_dict()
    for key in ("mcp", "a2a", "uri"):
        assert exported["endpoints"][0][key] == raw["endpoints"][0][key]
    assert ApiRegistry.from_dict(exported).to_dict() == exported
    raw["endpoints"][0]["uri"]["allowedRoles"].clear()
    exported["endpoints"][0]["uri"]["allowedRoles"].clear()
    assert registry.endpoints[0].uri["allowedRoles"] == ["operator"]
    schema = Path(__file__).parents[1] / "schemas/api-registry.schema.json"
    pytest.importorskip("jsonschema").validate(registry.to_dict(), json.loads(schema.read_text()))


@pytest.mark.parametrize(("protocol", "value"), [
    ("mcp", None), ("mcp", {"name": "tool / invalid"}), ("mcp", {"name": "x", "inputSchema": []}),
    ("uri", {"uri": "proc:///check"}), ("uri", {"uri": "proc://test/a", "ephemeral": "false"}),
    ("a2a", {"agentCard": "/card", "skill": ""}),
])
def test_bad_bindings(protocol, value):
    with pytest.raises(ValueError):
        ApiRegistry.from_dict(manifest(protocol, **{protocol: value}))


def test_unbound_discovery_cannot_compile_and_target_changes_digest():
    registry = ApiRegistry.from_dict(manifest("mcp"))
    effects = {"quality.check": ["read"]}
    with pytest.raises(ValueError):
        api_contracts(registry, effects)
    registry.endpoints[0].mcp = {"name": "check"}
    original = api_contracts(registry, effects)[0]["digest"]
    registry.endpoints[0].mcp["name"] = "other"
    assert original != api_contracts(registry, effects)[0]["digest"]


@pytest.mark.parametrize(("protocol", "binding"), [
    ("mcp", {"name": "quality_check"}),
    ("mcp", {"tool": "quality_check", "readOnlyHint": True}),
    ("uri", {"uri": "proc://quality/check"}),
    ("a2a", {"agentCard": "/card", "skill": "check"}),
])
def test_compiled_plan_remains_inert(protocol, binding):
    runtime = pytest.importorskip("dockuri_nl")
    registry = ApiRegistry.from_dict(manifest(protocol, **{protocol: binding}))
    effects = {"quality.check": ["read"]}
    eligible = runtime.eligible_contracts(api_contracts(registry, effects), ["read"])[0]
    plan = {"schema": runtime.PROFILE, "status": "ok", "plan": {
        "kind": "call", "operation": eligible["uri"], "arguments": {"tool": "regix"},
        "digest": eligible["contract_digest"],
    }}
    result = compile_api(registry, plan, effects, ["read"])
    assert result["executed"] is False
    assert result["calls"][0]["binding"] == binding


@pytest.mark.parametrize("value", [None, "false", 0, 1, [], {}])
def test_import_requires_an_explicit_read_only_boolean(value):
    raw = manifest("cli", cli={"commandTemplate": "quality check"})
    raw["endpoints"][0]["readOnly"] = value
    with pytest.raises(ValueError, match="readOnly"):
        ApiRegistry.from_dict(raw)


def test_missing_effect_flag_never_grants_read_only():
    raw = manifest("cli", cli={"commandTemplate": "quality check"})
    del raw["endpoints"][0]["readOnly"]
    with pytest.raises(ValueError, match="readOnly"):
        ApiRegistry.from_dict(raw)
    for value in (False, True):
        raw["endpoints"][0]["readOnly"] = value
        assert ApiRegistry.from_dict(raw).endpoints[0].readOnly is value


def test_cli_policy_round_trip_and_host_boundary():
    raw = manifest("cli", cli={"commandTemplate": "quality check"},
                   effects=["read"], requiresConfirmation=True)
    registry = ApiRegistry.from_dict(raw)
    raw["endpoints"][0]["effects"].append("write")
    exported = registry.to_dict()["endpoints"][0]
    assert exported["effects"] == ["read"]
    assert exported["requiresConfirmation"] is True
    assert api_contracts(registry, {}) == []
    with pytest.raises(ValueError, match="confirmation"):
        api_contracts(registry, {"quality.check": ["read"]})
    ep = registry.endpoints[0]
    ep.requiresConfirmation = False
    assert registry.to_dict()["endpoints"][0]["requiresConfirmation"] is False
    with pytest.raises(ValueError, match="effects"):
        api_contracts(registry, {"quality.check": ["write"]})
    api_contracts(registry, {"quality.check": ["read"]})
    ep.effects.append("write")
    with pytest.raises(ValueError):
        registry.to_dict()


@pytest.mark.parametrize("policy", [
    {"effects": None}, {"effects": "read"}, {"effects": [False]}, {"effects": [" "]},
    {"effects": ["write"]}, {"effects": ["read", "write"]}, {"effects": []},
    {"requiresConfirmation": None}, {"requiresConfirmation": "false"},
    {"requiresConfirmation": 0},
])
def test_invalid_cli_policy_is_never_silently_removed(policy):
    with pytest.raises(ValueError):
        ApiRegistry.from_dict(manifest("cli", cli={"commandTemplate": "quality check"}, **policy))
