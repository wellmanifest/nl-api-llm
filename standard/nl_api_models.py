"""Domain models, protocols, and bounded regular-file/JSON I/O for wellmanifest/nl-api-llm."""

from __future__ import annotations

import errno
import json
import math
import os
import re
import stat
import sys
import tempfile
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_JSON_DEPTH = 64

__all__ = [
    "MAX_FILE_BYTES", "MAX_JSON_DEPTH", "_INTENT_TRIGGERS",
    "ApiActionResult", "ApiEndpoint", "ApiParameter", "ApiRegistry", "ApiService",
    "CliSpec", "InteractionType", "KvmSpec", "MenuBinding", "NLIntent", "ProtocolType", "RestSpec",
    "_check_no_symlink_ancestors", "_check_utf8_str", "_load_intent_triggers", "_out",
    "read_strict_json", "write_atomic_text",
]


def _out(msg: str, stream: Any = None) -> None:
    target = sys.stdout if stream is None else stream
    target.write(f"{msg}\n")


def _check_utf8_str(value: str) -> None:
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("lone UTF-16 surrogate in string is forbidden") from exc


def _check_no_symlink_ancestors(
    path: str | Path, *, include_self: bool = False
) -> Path:
    raw_path = os.fspath(path)
    path_obj = Path(raw_path)
    raw_parts = path_obj.parts if include_self else path_obj.parts[:-1]
    if path_obj.is_absolute():
        cur = Path(path_obj.anchor)
        walk_parts = raw_parts[1:]
    else:
        cwd = Path.cwd()
        if len(cwd.parts) > 2 and cwd.is_symlink():
            raise ValueError(f"symlink ancestor is forbidden: {cwd}")
        for anc in cwd.parents:
            if len(anc.parts) > 2 and anc.is_symlink():
                raise ValueError(f"symlink ancestor is forbidden: {anc}")
        cur = cwd
        walk_parts = raw_parts
    for part in walk_parts:
        if part in ("", "."):
            continue
        cur = cur / part
        if part != ".." and len(cur.parts) > 2 and cur.is_symlink():
            raise ValueError(f"symlink ancestor is forbidden: {cur}")
    abs_path = Path(os.path.abspath(raw_path))
    if include_self and abs_path.is_symlink():
        raise ValueError(f"symlink path is forbidden: {path_obj}")
    if any(anc.is_symlink() for anc in abs_path.parents if len(anc.parts) > 2):
        raise ValueError(f"symlink ancestor is forbidden: {path_obj}")
    return abs_path


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = val
    return obj


def _reject_constant(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r} is forbidden")


def _parse_finite_float(token: str) -> float:
    parsed = float(token)
    if not math.isfinite(parsed):
        raise ValueError(f"non-finite JSON number {token!r} is forbidden")
    return parsed


def _parse_finite_int(token: str) -> int:
    digits = token.removeprefix("-")
    if len(digits) > 309:
        raise ValueError("JSON integer magnitude exceeds finite range")
    parsed = int(token)
    try:
        ok = math.isfinite(float(parsed))
    except OverflowError:
        ok = False
    if not ok:
        raise ValueError("JSON integer magnitude exceeds finite range")
    return parsed


