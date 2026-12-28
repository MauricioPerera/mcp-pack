"""Bounded deterministic MCP examples. Only the offline verifier imports jsonschema."""
import json
import math
import re
from decimal import Decimal
from itertools import islice

from jsonschema import Draft202012Validator, FormatChecker, SchemaError
from jsonschema.validators import validator_for
from referencing import Registry

FORMATS = {"date": "2024-01-15", "time": "12:00:00Z", "date-time": "2024-01-15T12:00:00Z",
           "email": "test@example.invalid", "uri": "https://example.invalid/",
           "uuid": "00000000-0000-4000-8000-000000000001", "ipv4": "192.0.2.1",
           "hostname": "example.invalid"}
LIMIT = 32


def validator(schema):
    cls = validator_for(schema, default=Draft202012Validator)
    cls.check_schema(schema)
    return cls(schema, registry=Registry(), format_checker=FormatChecker())


def _schema_numbers(value):
    # jsonschema treats Decimal as a number but not as an integer. Convert
    # whole values only, without expanding arbitrarily large exponents.
    if isinstance(value, Decimal) and value == value.to_integral_value() and math.isfinite(value):
        return int(value)
    if isinstance(value, list):
        return [_schema_numbers(item) for item in value]
    if isinstance(value, dict):
        return {key: _schema_numbers(item) for key, item in value.items()}
    return value


def check_schemas(tools):
    """Check the whole page even when a tool cannot be called safely."""
    for tool in tools:
        for key in ("inputSchema", "outputSchema"):
            if key in tool:
                try:
                    validator(_schema_numbers(tool[key]))
                except SchemaError as exc:
                    raise ValueError(f"Invalid {key} for {tool['name']}: {exc.message}") from exc


def sample(schema, root, name="", full=False, depth=0, budget=None):
    if budget is None:
        budget = [128]
    budget[0] -= 1
    if budget[0] < 0:
        raise ValueError('example too complex')
    if depth > 7 or schema is False:
        raise ValueError("recursive or impossible schema")
    if schema is True:
        return "sample"
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise ValueError("unsupported reference")
        target = root
        for key in ref[2:].split("/"):
            target = target[key.replace("~1", "/").replace("~0", "~")]
        return sample(target, root, name, full, depth + 1, budget)
    for key in ("const", "default"):
        if key in schema:
            return schema[key]
    for key in ("examples", "enum"):
        if schema.get(key):
            return schema[key][int(full and len(schema[key]) > 1)]
    for key in ("oneOf", "anyOf", "allOf"):
        if schema.get(key):
            choices = schema[key]
            return sample(choices[int(full and len(choices) > 1)], root, name, full, depth + 1, budget)
    kind = schema.get("type", "object" if "properties" in schema or not depth else "string")
    if isinstance(kind, list):
        kind = next((item for item in kind if item != "null"), "null")
    if kind == "object":
        props = dict(schema.get("properties", {}))
        required = set(schema.get("required", []))
        keys = sorted(required | (set(props) if full else set()))
        if len(keys) > 40:
            raise ValueError("too many fields")
        return {k: sample(props.get(k, {}), root, k, full, depth + 1, budget) for k in keys}
    if kind == "array":
        n = max(schema.get("minItems", 0), min(1, schema.get("maxItems", 1)))
        if n > 8:
            raise ValueError("array too large")
        return [sample(schema.get("items", {}), root, name, full, depth + 1, budget)] * n
    if kind in ("integer", "number"):
        step = schema.get("multipleOf", 1)
        low = schema.get("minimum", -math.inf)
        high = schema.get("maximum", math.inf)
        if type(schema.get("exclusiveMinimum")) in (int, float):
            low = max(low, (math.floor(schema["exclusiveMinimum"] / step) + 1) * step)
        if type(schema.get("exclusiveMaximum")) in (int, float):
            high = min(high, (math.ceil(schema["exclusiveMaximum"] / step) - 1) * step)
        x = min(high, max(low, step * (2 if full else 1)))
        return (math.ceil(x / step) if x == low else math.floor(x / step)) * step
    if kind == "boolean":
        return full
    if kind == "null":
        return None
    key = name.lower().split("_")[-1]
    text = FORMATS.get(schema.get("format")) or {
        **FORMATS, "time": "12:00", "timezone": "UTC", "zone": "UTC", "url": FORMATS["uri"]
    }.get(key, "sample")
    length = schema.get("minLength", 0)
    if length > 256:
        raise ValueError("string too long")
    return text.ljust(length, "x")[:schema.get("maxLength", 256)]


