"""Canonical identities for assertions, with explicit schema and data positions."""
from collections import Counter

from jsonschema import Draft4Validator

if __package__:
    from .generated_resources import LEGACY
    from .tool_schemas import SCHEMA_LISTS, SCHEMA_MAPS, SUBSCHEMAS
else:
    from generated_resources import LEGACY
    from tool_schemas import SCHEMA_LISTS, SCHEMA_MAPS, SUBSCHEMAS


LINKS = {"$ref", "$dynamicRef", "$recursiveRef"}


def _literal(value):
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
        switches = (("minimum", "exclusiveMinimum"), ("maximum", "exclusiveMaximum"))
        active.update(flag for bound, flag in switches if bound in active and rule.get(flag) is True)
    return active


def _assertion(key, value, scope, cache):
    def child(rule):
        return _identity(rule, scope.at(rule), cache)

    if key in LINKS:
        return "$ref", _identity(*scope.lookup(value, key), cache)
    if key in ("const", "enum"):
        return "enum", frozenset(map(_literal, [value] if key == "const" else value))
    if key in ("type", "required"):
        values = frozenset([value] if isinstance(value, str) else value)
        return key, values - {"integer"} if key == "type" and "number" in values else values
    if key in SCHEMA_MAPS or key in ("dependencies", "dependentRequired"):
        # A map is not a schema, even if a pointer independently targets it.
        return key, frozenset((name, frozenset(rule) if isinstance(rule, list) else child(rule))
                              for name, rule in value.items())
    if key in ("allOf", "anyOf"):
        return key, frozenset(map(child, value)) - ({(True, False)} if key == "allOf" else set())
    if key == "oneOf":
        return key, frozenset(Counter(map(child, value)).items())
    if key in SCHEMA_LISTS or (key == "items" and isinstance(value, list)):
        return key, tuple(map(child, value))
    if key in SUBSCHEMAS:
        return key, child(value)
    return key, _literal(value)


def identity(rule, scope):
    """Follow pure aliases and negations using the selected resource at each hop."""
    return _identity(rule, scope, {})


def _conjunction(dialect, fields):
    """Unwrap a lone predicate intact, including the sibling of a neutral allOf."""
    children = dict(fields).get("allOf", ())
    if len(fields) == len(children) == 1:
        return next(iter(children))
    terms = {item for item in fields if item[0] != "allOf"}
    if not children and len(terms) == 1:
        key, value = next(iter(terms))
        if key in ("not", "$ref"):
            return value[0], value[1] != (key == "not")
    for test, inverse in children:
        if inverse or not isinstance(test, tuple) or test[0] is not dialect:
            return (dialect, fields), False
        terms.update(test[1])
    coupled = {"additionalProperties", "additionalItems", "items", "exclusiveMinimum", "exclusiveMaximum",
               "unevaluatedProperties", "unevaluatedItems", "if", "then", "else", "minContains", "maxContains"}
    if children and any(k in coupled for k, _ in terms):
        return (dialect, fields), False
    return ((dialect, frozenset(terms)) if terms else True), False


def _identity(rule, scope, cache):
    inverse, seen = False, set()
    while isinstance(rule, dict):
        state = id(rule), scope.base, scope.callers
        if state in seen or (state in cache and cache[state] is None):
            return (id(rule), scope.base, scope.bindings()), inverse
        if state in cache:
            break
        seen.add(state)
        keys = _keywords(rule)
        if keys == {"not"}:
            rule, inverse = rule["not"], not inverse
            scope = scope.at(rule)
        elif len(keys) == 1 and keys <= LINKS:
            key = next(iter(keys))
            rule, scope = scope.lookup(rule[key], key)
        else:
            cache[state] = None  # Mark recursive edges through shared targets.
            fields = frozenset(_assertion(k, rule[k], scope, cache) for k in keys)
            cache[state] = _conjunction(rule.dialect, fields)
            break
    test, negated = (rule, False) if isinstance(rule, bool) else cache[state]
    inverse = inverse != negated
    return (test != inverse, False) if isinstance(test, bool) else (test, inverse)
