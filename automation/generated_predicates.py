"""Canonical identities for assertions, with explicit schema and data positions."""
from jsonschema import Draft4Validator

if __package__:
    from .generated_resources import LEGACY
    from .tool_schemas import SCHEMA_LISTS, SCHEMA_MAPS, SUBSCHEMAS
else:
    from generated_resources import LEGACY
    from tool_schemas import SCHEMA_LISTS, SCHEMA_MAPS, SUBSCHEMAS


LINKS = {"$ref", "$dynamicRef", "$recursiveRef"}


def _literal(value):
    # An indexed pointer destination may occur here as plain JSON data too.
    if isinstance(value, dict):
        return dict, frozenset((name, _literal(v)) for name, v in value.items())
    if isinstance(value, list):
        return list, tuple(map(_literal, value))
    return type(value), value


def _keywords(rule):
    active = rule.keys() & rule.dialect.VALIDATORS.keys()
    if "$ref" in active and rule.dialect in LEGACY:
        return {"$ref"}
    if "if" in active:
        active.update(rule.keys() & {"then", "else"})
    if "contains" in active and rule.dialect not in LEGACY:
        active.update(rule.keys() & {"minContains", "maxContains"})
    if rule.dialect is Draft4Validator:
        # Draft 4 reads these switches inside the minimum/maximum validators.
        for bound, flag in (("minimum", "exclusiveMinimum"), ("maximum", "exclusiveMaximum")):
            if bound in active and rule.get(flag) is True:
                active.add(flag)
    return active


def _assertion(key, value, scope, cache):
    def child(rule):
        return _identity(rule, scope.at(rule), cache)

    if key in LINKS:
        # A sibling assertion keeps the reference in the conjunction. Its
        # own identity depends on the selected destination, not the caller.
        return "$ref", _identity(*scope.lookup(value, key), cache)
    if key in ("const", "enum"):
        values = [value] if key == "const" else value
        return "enum", frozenset(map(_literal, values))
    if key in ("type", "required"):
        values = frozenset([value] if isinstance(value, str) else value)
        if key == "type" and "number" in values:
            values -= {"integer"}
        return key, values
    if key in SCHEMA_MAPS or key in ("dependencies", "dependentRequired"):
        # A map is not a schema, even if a pointer independently targets it.
        return key, frozenset((name, frozenset(rule) if isinstance(rule, list) else child(rule))
                              for name, rule in value.items())
    if key == "allOf":
        # Only the predicate identity is unordered. Validation keeps its original traversal.
        return key, frozenset(map(child, value))
    if key in SCHEMA_LISTS or (key == "items" and isinstance(value, list)):
        return key, tuple(map(child, value))
    if key in SUBSCHEMAS:
        return key, child(value)
    return key, _literal(value)


def identity(rule, scope):
    """Follow pure aliases and negations using the selected resource at each hop."""
    return _identity(rule, scope, {})


def _identity(rule, scope, cache):
    inverse, seen = False, set()
    while isinstance(rule, dict):
        state = id(rule), scope.base, scope.callers
        if state in seen or (state in cache and cache[state] is None):
            return (id(rule), scope.base, scope.bindings()), inverse
        if state in cache:
            return cache[state], inverse
        seen.add(state)
        keys = _keywords(rule)
        if keys == {"not"}:
            inverse = not inverse
            rule = rule["not"]
            scope = scope.at(rule)
        elif len(keys) == 1 and keys <= LINKS:
            key = next(iter(keys))
            rule, scope = scope.lookup(rule[key], key)
        else:
            # Normalize a shared target once and leave a distinct marker on
            # recursive edges. Neither case should expand a reference graph.
            cache[state] = None
            fields = frozenset(_assertion(k, rule[k], scope, cache) for k in keys)
            cache[state] = rule.dialect, fields
            return cache[state], inverse
    return rule, inverse