def cases(tool):
    hints = tool.get("annotations") or {}
    if (hints.get("destructiveHint") is True or hints.get("openWorldHint") is True or
            not (hints.get("readOnlyHint") is True or
                 (hints.get("destructiveHint") is False and hints.get("openWorldHint") is False))):
        return [], "unsafe or unspecified effects"
    schema = tool["inputSchema"]
    if re.search(r'(?i)"(?:password|secret|token|api[_-]?key|authorization)"\s*:', json.dumps(schema)):
        return [], "sensitive field"
    check = validator(schema)
    found = []
    for full in ((False, True) if hints.get('readOnlyHint') is True else (False,)):
        try:
            args = sample(schema, schema, full=full)
        except (KeyError, ValueError, OverflowError):
            continue
        if (isinstance(args, dict) and len(json.dumps(args)) <= 4096 and
                args not in found and check.is_valid(args)):
            found.append(args)
    return found, "no valid bounded example"


def check_result(tool, reply):
    if reply.get("isError", False) is not False:
        raise ValueError("tools/call returned isError")
    blocks = reply.get("content")
    if not isinstance(blocks, list):
        raise ValueError("expected MCP content array")
    for block in blocks:
        if not isinstance(block, dict) or not isinstance(block.get("type"), str):
            raise ValueError("invalid content block")
        if block["type"] == "text" and not isinstance(block.get("text"), str):
            raise ValueError("invalid text")
    if "outputSchema" in tool:
        if not isinstance(reply.get("structuredContent"), dict):
            raise ValueError("missing structuredContent")
        if not validator(tool["outputSchema"]).is_valid(reply["structuredContent"]):
            raise ValueError("outputSchema mismatch")
    elif not blocks and "structuredContent" not in reply:
        raise ValueError("empty response")


def exercise(tools, invoke):
    count = covered = 0
    # Defer record lookups until a writer can supply an ID, preserving other order.
    def lookup(tool):
        return ((tool.get("annotations") or {}).get("readOnlyHint") is True and
                any(k == "id" or k.endswith("_id") for k in tool["inputSchema"].get("required", [])))

    identifiers = {}
    for tool in sorted(tools, key=lookup):
        name = tool["name"]
        if count >= LIMIT:
            print("SKIP", repr(name), "case limit")
            continue
        examples, reason = cases(tool)
        if examples and identifiers:
            required = tool["inputSchema"].get("required", [])
            bindings = {k: identifiers[k] for k in required if k in identifiers}
            keys = [k for k in required if k == "id" or k.endswith("_id")]
            if lookup(tool) and len(keys) == 1 and "id" in identifiers:
                bindings.setdefault(keys[0], identifiers["id"])
            if bindings:
                bound = {**examples[0], **bindings}
                if validator(tool["inputSchema"]).is_valid(bound):
                    examples = [bound]
        if not examples:
            print("SKIP", repr(name), reason)
            continue
        for args in islice(examples, LIMIT - count):
            print("GENERATED", repr(name), "fields", sorted(args), flush=True)
            result = invoke(name, args)
            check_result(tool, result)
            data = result.get("structuredContent")
            if ((tool.get("annotations") or {}).get("readOnlyHint") is False
                    and isinstance(data, dict)):
                for key, value in data.items():
                    if (key == "id" or key.endswith(("_id", "Id"))) and type(value) in (int, str):
                        identifiers[key] = value
            count += 1
        covered += 1
    print(f"Generated functional coverage: {covered}/{len(tools)} tools, {count} calls", flush=True)
    return covered, count
