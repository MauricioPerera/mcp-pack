"""Bounded deterministic MCP examples. Only the offline verifier imports jsonschema."""
import json
import math
import re
from decimal import Decimal
from fractions import Fraction
from functools import cache
from itertools import islice
from urllib.parse import unquote

from jsonschema import Draft202012Validator, FormatChecker, SchemaError, ValidationError
from jsonschema.validators import extend, validator_for
from referencing import Registry

FORMATS = {"date": "2024-01-15", "time": "12:00:00Z", "date-time": "2024-01-15T12:00:00Z",
           "email": "test@example.invalid", "uri": "https://example.invalid/",
           "uuid": "00000000-0000-4000-8000-000000000001", "ipv4": "192.0.2.1",
           "hostname": "example.invalid"}
LIMIT = 32
MAX_ARGUMENT_SIZE = 4096


@cache
def _with_exact_multiples(cls):
    # A probe may supply a native float for a decimal schema. Mixed modulo
    # can underflow, and Decimal modulo alone is limited by context precision.
    if "multipleOf" not in cls.VALIDATORS:
        return cls

    def multiple_of(check, divisor, value, schema):
        if check.is_type(value, "number") and _schema_numbers(value) % _schema_numbers(divisor):
            yield ValidationError(f"{value!r} is not a multiple of {divisor}")

    return extend(cls, {"multipleOf": multiple_of})


def validator(schema, *, exact=False):
    # Probes validate ordinary JSON floats. In generated sessions, use the
    # exact representation on both sides of each comparison.
    schema = _schema_numbers(schema, exact)
    cls = validator_for(schema, default=Draft202012Validator)
    cls.check_schema(schema)
    return _with_exact_multiples(cls)(schema, registry=Registry(), format_checker=FormatChecker())


def _schema_numbers(value, exact=True):
    # Use exact quotients for multipleOf, even when the quotient would
    # exceed the Decimal context precision. Bound exponent expansion.
    if isinstance(value, float) and (exact or value.is_integer()):
        value = Decimal(str(value))
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("non-finite number")
        if not value:
            return 0
        if value.adjusted() < 4096 and value == value.to_integral_value():
            return int(value)
        if not exact:
            return value
        if value.adjusted() >= 4096 or value.as_tuple().exponent < -4096:
            raise ValueError("number outside validation budget")
        return Fraction(value)
    if isinstance(value, list):
        return [_schema_numbers(item, exact) for item in value]
    if isinstance(value, dict):
        return {key: _schema_numbers(item, exact) for key, item in value.items()}
    return value


def _wire_number(value):
    """Permit only decimals that survive the JSON encoder's round trip."""
    if value.denominator == 1:
        return value.numerator
    number = float(value)
    if not math.isfinite(number) or Fraction(str(number)) != value:
        raise ValueError("inexact argument")
    return number


def _sample_number(schema, kind, full):
    step = Fraction(_schema_numbers(schema.get("multipleOf", 1)))
    if kind == "integer":
        step = Fraction(step.numerator)
    low = _schema_numbers(schema["minimum"]) if "minimum" in schema else -math.inf
    high = _schema_numbers(schema["maximum"]) if "maximum" in schema else math.inf
    lower = _schema_numbers(schema.get("exclusiveMinimum"))
    upper = _schema_numbers(schema.get("exclusiveMaximum"))
    if type(lower) in (int, Fraction):
        low = max(low, (math.floor(lower / step) + 1) * step)
    if type(upper) in (int, Fraction):
        high = min(high, (math.ceil(upper / step) - 1) * step)
    x = min(high, max(low, step * (2 if full else 1)))
    candidate = (math.ceil(x / step) if x == low else math.floor(x / step)) * step
    if candidate.denominator == 1:
        return candidate.numerator
    # For any step p/q, p is itself a multiple. Try it when a generated
    # fraction cannot travel as JSON. Never substitute constants or examples.
    try:
        _wire_number(candidate)
    except (ValueError, OverflowError):
        if low <= step.numerator <= high:
            return step.numerator
        raise
    return candidate


