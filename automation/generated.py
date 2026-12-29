"""Bounded deterministic MCP examples. Only the offline verifier imports jsonschema."""
import json
import re
from itertools import islice

from jsonschema import Draft202012Validator, SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, sample_number, schema_numbers, validator, wire_arguments
    from .generated_resources import dialect_of, local_schema
    from .record_ids import is_identifier, returned_ids
else:
    from generated_numbers import output_validator, sample_number, schema_numbers, validator, wire_arguments
    from generated_resources import dialect_of, local_schema
    from record_ids import is_identifier, returned_ids

FORMATS = {"date": "2024-01-15", "time": "12:00:00Z", "date-time": "2024-01-15T12:00:00Z",
           "email": "test@example.invalid", "uri": "https://example.invalid/",
           "uuid": "00000000-0000-4000-8000-000000000001", "ipv4": "192.0.2.1",
           "hostname": "example.invalid", "duration": "PT1H"}
LIMIT = 32


def check_schemas(tools):
    """Check the whole page even when a tool cannot be called safely."""
    for tool in tools:
        for key, validate in (("inputSchema", validator), ("outputSchema", output_validator)):
            if key in tool:
                try:
                    validate(tool[key])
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
    dialect = dialect_of(schema, dialect_of(root, Draft202012Validator))
    if dialect.ID_OF(schema):
        root = schema
    if "$ref" in schema:
        target, root = local_schema(root, schema["$ref"], with_root=True)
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
        n = schema_numbers(max(schema.get("minItems", 0), min(1, schema.get("maxItems", 1))))
        if type(n) is not int or not 0 <= n <= 8:
            raise ValueError("array too large")
        items = schema.get("items", {})
        if isinstance(items, list):  # Draft 4 through 2019-09
            prefix, tail = items, schema.get("additionalItems", {})
        else:
            prefix = schema.get("prefixItems", []) if dialect is Draft202012Validator else []
            tail = items
        return [sample(prefix[i] if i < len(prefix) else tail, root, name, full, depth + 1, budget)
                for i in range(n)]
    if kind in ("integer", "number"):
        return sample_number(schema, kind, full)
    if kind == "boolean":
        return full
    if kind == "null":
        return None
    key = name.lower().split("_")[-1]
    if re.fullmatch(r"time_(?:[a-z]|[0-9]+)", name, re.I):
        key = "time"
    # Prefer an unambiguous timestamp for a free-form time field. Keep the
    # short clock example for restricted strings and honor explicit formats.
    clock = "12:00" if "pattern" in schema or "maxLength" in schema else FORMATS["date-time"]
    text = FORMATS.get(schema.get("format")) or {
        **FORMATS, "time": clock, "duration": "1h", "timezone": "UTC", "zone": "UTC", "url": FORMATS["uri"]
    }.get(key, "sample")
    length = schema_numbers(schema.get("minLength", 0))
    limit = schema_numbers(min(256, schema.get("maxLength", 256)))
    if type(length) is not int or type(limit) is not int or not 0 <= length <= 256:
        raise ValueError("string too long")
    return text.ljust(length, "x")[:limit]


def cases(tool):
    hints = tool.get("annotations") or {}
    if (hints.get("destructiveHint") is True or hints.get("openWorldHint") is True or
            not (hints.get("readOnlyHint") is True or
                 (hints.get("destructiveHint") is False and hints.get("openWorldHint") is False))):
        return [], "unsafe or unspecified effects"
    encoded = json.dumps(schema_numbers(tool["inputSchema"]), default=str)
    if re.search(r'(?i)"(?:password|secret|token|api[_-]?key|authorization)"\s*:', encoded):
        return [], "sensitive field"
    try:
        check = validator(tool["inputSchema"], exact=True)
        if "outputSchema" in tool:
            output_validator(tool["outputSchema"], exact=True)
    except ValueError as exc:
        return [], str(exc)
    found = []
    for full in ((False, True) if hints.get('readOnlyHint') is True else (False,)):
        try:
            args = sample(check.schema, check.schema, full=full)
            native = wire_arguments(args)
        except (KeyError, ValueError, OverflowError):
            continue
        if isinstance(native, dict) and native not in found and check.is_valid(schema_numbers(native)):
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
        check = output_validator(tool["outputSchema"], exact=True)
        try:
            valid = check.is_valid(schema_numbers(reply["structuredContent"]))
        except (Unresolvable, RecursionError) as exc:
            # Only the returned data can select some conditional branches.
            raise ValueError("outputSchema mismatch: reference could not be evaluated") from exc
        if not valid:
            raise ValueError("outputSchema mismatch")
    elif not blocks and "structuredContent" not in reply:
        raise ValueError("empty response")


def exercise(tools, invoke):
    count = covered = 0
    # Defer record lookups until a writer can supply an ID, preserving other order.
    def lookup(tool):
        return ((tool.get("annotations") or {}).get("readOnlyHint") is True and
                any(is_identifier(k) for k in tool["inputSchema"].get("required", [])))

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
            keys = [k for k in required if is_identifier(k)]
            if lookup(tool) and len(keys) == 1 and "id" in identifiers:
                bindings.setdefault(keys[0], identifiers["id"])
            if bindings:
                bound = {**examples[0], **bindings}
                try:
                    encoded = wire_arguments(bound)
                except (ValueError, OverflowError):
                    encoded = None
                if (encoded is not None and
                        validator(tool["inputSchema"], exact=True).is_valid(schema_numbers(bound))):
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
                # Compare the same JSON numbers the peer saw on the wire.
                for key, value in returned_ids(schema_numbers(data), schema_numbers(args)).items():
                    if type(value) in (int, str):
                        identifiers[key] = value
            count += 1
        covered += 1
    print(f"Generated functional coverage: {covered}/{len(tools)} tools, {count} calls", flush=True)
    return covered, count
