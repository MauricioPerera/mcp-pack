"""Bounded deterministic MCP examples. Only the offline verifier imports jsonschema."""
import re
from itertools import islice

from jsonschema import Draft202012Validator, SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, sample_number, schema_numbers, validator, wire_arguments
    from .generated_references import Scope
    from .generated_resources import SchemaObject, dialect_of, local_schema, references
    from .mcp_results import check_content
    from .record_ids import is_identifier, returned_ids
    from .record_lookups import (SAMPLE_ERRORS, bindings_for, call_schema, conjunctive_fields,
                                 hints_for, is_lookup, required_fields, sensitive_fields)
    from .tool_schemas import literal
else:
    from generated_numbers import output_validator, sample_number, schema_numbers, validator, wire_arguments
    from generated_references import Scope
    from generated_resources import SchemaObject, dialect_of, local_schema, references
    from mcp_results import check_content
    from record_ids import is_identifier, returned_ids
    from record_lookups import (SAMPLE_ERRORS, bindings_for, call_schema, conjunctive_fields,
                                hints_for, is_lookup, required_fields, sensitive_fields)
    from tool_schemas import literal

FORMATS = {"date": "2024-01-15", "time": "12:00:00Z", "date-time": "2024-01-15T12:00:00Z",
           "email": "test@example.invalid", "uri": "https://example.invalid/",
           "uuid": "00000000-0000-4000-8000-000000000001", "ipv4": "192.0.2.1",
           "hostname": "example.invalid", "duration": "PT1H"}
LIMIT = 32
SAMPLE_WORK, SAMPLE_DEPTH, SAMPLE_FIELDS = 128, 7, 40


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
        budget = [SAMPLE_WORK]
    budget[0] -= 1
    if budget[0] < 0:
        raise ValueError('example too complex')
    if depth > SAMPLE_DEPTH or schema is False:
        raise ValueError("recursive or impossible schema")
    if schema is True:
        return "sample"
    if isinstance(schema, SchemaObject) and schema.dialect is None:
        raise ValueError("Unvalidated optional schema target")
    if isinstance(root, Scope):
        root = root.at(schema)
        dialect = dialect_of(schema, getattr(root.document.resources.get(root.base), "dialect", Draft202012Validator))
    else:
        dialect = dialect_of(schema, dialect_of(root, Draft202012Validator))
        if dialect.ID_OF(schema):
            root = schema
    for key, ref in references(schema, dialect=dialect):
        scope = root if isinstance(root, Scope) else validator(root, exact=True)._resolver
        return sample(*scope.lookup(ref, key), name, full, depth + 1, budget)
    for key in ("const", "default"):
        if key in schema:
            return schema[key]
    for key in ("examples", "enum"):
        if schema.get(key):
            return schema[key][int(full and len(schema[key]) > 1)]
    for key in ("oneOf", "anyOf", "allOf"):
        if choices := schema.get(key):
            if key == "allOf":  # Every conjunct applies, even on the first sample.
                budget[0] -= len(choices) - 1
            return sample(choices[int(full and len(choices) > 1)], root, name, full, depth + 1, budget)
    kind = schema.get("type", "object" if "properties" in schema or not depth else "string")
    if isinstance(kind, list):
        kind = next((item for item in kind if item != "null"), "null")
    if kind == "object":
        props = dict(schema.get("properties", {}))
        required = set(schema.get("required", []))
        keys = sorted(required | (set(props) if full else set()))
        if len(keys) > SAMPLE_FIELDS:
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


def _candidate(check, args):
    try:
        if not isinstance(args, dict) or len(args) > SAMPLE_FIELDS:
            return None
        native = wire_arguments(args)
        if native is not None and not sensitive_fields(native) and check.is_valid(schema_numbers(native)):
            return native
    except SAMPLE_ERRORS:
        return None


def cases(tool, *, identifiers=None):
    check, reason = call_schema(tool)
    if check is None:
        return [], reason
    bindings = bindings_for(tool, identifiers)
    if bindings and (bound := _candidate(check, bindings)) is not None:
        return [bound], ""

    found, minimum_budget = [], [SAMPLE_WORK]
    read = hints_for(tool).get("readOnlyHint") is True
    for full in ((False, True) if read else (False,)):
        budget = [SAMPLE_WORK] if full else minimum_budget
        try:
            args = sample(check.schema, check._resolver, full=full, budget=budget)
        except SAMPLE_ERRORS:
            continue
        if bindings and isinstance(args, dict):
            bound = _candidate(check, {**args, **bindings})
            if bound is not None:
                return [bound], ""
        native = _candidate(check, args)
        if native is not None and literal(native) not in map(literal, found):
            found.append(native)
    # A conjunction can split the payload or the arguments accompanying a bound ID.
    if (bindings or not found) and isinstance(check.schema, dict):
        try:
            args = dict(conjunctive_fields(check, minimum_budget, SAMPLE_DEPTH, SAMPLE_FIELDS, sample, bindings))
            if args and (native := _candidate(check, {**args, **bindings})) is not None:
                return [native], ""
        except SAMPLE_ERRORS:
            pass
    return found, "no valid bounded example"


def check_result(tool, reply, *, require_link_name=True):
    check_content(reply, require_link_name=require_link_name)
    if "outputSchema" in tool:
        if "structuredContent" not in reply:
            raise ValueError("missing structuredContent")
        check = output_validator(tool["outputSchema"], exact=True)
        try:
            valid = check.is_valid(schema_numbers(reply["structuredContent"]))
        except (Unresolvable, RecursionError) as exc:
            # Only the returned data can select some conditional branches.
            raise ValueError("outputSchema mismatch: reference could not be evaluated") from exc
        if not valid:
            raise ValueError("outputSchema mismatch")


def exercise(tools, invoke):
    count = covered = 0
    # Defer record lookups until a writer can supply an ID, preserving other order.
    identifiers = {}
    for tool in sorted(tools, key=is_lookup):
        name = tool["name"]
        if count >= LIMIT:
            print("SKIP", repr(name), "case limit")
            continue
        examples, reason = cases(tool, identifiers=identifiers)
        if not examples:
            print("SKIP", repr(name), reason)
            continue
        for args in islice(examples, LIMIT - count):
            print("GENERATED", repr(name), "fields", sorted(args), flush=True)
            result = invoke(name, args)
            check_result(tool, result)
            data = result.get("structuredContent")
            if hints_for(tool).get("readOnlyHint") is False and isinstance(data, dict):
                # Compare the same JSON numbers the peer saw on the wire.
                receipt = returned_ids(schema_numbers(data), schema_numbers(args), tool.get("outputSchema"))
                for key, value in receipt.items():
                    if type(value) in (int, str):
                        identifiers[key] = value
            count += 1
        covered += 1
    print(f"Generated functional coverage: {covered}/{len(tools)} tools, {count} calls", flush=True)
    return covered, count
