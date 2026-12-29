"""Catalog comparison shared by the standalone verifier and the portable builder."""
from decimal import Decimal, InvalidOperation
import json
import sys


_MAX_INT_DIGITS = getattr(sys.int_info, "default_max_str_digits", 4300)


SCHEMA_MAPS = {"properties", "patternProperties", "definitions", "$defs", "dependentSchemas"}
SCHEMA_LISTS = {"allOf", "anyOf", "oneOf", "prefixItems"}
SUBSCHEMAS = {
    "additionalProperties", "additionalItems", "items", "contains", "propertyNames",
    "unevaluatedProperties", "unevaluatedItems", "contentSchema", "not", "if", "then", "else",
}
TYPES = {"object", "array", "string", "number", "integer", "boolean", "null"}
TUPLE_DIALECTS = {
    "http://json-schema.org/draft-04/schema",
    "http://json-schema.org/draft-06/schema",
    "http://json-schema.org/draft-07/schema",
    "https://json-schema.org/draft/2019-09/schema",
}


def _integer(token):
    # Keep oversized coefficients decimal, even on hosts with no configured
    # int conversion limit. The JSON decoder has already checked the syntax.
    if len(token) > _MAX_INT_DIGITS + (token[0] == "-"):
        return Decimal(token)
    try:
        return int(token)
    except ValueError:  # A host may set a lower limit.
        return Decimal(token)


def compact_number(value, budget):
    """Keep exact integers representable in validation errors and JSON examples."""
    limit = getattr(sys, "get_int_max_str_digits", lambda: 0)() or budget
    limit = min(limit, budget)
    if type(value) is int:
        # 2**3 < 10. Avoid converting ordinary integers to Decimal and back.
        if value.bit_length() <= 3 * limit:
            return value
        value = Decimal(value)
    if not value.is_finite():
        raise ValueError("non-finite number")
    if not value:
        return 0
    if value.adjusted() < limit and value == value.to_integral_value():
        return int(value)
    return value


def schema_json(data):
    """Decode numbers exactly for comparison, including fractions and exponents."""
    def invalid_number(value):
        raise ValueError(f"Invalid JSON number: {value}")

    try:
        return json.loads(data, parse_int=_integer, parse_float=Decimal, parse_constant=invalid_number)
    except InvalidOperation as exc:
        raise ValueError("Invalid schema number") from exc


def literal(value):
    """Preserve JSON data verbatim except for Python's True == 1 and False == 0."""
    if isinstance(value, bool):
        return (bool, value)  # JSON arrays are lists, never tuples.
    if isinstance(value, list):
        return [literal(item) for item in value]
    if isinstance(value, dict):
        return {key: literal(item) for key, item in value.items()}
    return value


def names(value, keyword):
    if (not isinstance(value, list) or not all(isinstance(s, str) for s in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"Expected unique strings in {keyword}")
    return sorted(value)


def signature(schema, dialect=""):
    """Normalize schema positions only. A property or const may itself use keyword names."""
    if isinstance(schema, bool):
        return literal(schema)
    if not isinstance(schema, dict):
        raise ValueError("Expected a schema object or boolean")
    if "$schema" in schema:
        if not isinstance(schema["$schema"], str):
            raise ValueError("Invalid schema dialect")
        dialect = schema["$schema"].removesuffix("#")
    result = {}
    for key, value in schema.items():
        if key == "description":
            if not isinstance(value, str):
                raise ValueError("Invalid schema description")
            continue
        if key == "required":
            result[key] = names(value, key)
        elif key == "type":
            types = [value] if isinstance(value, str) else names(value, key)
            if not types or not TYPES.issuperset(types):
                raise ValueError("Invalid schema type")
            result[key] = types
        elif key in SCHEMA_MAPS or key in ("dependencies", "dependentRequired"):
            if not isinstance(value, dict):
                raise ValueError(f"Expected an object in {key}")
            children = {}
            for name, child in value.items():
                if key == "dependentRequired" or (key == "dependencies" and isinstance(child, list)):
                    children[name] = names(child, key)
                else:
                    children[name] = signature(child, dialect)
            result[key] = children
        elif key in SCHEMA_LISTS or (key == "items" and isinstance(value, list)
                                     and dialect in TUPLE_DIALECTS):
            if not isinstance(value, list) or not value:
                raise ValueError(f"Expected a nonempty array of schemas in {key}")
            result[key] = [signature(child, dialect) for child in value]
        elif key in SUBSCHEMAS:
            result[key] = signature(value, dialect)
        else:
            if key == "enum" and not isinstance(value, list):
                raise ValueError("Expected an array in enum")
            result[key] = literal(value)
    return result


def schemas(tools):
    if not isinstance(tools, list) or not tools:
        raise ValueError("Expected a nonempty tool catalog")
    result = {}
    for tool in tools:
        if not isinstance(tool, dict):
            raise ValueError("Invalid tool definition")
        name = tool.get("name")
        # The native verifier reads one tool per line with str.splitlines().
        if (not isinstance(name, str) or name.splitlines() != [name]
                or "\0" in name or name in result):
            raise ValueError("Invalid or duplicate tool name")
        if not isinstance(tool.get("inputSchema"), dict):
            raise ValueError("Invalid input schema")
        if "outputSchema" in tool and not isinstance(tool["outputSchema"], dict):
            raise ValueError("Invalid output schema")
        inputs = signature(tool["inputSchema"])
        if "type" in inputs and "object" not in inputs["type"]:
            raise ValueError(f"Input schema for {name} must allow a JSON object")
        output = signature(tool["outputSchema"]) if "outputSchema" in tool else None
        result[name] = (inputs, output)
    return result
