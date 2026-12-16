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