def read_strict_json(path: str | Path, *, max_bytes: int = MAX_FILE_BYTES) -> Any:
    if type(max_bytes) is not int or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    raw_path = os.fspath(path)
    _check_no_symlink_ancestors(raw_path, include_self=False)
    lst = os.lstat(raw_path)
    if stat.S_ISLNK(lst.st_mode):
        raise ValueError(f"symlink JSON input is forbidden: {raw_path}")
    if not stat.S_ISREG(lst.st_mode):
        raise ValueError(f"JSON input must be a regular file: {raw_path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(raw_path, flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError(f"symlink JSON input is forbidden: {raw_path}") from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f"JSON input must be a regular file: {raw_path}")
        if (st.st_dev, st.st_ino) != (lst.st_dev, lst.st_ino):
            raise ValueError(f"JSON input inode changed during open: {raw_path}")
        if st.st_size > max_bytes:
            raise ValueError(f"JSON input exceeds {max_bytes} bytes: {raw_path}")
        chunks = bytearray()
        while True:
            chunk = os.read(fd, min(65536, max_bytes + 1 - len(chunks)))
            if not chunk:
                break
            chunks.extend(chunk)
            if len(chunks) > max_bytes:
                raise ValueError(f"JSON input exceeds {max_bytes} bytes: {raw_path}")
    finally:
        os.close(fd)
    text = bytes(chunks).decode("utf-8")
    _check_utf8_str(text)
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_constant,
            parse_float=_parse_finite_float,
            parse_int=_parse_finite_int,
        )
    except RecursionError as exc:
        raise ValueError(f"JSON nesting depth exceeds {MAX_JSON_DEPTH}") from exc
    stack: list[tuple[Any, int]] = [(parsed, 0)]
    while stack:
        cur, depth = stack.pop()
        if depth > MAX_JSON_DEPTH:
            raise ValueError(f"JSON nesting depth exceeds {MAX_JSON_DEPTH}")
        if isinstance(cur, dict):
            for k, v in cur.items():
                if not isinstance(k, str):
                    raise TypeError("JSON object keys must be strings")
                _check_utf8_str(k)
                stack.append((v, depth + 1))
        elif isinstance(cur, list):
            for v in cur:
                stack.append((v, depth + 1))
        elif isinstance(cur, str):
            _check_utf8_str(cur)
    return parsed


