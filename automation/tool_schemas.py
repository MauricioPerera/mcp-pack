"""Catalog comparison shared by the standalone verifier and the portable builder."""
from decimal import Decimal, InvalidOperation
import json
import re
import sys

if __package__:
    from .generated_identifiers import anchor_key, declared_address
    from .schema_paths import pointer, resolve_uri
else:
    from generated_identifiers import anchor_key, declared_address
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


def _enum_value(value):
    """Draft 4 requires unique JSON values, including arrays and objects."""
    if isinstance(value, dict):
        return dict, frozenset((k, _enum_value(v)) for k, v in value.items())
    if isinstance(value, list):
        return list, tuple(map(_enum_value, value))
    return literal(value)


def _valid_declarations(node, draft):
    vocabulary = node.get("$vocabulary", {})
    if not isinstance(vocabulary, dict) or not all(isinstance(v, bool) for v in vocabulary.values()):
        return False
    # Modern meta-schemas constrain the old dependencies container even
    # though its entries do not introduce active scopes or references.
    dependencies = node.get("dependencies", {})
    if not isinstance(dependencies, dict):
        return False
    for rule in dependencies.values():
        if isinstance(rule, list):
            names(rule, "dependencies")
        elif not isinstance(rule, bool) and not _promotable(rule, draft):
            return False
    return True


def _valid_keywords(node, draft):
    """Check scalar constraints that can disqualify an optional resource.

    The signature already checks containers, names and types. Do not impose
    these extra restrictions on ordinary data or on the portable CLI's root.
    """
    if "$schema" in node:
        draft = node["$schema"].removesuffix("#")
    old = draft in _LEGACY
    strings = {"title", "format", "pattern", "$ref", "id" if draft == _DRAFT4 else "$id"}
    flags = {"uniqueItems"}
    counts = {"minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties"}
    bounds = {"multipleOf", "minimum", "maximum"}
    if draft == _DRAFT4:
        for key in ("minimum", "maximum"):
            switch = "exclusive" + key.capitalize()
            if switch in node and (key not in node or not isinstance(node[switch], bool)):
                return False
        if node.get("required") == [] or node.get("enum") == []:
            return False
        values = node.get("enum", ())
        if len(set(map(_enum_value, values))) != len(values):
            return False
    else:
        bounds.update({"exclusiveMinimum", "exclusiveMaximum"})
        if "examples" in node and not isinstance(node["examples"], list):
            return False
        for pattern in node.get("patternProperties", ()):
            re.compile(pattern)
    if draft not in (_DRAFT4, _DRAFT6):
        strings.update({"$comment", "contentEncoding", "contentMediaType"})
        flags.add("readOnly")
    if not old:
        if not _valid_declarations(node, draft):
            return False
        counts.update({"minContains", "maxContains"})
        flags.update({"writeOnly", "deprecated"})
        strings.add("$recursiveRef")
        anchors = {"$anchor"}
        if draft == _DRAFT2019:
            flags.add("$recursiveAnchor")
            pattern = r"[A-Za-z][-A-Za-z0-9.:_]*"
        else:
            strings.add("$dynamicRef")
            anchors.update({"$dynamicAnchor", "$recursiveAnchor"})
            pattern = r"[A-Za-z_][-A-Za-z0-9._]*"
        if any(not isinstance(node[k], str) or not re.fullmatch(pattern, node[k]) for k in anchors & node.keys()):
            return False
        if isinstance(node.get("$id"), str) and node["$id"].partition("#")[2]:
            return False
    if any(not isinstance(node[k], str) for k in strings & node.keys()):
        return False
    if any(not isinstance(node[k], bool) for k in flags & node.keys()):
        return False
    for key in (bounds | counts) & node.keys():
        value = node[key]
        if type(value) not in (int, float, Decimal):
            return False
        if key in counts and (value < 0 or Decimal(value) != Decimal(value).to_integral_value()):
            return False
        if key == "multipleOf" and value <= 0:
            return False
    if "pattern" in node:
        re.compile(node["pattern"])
    for path, child in _children(node, draft):
        if isinstance(child, dict) and not _valid_keywords(child, draft):
            return False
        if draft == _DRAFT4 and path[0] not in ("additionalProperties", "additionalItems"):
            if isinstance(child, bool) or child == []:
                return False
    return True


def _promotable(node, draft):
    """An invalid optional target contributes neither IDs nor child scopes."""
    try:
        _signature(node, draft, (), {})
        return _valid_keywords(node, draft)
    except (ValueError, re.error, OverflowError):
        return False


def _index(root, dialect, explicit):
    """Discover scopes before following pointers. A promoted parent may rebase a child."""
    scopes, resources, anchors, links = {}, {}, {}, []

    def visit(node, path, base, draft, active):
        if not isinstance(node, dict):
            return
        if isinstance(node.get("$schema"), str):
            draft = node["$schema"].removesuffix("#")
        hidden = draft in _LEGACY and "$ref" in node
        key = "id" if draft == _DRAFT4 else "$id"
        try:
            base, anchor = declared_address(base, node, key, draft in _LEGACY)
        except ValueError:
            anchor = None  # Schema validation reports invalid URIs separately.
        if not path or anchor == "":
            resources[base] = path, node
        if draft in _LEGACY and anchor:
            anchors[base, anchor] = path, node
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
            if _promotable(explicit[path], draft):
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
                if fragment and not fragment.startswith("/"):
                    path, node = anchors[anchor_key(uri, fragment)]
                else:
                    path, node = resources[uri]
                    if fragment:
                        suffix, node = pointer(node, fragment)
                        path += suffix
            except (LookupError, ValueError):
                continue  # External and unresolved targets remain opaque.
            # Keep independent destinations even if an earlier pointer already
            # indexed them as children of a potentially malformed schema.
            if isinstance(node, dict):
                found[path] = node
        if found.keys() == explicit.keys():
            return {path: scopes[path][0] if path in scopes else None for path in found}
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
        if targets[path] is not None:
            return _signature(value, targets[path], path, targets)
        # Keep the malformed container as data. Independently addressed
        # descendants may still be schemas in the nearest valid scope.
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
