"""Versioned, deliberately small JSON Schema subset shared by the builder and server."""
import hashlib
import json
import math
from pathlib import Path
import re

FORMAT = "mcp-pack/v1"
PROTOCOL = "2025-11-25"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
LIMIT = 2 << 20


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def _float(value):
    number = float(value)
    require(math.isfinite(number), "non-finite number")
    return number


def loads(raw):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_float, parse_float=_float)


def fields(obj, required, optional, path):
    require(isinstance(obj, dict), f"{path}: expected object")
    missing = set(required).difference(obj)
    extra = set(obj).difference(required, optional)
    require(not missing, f"{path}: missing {sorted(missing)}")
    require(not extra, f"{path}: unsupported {sorted(extra)}")


def text(value, path):
    require(isinstance(value, str) and value.strip(), f"{path}: expected nonempty string")


def same(a, b):
    # JSON numbers can be equal across integer/float. Booleans are not numbers.
    if type(a) in (int, float) and type(b) in (int, float):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


KEYS = {
    "object": {"properties", "required", "additionalProperties"},
    "array": {"items", "minItems", "maxItems"},
    "string": {"minLength", "maxLength"},
    "number": {"minimum", "maximum"},
    "integer": {"minimum", "maximum"},
    "boolean": set(),
    "null": set(),
}


def check_schema(schema, path, depth=0):
    require(depth <= 24, f"{path}: schema too deep")
    require(isinstance(schema, dict), f"{path}: expected schema")
    kind = schema.get("type")
    require(isinstance(kind, str) and kind in KEYS, f"{path}: specify a supported type")
    require(depth or kind == "object", f"{path}: root type must be object")
    fields(schema, {"type"}, KEYS[kind] | {"description", "enum"}, path)
    if "description" in schema:
        text(schema["description"], path)
    if kind == "object":
        props = schema.get("properties", {})
        required = schema.get("required", [])
        require(isinstance(props, dict), f"{path}.properties: expected object")
        require(isinstance(required, list) and all(isinstance(k, str) and k in props for k in required)
                and len(set(required)) == len(required), f"{path}.required: use distinct property names")
        require(type(schema.get("additionalProperties", True)) is bool,
                f"{path}: additionalProperties must be boolean")
        for key, sub in props.items():
            check_schema(sub, f"{path}.{key}", depth + 1)
    elif kind == "array":
        check_schema(schema.get("items"), path + ".items", depth + 1)
    for low, high in (("minimum", "maximum"), ("minLength", "maxLength"), ("minItems", "maxItems")):
        for key in (low, high):
            if key in schema:
                n = schema[key]
                valid = type(n) in (float, int) if low == "minimum" else type(n) is int and n >= 0
                require(valid, f"{path}.{key}: invalid bound")
        if low in schema and high in schema:
            require(schema[low] <= schema[high], f"{path}: reversed bounds")
    if "enum" in schema:
        options = schema["enum"]
        require(isinstance(options, list) and 0 < len(options) <= 256, f"{path}: invalid enum")
        for i, v in enumerate(options):
            require(not any(same(v, old) for old in options[:i]), f"{path}: duplicate enum value")
            validate_value(schema, v, path + ".enum")


def validate_value(schema, value, path):
    kind = schema["type"]
    number = type(value) in (int, float) and (type(value) is int or math.isfinite(value))
    valid = {
        "object": type(value) is dict, "string": type(value) is str,
        "array": type(value) is list, "boolean": type(value) is bool,
        "number": number, "null": value is None,
        "integer": number and (type(value) is int or value.is_integer()),
    }
    require(valid[kind], f"{path}: expected {kind}")
    if "enum" in schema:
        require(any(same(value, opt) for opt in schema["enum"]), f"{path}: outside enum")
    if kind == "object":
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            require(key in value, f"{path}: missing {key}")
        for key, v in value.items():
            require(type(key) is str, f"{path}: keys must be strings")
            if key in props:
                validate_value(props[key], v, f"{path}.{key}")
            else:
                require(schema.get("additionalProperties", True), f"{path}: unexpected {key}")
    elif kind == "array":
        for i, v in enumerate(value):
            validate_value(schema["items"], v, f"{path}[{i}]")
    for low, high in (("minimum", "maximum"), ("minLength", "maxLength"), ("minItems", "maxItems")):
        if low in schema or high in schema:
            n = value if low == "minimum" else len(value)
            require(schema.get(low, n) <= n <= schema.get(high, n), f"{path}: outside bounds")


def named(items, key, path):
    require(isinstance(items, list) and items, f"{path}: expected nonempty list")
    index = {}
    for entry in items:
        name = entry.get(key) if isinstance(entry, dict) else None
        require(isinstance(name, str) and NAME.fullmatch(name), f"{path}: invalid {key}")
        require(name not in index, f"{path}: duplicate {key} {name}")
        index[name] = entry
    return index


def validate(doc):
    fields(doc, {"format", "name", "version", "purpose", "tools", "acceptance_tests"}, set(), "contract")
    require(doc["format"] == FORMAT, f"expected format {FORMAT}")
    for key in ("version", "name", "purpose"):
        text(doc[key], key)
    require(NAME.fullmatch(doc["name"]), "invalid server name")
    tools = named(doc["tools"], "name", "tools")
    for name, tool in tools.items():
        fields(tool, {"name", "description", "inputSchema", "outputSchema"}, set(), name)
        text(tool["description"], name)
        for key in ("inputSchema", "outputSchema"):
            check_schema(tool[key], f"{name}.{key}")
    covered = set()
    for label, case in named(doc["acceptance_tests"], "id", "acceptance_tests").items():
        fields(case, {"id", "tool", "input"}, {"expected", "expected_error"}, label)
        require(("expected" in case) != ("expected_error" in case),
                f"{label}: use exactly one of expected or expected_error")
        name = case["tool"]
        require(isinstance(name, str) and name in tools, f"{label}: unknown tool")
        require(isinstance(case["input"], dict), f"{label}: input must be an object")
        if "expected_error" in case:
            error = case["expected_error"]
            fields(error, {"code"}, {"message"}, label)
            require(error["code"] in ("invalid_input", "tool_error"), f"{label}: unknown error code")
            if error["code"] == "tool_error" or "message" in error:
                text(error.get("message"), label + ".expected_error.message")
            if error["code"] == "invalid_input":
                try:
                    validate_value(tools[name]["inputSchema"], case["input"], label + ".input")
                except ValueError:
                    continue
                raise ValueError(f"{label}: invalid_input requires a schema violation")
        validate_value(tools[name]["inputSchema"], case["input"], label + ".input")
        if "expected" in case:
            validate_value(tools[name]["outputSchema"], case["expected"], label + ".expected")
            covered.add(name)
    require(covered == tools.keys(), f"missing positive tests for {sorted(tools.keys() - covered)}")


def read_file(path):
    require(path.is_file() and not path.is_symlink(), f"expected regular file: {path}")
    require(path.stat().st_size <= LIMIT, f"file too large: {path}")
    return path.read_bytes()


def load(folder, pin=None):
    raw = read_file(Path(folder) / "capabilities.json")
    digest = hashlib.sha256(raw).hexdigest()
    if pin is not None:
        require(digest == pin, "capabilities.json SHA-256 mismatch")
    doc = loads(raw.decode("utf-8"))
    validate(doc)
    return doc, digest