def check_schemas(tools):
    """Check the whole page even when a tool cannot be called safely."""
    for tool in tools:
        for key in ("inputSchema", "outputSchema"):
            if key in tool:
                try:
                    validator(tool[key])
                except SchemaError as exc:
                    raise ValueError(f"Invalid {key} for {tool['name']}: {exc.message}") from exc


def _local_schema(root, ref):
    """Follow a local JSON Pointer without interpreting object keys as indices."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ValueError("unsupported reference")
    target = root
    for part in unquote(ref[2:], errors="strict").split("/"):
        if re.search(r"~(?![01])", part):
            raise ValueError("invalid JSON Pointer escape")
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(target, list):
            if len(key) > len(str(len(target))) or not re.fullmatch(r"0|[1-9][0-9]*", key):
                raise ValueError("invalid JSON Pointer index")
            index = int(key)
            if index >= len(target):
                raise ValueError("JSON Pointer index out of range")
            target = target[index]
        elif isinstance(target, dict):
            target = target[key]
        else:
            raise ValueError("reference traverses a scalar")
    if not isinstance(target, (dict, bool)):
        raise ValueError("reference does not name a schema")
    return target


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
        target = _local_schema(root, schema["$ref"])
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
        n = _schema_numbers(max(schema.get("minItems", 0), min(1, schema.get("maxItems", 1))))
        if type(n) is not int or not 0 <= n <= 8:
            raise ValueError("array too large")
        items = schema.get("items", {})
        if isinstance(items, list):  # Draft 4 through 2019-09
            prefix, tail = items, schema.get("additionalItems", {})
        else:
            dialect = validator_for(schema, default=validator_for(root, default=Draft202012Validator))
            prefix = schema.get("prefixItems", []) if dialect is Draft202012Validator else []
            tail = items
        return [sample(prefix[i] if i < len(prefix) else tail, root, name, full, depth + 1, budget)
                for i in range(n)]
    if kind in ("integer", "number"):
        return _sample_number(schema, kind, full)
    if kind == "boolean":
        return full
    if kind == "null":
        return None
    key = name.lower().split("_")[-1]
    text = FORMATS.get(schema.get("format")) or {
        **FORMATS, "time": "12:00", "timezone": "UTC", "zone": "UTC", "url": FORMATS["uri"]
    }.get(key, "sample")
    length = _schema_numbers(schema.get("minLength", 0))
    limit = _schema_numbers(schema.get("maxLength", 256))
    if type(length) is not int or type(limit) is not int or not 0 <= length <= 256:
        raise ValueError("string too long")
    return text.ljust(length, "x")[:limit]


def cases(tool):
    hints = tool.get("annotations") or {}
    if (hints.get("destructiveHint") is True or hints.get("openWorldHint") is True or
            not (hints.get("readOnlyHint") is True or
                 (hints.get("destructiveHint") is False and hints.get("openWorldHint") is False))):
        return [], "unsafe or unspecified effects"
    encoded = json.dumps(tool["inputSchema"], default=str)
    if re.search(r'(?i)"(?:password|secret|token|api[_-]?key|authorization)"\s*:', encoded):
        return [], "sensitive field"
    try:
        check = validator(tool["inputSchema"], exact=True)
    except ValueError as exc:
        return [], str(exc)
    found = []
    for full in ((False, True) if hints.get('readOnlyHint') is True else (False,)):
        try:
            args = sample(check.schema, check.schema, full=full)
            wire = json.dumps(args, default=_wire_number, allow_nan=False)
        except (KeyError, ValueError, OverflowError):
            continue
        if isinstance(args, dict) and len(wire) <= MAX_ARGUMENT_SIZE and check.is_valid(args):
            native = json.loads(wire)
            if native not in found:
                found.append(native)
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
        check = validator(tool["outputSchema"], exact=True)
        if not check.is_valid(_schema_numbers(reply["structuredContent"])):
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
                if (len(json.dumps(bound)) <= MAX_ARGUMENT_SIZE and
                        validator(tool["inputSchema"], exact=True).is_valid(_schema_numbers(bound))):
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
