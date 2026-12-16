"""Offline executable API profile. Structural receipts do not authenticate a write."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent
PROFILE = json.loads((ROOT / "api-contracts.schema.json").read_text(encoding="utf-8"))
BASE = {"registry": "api-registry", "query": "nl-api-query", "result": "api-action-result"}


def _validate(kind, value):
    json.dumps(value, allow_nan=False)
    base = ROOT.parent / "schemas" / (BASE[kind] + ".schema.json")
    for schema in (json.loads(base.read_text(encoding="utf-8")),
                   {"$defs": PROFILE["$defs"], "$ref": "#/$defs/" + kind}):
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(value)


def validate_registry(document):
    """Index by operation and surface. Only explicit, unambiguous bindings qualify."""
    _validate("registry", document)
    services = {s["id"] for s in document["services"]}
    if len(services) != len(document["services"]):
        raise ValueError("Duplicate service")
    index, signatures = {}, {}
    for ep in document["endpoints"]:
        key = (ep["id"], ep["protocol"])
        if key in index or ep["service"] not in services:
            raise ValueError("Duplicate binding or undeclared service")
        mcp = ep.get("mcp", {})
        if "tool" in mcp and "name" in mcp and mcp["tool"] != mcp["name"]:
            raise ValueError("Conflicting MCP tool identifiers")
        parameters = ep.get("parameters", [])
        names = {p["name"] for p in parameters}
        if len(parameters) != len(names) or any(not name.strip() for name in names):
            raise ValueError("Ambiguous parameters")
        signature = (ep["readOnly"], sorted(ep.get("roles", [])),
                     sorted(ep.get("effects", [])), ep.get("requiresConfirmation", False),
                     {p["name"]: (p["type"], p["required"], p.get("enum")) for p in parameters})
        if signatures.setdefault(ep["id"], signature) != signature:
            raise ValueError("Different semantics across surfaces")
        index[key] = ep
    return index


def validate_query(document, registry, *, protocol):
    """An unplanned question is valid. Every supplied action must be fully typed."""
    _validate("query", document)
    index = validate_registry(registry)
    for action in document.get("plan", {}).get("actions", []):
        ep = index.get((action["endpointId"], protocol))
        if ep is None:
            raise ValueError("Undeclared operation or transport")
        fields = ep.get("parameters", [])
        properties = {p["name"]: {k: p[k] for k in ("type", "enum") if k in p} for p in fields}
        Draft202012Validator({
            "type": "object", "properties": properties, "additionalProperties": False,
            "required": [p["name"] for p in fields if p["required"]],
        }).validate(action["parameters"])


def validate_result(document, registry):
    """Compare reported effect with host registry before accepting a receipt."""
    _validate("result", document)
    ep = validate_registry(registry).get((document["endpointId"], document["protocol"]))
    if ep is None or document["effect"] != ("read" if ep["readOnly"] else "write"):
        raise ValueError("Operation or effect mismatch")