def write_atomic_text(path: str | Path, content: str) -> None:
    if not isinstance(content, str):
        raise TypeError("content must be a string")
    _check_utf8_str(content)
    raw_path = os.fspath(path)
    abs_dest = _check_no_symlink_ancestors(raw_path, include_self=True)
    if abs_dest.exists() and not abs_dest.is_file():
        raise ValueError(f"output destination is not a regular file: {raw_path}")
    parent = abs_dest.parent
    if not parent.is_dir():
        raise ValueError(f"output parent directory does not exist: {parent}")
    fd, tmp_name = tempfile.mkstemp(prefix=".nl-api-", dir=str(parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, abs_dest)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _load_intent_triggers() -> dict[str, list[str]]:
    profile_path = Path(__file__).resolve().with_name("semantic-profile.json")
    data = read_strict_json(profile_path)
    return {str(k): list(v) for k, v in (data.get("intent_triggers") or {}).items()}


_INTENT_TRIGGERS: dict[str, list[str]] = _load_intent_triggers()


class ProtocolType(str, Enum):
    REST = "rest"
    CLI = "cli"
    GRPC = "grpc"
    WEBSOCKET = "websocket"
    MCP = "mcp"
    KVM = "kvm"
    A2A = "a2a"
    URI = "uri"


class InteractionType(str, Enum):
    TRIGGER = "trigger"
    MODAL_FORM = "modal_form"
    VIEW_NAVIGATE = "view_navigate"
    TAB_OPEN = "tab_open"


@dataclass
class ApiParameter:
    name: str
    type: str
    location: str
    required: bool = True
    default: Any = None
    description: str = ""
    enum: list[Any] | None = None


@dataclass
class RestSpec:
    method: str
    path: str
    contentType: str = "application/json"


@dataclass
class CliSpec:
    commandTemplate: str
    binary: str | None = None


@dataclass
class KvmSpec:
    action: str


@dataclass
class MenuBinding:
    category: str
    group: str
    label: str
    icon: str = "circle"
    order: int = 100
    viewRoute: str | None = None
    interactionType: str = InteractionType.TRIGGER.value
    badge: str | None = None


@dataclass
class NLIntent:
    lang: str
    phrases: list[str]
    patterns: list[str] = field(default_factory=list)


def _validate_mcp(value: dict[str, Any]) -> None:
    """Keep either MCP spelling and treat hints as descriptive metadata only."""
    target = value.get("name", value.get("tool"))
    if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", target):
        raise ValueError("Invalid MCP tool name")
    if "tool" in value and value["tool"] != target:
        raise ValueError("Conflicting MCP tool identifiers")
    if "server" in value and (not isinstance(value["server"], str) or not value["server"].strip()):
        raise ValueError("Invalid MCP server")
    for key in ("readOnlyHint", "destructiveHint"):
        if key in value and not isinstance(value[key], bool):
            raise ValueError(f"Invalid MCP {key}")
    for key in ("inputSchema", "outputSchema"):
        if key in value and not isinstance(value[key], dict):
            raise ValueError(f"Invalid MCP {key}")


def _binding(protocol: str, value: Any) -> dict[str, Any]:
    """Validate a declared transport without granting permission to call it."""
    if not isinstance(value, dict):
        raise ValueError(f"Invalid {protocol} binding")  # noqa: TRY004 - public validation error
    if protocol == "mcp":
        _validate_mcp(value)
    elif protocol == "uri":
        target = value.get("uri")
        if not isinstance(target, str) or not re.fullmatch(r"[a-z][a-z0-9+.-]*://[^/\s?#]+[^\s]*", target):
            raise ValueError("Invalid operation URI")
        if value.get("sensitivity", "internal") not in ("public", "internal", "restricted", "secret"):
            raise ValueError("Invalid URI sensitivity")
        roles = value.get("allowedRoles", [])
        if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
            raise ValueError("Invalid URI roles")
        if not isinstance(value.get("ephemeral", False), bool):
            raise ValueError("Invalid URI ephemeral flag")
    elif protocol == "a2a":
        for key in ("agentCard", "skill"):
            if not isinstance(value.get(key), str) or not value[key].strip():
                raise ValueError(f"Invalid A2A {key}")
        if not isinstance(value.get("dataPart", True), bool):
            raise ValueError("Invalid A2A dataPart flag")
    return deepcopy(value)


def _defined(**values: Any) -> dict[str, Any]:
    """Absent optional schema objects must be omitted rather than encoded as null."""
    return {key: value for key, value in values.items() if value is not None}


def _validate_policy(read_only: bool, effects: list[str] | None, confirmation: bool | None) -> None:
    """Optional endpoint constraints can limit a host decision, never grant it."""
    if type(read_only) is not bool:
        raise ValueError("Endpoint requires explicit boolean readOnly")
    if confirmation is not None and type(confirmation) is not bool:
        raise ValueError("Invalid requiresConfirmation")
    if effects is None:
        return
    if (not isinstance(effects, list) or not effects
            or any(not isinstance(item, str) or not item.strip() for item in effects)
            or len(set(effects)) != len(effects)):
        raise ValueError("Invalid effects")
    if read_only != (set(effects) <= {"pure", "read"}):
        raise ValueError("Endpoint effects conflict with readOnly")


@dataclass
class ApiEndpoint:
    id: str
    service: str
    protocol: str
    title: str
    description: str = ""
    readOnly: bool = True
    roles: list[str] = field(default_factory=lambda: ["admin", "dev", "operator", "viewer"])
    tags: list[str] = field(default_factory=list)
    rest: RestSpec | None = None
    cli: CliSpec | None = None
    kvm: KvmSpec | None = None
    parameters: list[ApiParameter] = field(default_factory=list)
    nlIntents: list[NLIntent] = field(default_factory=list)
    menuBinding: MenuBinding | None = None
    mcp: dict[str, Any] | None = None
    uri: dict[str, Any] | None = None
    a2a: dict[str, Any] | None = None
    effects: list[str] | None = None
    requiresConfirmation: bool | None = None

    def bindings(self, *, require_target: bool = False) -> dict[str, Any]:
        """Keep discovery-only records readable while requiring a target for compilation."""
        _validate_policy(self.readOnly, self.effects, self.requiresConfirmation)
        result = {
            key: _binding(key, value)
            for key in ("mcp", "uri", "a2a")
            if (value := getattr(self, key)) is not None
        }
        if require_target and self.protocol in ("mcp", "uri", "a2a") and self.protocol not in result:
            raise ValueError(f"Missing {self.protocol} binding")
        return result


@dataclass
class ApiService:
    id: str
    name: str
    protocol: str
    description: str = ""
    baseUrl: str | None = None
    defaultPort: int | None = None


@dataclass
class ApiRegistry:
    schema: str
    version: str
    services: list[ApiService]
    endpoints: list[ApiEndpoint]
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ApiRegistry:
        if not isinstance(data, dict):
            raise TypeError("ApiRegistry data must be a dict")
        services = [
            ApiService(s["id"], s["name"], s["protocol"], s.get("description", ""),
                       s.get("baseUrl"), s.get("defaultPort"))
            for s in data.get("services", [])
        ]
        endpoints: list[ApiEndpoint] = []
        for e in data.get("endpoints", []):
            if not isinstance(e, dict):
                raise ValueError("Invalid registry endpoint")
            if any(key in e and e[key] is None for key in ("effects", "requiresConfirmation")):
                raise ValueError("Endpoint constraints cannot be null")
            _validate_policy(e.get("readOnly"), e.get("effects"), e.get("requiresConfirmation"))
            rest, cli = e.get("rest"), e.get("cli")
            rest_spec = RestSpec(
                rest["method"], rest["path"], rest.get("contentType", "application/json")
            ) if rest else None
            cli_spec = CliSpec(cli["commandTemplate"], cli.get("binary")) if cli else None
            kvm_spec = KvmSpec(action=e["kvm"]["action"]) if e.get("kvm") else None
            parameters = [
                ApiParameter(
                    name=p["name"], type=p.get("type", "string"), location=p.get("location", "query"),
                    required=p.get("required", False), default=p.get("default"),
                    description=p.get("description", ""), enum=p.get("enum"),
                )
                for p in e.get("parameters", [])
            ]
            nl_intents = [
                NLIntent(n.get("lang", "en"), n.get("phrases", []), n.get("patterns", []))
                for n in e.get("nlIntents", [])
            ]
            raw_mb = e.get("menuBinding") or e.get("menu_binding")
            menu_binding = MenuBinding(
                category=raw_mb["category"], group=raw_mb.get("group", "General"),
                label=raw_mb["label"], icon=raw_mb.get("icon", "circle"),
                order=raw_mb.get("order", 100), badge=raw_mb.get("badge"),
                viewRoute=raw_mb.get("viewRoute") or raw_mb.get("view_route"),
                interactionType=raw_mb.get("interactionType")
                or raw_mb.get("interaction_type", InteractionType.TRIGGER.value),
            ) if raw_mb else None
            endpoints.append(ApiEndpoint(
                id=e["id"], service=e["service"], protocol=e["protocol"], title=e["title"],
                description=e.get("description", ""), readOnly=e["readOnly"],
                effects=deepcopy(e.get("effects")), requiresConfirmation=e.get("requiresConfirmation"),
                roles=e.get("roles", ["admin", "dev"]), tags=e.get("tags", []),
                rest=rest_spec, cli=cli_spec, kvm=kvm_spec,
                parameters=parameters, nlIntents=nl_intents, menuBinding=menu_binding,
                **{key: _binding(key, e[key]) for key in ("mcp", "uri", "a2a") if key in e},
            ))
        return cls(
            schema=data.get("schema", "wellmanifest.api-registry/v1"),
            version=data.get("version", "0.1.0"),
            services=services, endpoints=endpoints, metadata=data.get("metadata", {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema, "version": self.version, "metadata": self.metadata,
            "services": [_defined(**asdict(service)) for service in self.services],
            "endpoints": [self._export_endpoint(e) for e in self.endpoints],
        }

    @staticmethod
    def _export_endpoint(endpoint: ApiEndpoint) -> dict[str, Any]:
        row = _defined(**asdict(endpoint))
        row.update(endpoint.bindings())
        for key in ("cli", "menuBinding"):
            if key in row:
                row[key] = _defined(**row[key])
        for parameter in row["parameters"]:
            if parameter["enum"] is None:
                del parameter["enum"]
        return row


@dataclass
class ApiActionResult:
    success: bool
    endpointId: str
    protocol: str
    timestamp: str
    latencyMs: float
    statusCode: int = 200
    data: Any = None
    error: dict[str, Any] | None = None
    audit: dict[str, Any] | None = None
    status: str | None = None
    errors: list[dict[str, Any]] | None = None
    meta: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.status is None:
            self.status = "success" if self.success else "error"
        valid = self.status in ("success", "error", "pending", "reconcile")
        if not valid or self.success is not (self.status == "success") or (self.success and (self.error is not None or self.errors)):
            raise ValueError("Inconsistent API action result")
        if self.errors is None:
            self.errors = [self.error] if self.error else []
        if self.meta is None:
            self.meta = {"protocol": self.protocol, "latencyMs": self.latencyMs, "endpointId": self.endpointId}

    def to_dict(self) -> dict[str, Any]:
        return _defined(**asdict(self))
