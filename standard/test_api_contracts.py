import copy

import pytest
from jsonschema import Draft202012Validator, ValidationError

from standard.api_contracts import (
    PROFILE,
    validate_query,
    validate_registry,
    validate_result,
)
from standard.nl_api_models import ApiActionResult, ApiRegistry
from standard.semantic_adapter import api_contracts

BAD = (ValidationError, ValueError)


def sample():
    return {
        "schema": "wellmanifest.api-registry/v1", "version": "1.0.0",
        "services": [{"id": "test", "name": "Test", "protocol": "rest"}],
        "endpoints": [{"id": "change", "service": "test", "title": "Change",
                       "protocol": "rest", "readOnly": False,
                       "rest": {"method": "POST", "path": "/test"},
                       "parameters": [{"name": "count", "type": "integer",
                                       "location": "body", "required": True}]}],
    }


def test_protocol_and_effects():
    Draft202012Validator.check_schema(PROFILE)
    doc = sample()
    assert validate_registry(doc)[("change", "rest")]["readOnly"] is False
    with pytest.raises(ValueError):
        api_contracts(ApiRegistry.from_dict(doc), {"change": ["read"]})
    del doc["endpoints"][0]["rest"]
    with pytest.raises(BAD):
        validate_registry(doc)
    with pytest.raises(ValueError):
        api_contracts(ApiRegistry.from_dict(doc), {"change": ["write"]})


@pytest.mark.parametrize("binding", [{}, {"tool": "a", "name": "b"},
                                      {"name": "x", "readOnlyHint": 1}, {"name": "x y"}])
def test_mcp(binding):
    doc = sample()
    doc["endpoints"][0].update(protocol="mcp", mcp=binding)
    with pytest.raises(BAD):
        validate_registry(doc)


def test_same_operation_requires_same_effect():
    doc = sample()
    ep = copy.deepcopy(doc["endpoints"][0])
    ep.update(protocol="mcp", mcp={"tool": "quality", "name": "quality"})
    doc["endpoints"].append(ep)
    assert len(validate_registry(doc)) == 2
    ep["readOnly"] = True
    with pytest.raises(ValueError):
        validate_registry(doc)


@pytest.mark.parametrize("plan", [{}, {"actions": []}, {"actions": [{"endpointId": "unknown", "parameters": {}}]},
                                   {"actions": [{"endpointId": "change", "parameters": {"count": True}}]}])
def test_query(plan):
    query = {"query": "Zmień", "sessionId": "session"}
    validate_query(query, sample(), protocol="rest")
    with pytest.raises(BAD):
        validate_query(dict(query, plan=plan), sample(), protocol="rest")
    query["plan"] = {"actions": [{"endpointId": "change", "parameters": {"count": 2}}]}
    validate_query(query, sample(), protocol="rest")


@pytest.mark.parametrize("status", ["error", "pending", "reconcile", "invented"])
def test_success(status):
    data = {"success": True, "endpointId": "change", "protocol": "rest", "latencyMs": 1,
                "timestamp": "2026-12-16T00:00:00Z"}
    with pytest.raises(ValueError):
        ApiActionResult(**data, status=status)
    result = dict(ApiActionResult(**data).to_dict(), effect="write")
    for bad in (result, dict(result, status=status), dict(result, effect="read")):
        with pytest.raises(BAD):
            validate_result(bad, sample())
    validate_result(dict(result, verified=True, receipt="receipt:test"), sample())
    validate_result(dict(result, success=False, status="pending"), sample())


@pytest.mark.parametrize("policy", [
    {"requiresConfirmation": "true"}, {"effects": []},
    {"effects": ["read"]}, {"effects": ["pure"]}, {"effects": 1},
])
def test_invalid_write_declaration(policy):
    doc = sample()
    doc["endpoints"][0].update(policy)
    with pytest.raises(BAD):
        validate_registry(doc)


def test_same_operation_requires_consistent_confirmation_and_effects():
    doc = sample()
    original = doc["endpoints"][0]
    original.update(effects=["write"], requiresConfirmation=True)
    other = copy.deepcopy(original)
    other.update(protocol="mcp", mcp={"tool": "quality"})
    doc["endpoints"].append(other)
    validate_registry(doc)
    other["requiresConfirmation"] = False
    with pytest.raises(ValueError):
        validate_registry(doc)
    other["requiresConfirmation"] = True
    other["effects"] = ["delete"]
    with pytest.raises(ValueError):
        validate_registry(doc)
