"""Catalog comparison shared by the standalone verifier and the portable builder."""
from decimal import Decimal, InvalidOperation
import json
import sys
from urllib.parse import unquote

if __package__:
    from .schema_paths import pointer, resolve_uri
else:
    from schema_paths import pointer, resolve_uri


_MAX_INT_DIGITS = getattr(sys.int_info, "default_max_str_digits", 4300)


SCHEMA_MAPS = {"properties", "patternProperties", "definitions", "$defs", "dependentSchemas"}
SCHEMA_LISTS = {"allOf", "anyOf", "oneOf", "prefixItems"}
SUBSCHEMAS = {
    "additionalProperties", "additionalItems", "items", "contains", "propertyNames",
    "unevaluatedProperties", "unevaluatedItems", "contentSchema", "not", "if", "then", "else",
}
TYPES = {"object", "array", "string", "number", "integer", "boolean", "null"}
_DRAFT4 = "http://json-schema.org/draft-04/schema"
_DRAFT6 = "http://json-schema.org/draft-06/schema"
_DRAFT7 = "http://json-schema.org/draft-07/schema"
_DRAFT2019 = "https://json-schema.org/draft/2019-09/schema"
_LEGACY = {_DRAFT4, _DRAFT6, _DRAFT7}
TUPLE_DIALECTS = _LEGACY | {_DRAFT2019}
_LITERALS = {"const", "enum", "examples", "default"}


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


def _inactive(key, dialect):
    """The index and the catalog signature must agree on schema positions."""
    if key in {"$defs", "dependentSchemas", "dependentRequired", "contentSchema",
               "unevaluatedProperties", "unevaluatedItems"}:
        return dialect in _LEGACY
    if key == "dependencies":
        return dialect not in _LEGACY
    if key in {"if", "then", "else"}:
        return dialect in (_DRAFT4, _DRAFT6)
    if key in {"contains", "propertyNames"}:
        return dialect == _DRAFT4
    if key == "prefixItems":
        return dialect in TUPLE_DIALECTS
    return key == "additionalItems" and dialect not in TUPLE_DIALECTS


def _children(node, dialect):
    """Find declarations without treating data or dormant vocabulary as a schema."""
    for key, value in node.items():
        if _inactive(key, dialect):
            continue
        if (key in SCHEMA_MAPS or key == "dependencies") and isinstance(value, dict):
            for name, child in value.items():
                yield (key, name), child
        elif (key in SCHEMA_LISTS or key == "items") and isinstance(value, list):
            for index, child in enumerate(value):
                yield (key, index), child
        elif key in SUBSCHEMAS:
            yield (key,), value


def _index(root, dialect, explicit):
    """Discover scopes before following pointers. A promoted parent may rebase a child."""
    scopes, resources, anchors, links = {}, {}, {}, []

    def visit(node, path, base, draft, active):
        if not isinstance(node, dict):
            return
        if isinstance(node.get("$schema"), str):
            draft = node["$schema"].removesuffix("#")
        hidden = draft in _LEGACY and "$ref" in node
        identifier = node.get("id" if draft == _DRAFT4 else "$id")
        if isinstance(identifier, str) and not hidden:
            try:
                resolved, _, anchor = resolve_uri(base, identifier).partition("#")
                if anchor:
                    anchors[resolved, anchor] = path, node
                else:
                    base = resolved
                    resources[base] = path, node
            except ValueError:
                pass  # Schema validation reports invalid URIs separately.
        if not path:
            resources[base] = path, node
        if draft not in _LEGACY:
            for keyword in ("$anchor", "$dynamicAnchor"):
                if isinstance(node.get(keyword), str) and (keyword == "$anchor" or draft != _DRAFT2019):
                    anchors[base, node[keyword]] = path, node
        scopes[path] = draft, base
        if active or path in explicit:
            keys = ["$ref"]
            if draft not in _LEGACY:
                keys.append("$recursiveRef" if draft == _DRAFT2019 else "$dynamicRef")
            links.extend((base, node[k]) for k in keys if isinstance(node.get(k), str))
            active = not hidden
        for suffix, child in _children(node, draft):
            visit(child, path + suffix, base, draft, active)

    visit(root, (), "/", dialect, True)
    for path in sorted(explicit, key=len):
        if path not in scopes:
            parent = path[:-1]
            while parent not in scopes:
                parent = parent[:-1]
            draft, base = scopes[parent]
            visit(explicit[path], path, base, draft, True)
    return scopes, resources, anchors, links


def _targets(root, dialect):
    """Only actual local references can give opaque objects a second interpretation."""
    explicit, history = {}, set()
    while True:
        scopes, resources, anchors, links = _index(root, dialect, explicit)
        found = {}
        for base, reference in links:
            try:
                uri, _, fragment = resolve_uri(base, reference).partition("#")
                path, node = resources[uri]
                if fragment.startswith("/"):
                    suffix, node = pointer(node, fragment)
                    path += suffix
                elif fragment:
                    path, node = anchors[uri, unquote(fragment, errors="strict")]
            except (LookupError, ValueError):
                continue  # External and unresolved targets remain opaque.
            # Keep independent destinations even if an earlier pointer already
            # indexed them as children of a potentially malformed schema.
            if isinstance(node, dict):
                found[path] = node
        if found.keys() == explicit.keys():
            return frozenset(found)
        state = frozenset(found)
        if state in history:
            raise ValueError("Inconsistent scopes for explicit schema targets")
        history.add(state)
        explicit = found


def signature(schema, dialect=""):
    """Normalize schema positions only. Preserve each literal use of a shared object."""
    if isinstance(dialect, str):
        dialect = dialect.removesuffix("#")
    targets = _targets(schema, dialect) if isinstance(schema, dict) else {}
    return _signature(schema, dialect, (), targets)


def _extension(value, dialect, path, targets):
    if path in targets:
        try:
            return _signature(value, dialect, path, targets)
        except ValueError:
            # Keep the malformed container as data. A separate pointer can
            # still reach a child under the last valid ancestor's dialect.
            return {k: literal(v) if k in _LITERALS else _extension(v, dialect, path + (k,), targets)
                    for k, v in value.items()}
    if isinstance(value, dict):
        return {k: _extension(v, dialect, path + (k,), targets) for k, v in value.items()}
    if isinstance(value, list):
        return [_extension(v, dialect, path + (i,), targets) for i, v in enumerate(value)]
    return literal(value)


def _signature(schema, dialect, path, targets):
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
        if _inactive(key, dialect):
            result[key] = _extension(value, dialect, path + (key,), targets)
        elif key == "required":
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
                    children[name] = _signature(child, dialect, path + (key, name), targets)
            # A map can itself be a schema. Compare both of its interpretations.
            if path + (key,) in targets:
                children = (children, _extension(value, dialect, path + (key,), targets))
            result[key] = children
        elif key in SCHEMA_LISTS or (key == "items" and isinstance(value, list)
                                     and dialect in TUPLE_DIALECTS):
            if not isinstance(value, list) or not value:
                raise ValueError(f"Expected a nonempty array of schemas in {key}")
            result[key] = [_signature(child, dialect, path + (key, i), targets)
                           for i, child in enumerate(value)]
        elif key in SUBSCHEMAS:
            result[key] = _signature(value, dialect, path + (key,), targets)
        else:
            if key == "enum" and not isinstance(value, list):
                raise ValueError("Expected an array in enum")
            if targets and key not in _LITERALS:
                result[key] = _extension(value, dialect, path + (key,), targets)
            else:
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
