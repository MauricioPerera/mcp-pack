"""Canonical identities for assertions, with explicit schema and data positions."""
from collections import Counter

from jsonschema import Draft4Validator

if __package__:
    from .generated_conjunctions import conjunction
    from .generated_resources import LEGACY
    from .tool_schemas import SCHEMA_LISTS, SCHEMA_MAPS, SUBSCHEMAS
else:
    from generated_conjunctions import conjunction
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


def _assertion(key, value, scope, cache, annotations):
    def child(rule):
        return _identity(rule, scope.at(rule), cache, annotations)

    if key in LINKS:
        return "$ref", _identity(*scope.lookup(value, key), cache, annotations)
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


def _identity(rule, scope, cache, annotations=False):
    inverse, seen = False, set()
    while isinstance(rule, dict):
        state = id(rule), scope.base, scope.callers, annotations
        if state in seen or (state in cache and cache[state] is None):
            return (id(rule), scope.base, scope.bindings()), inverse
        if state in cache:
            break
        seen.add(state)
        keys = _keywords(rule)
        if keys == {"not"} and not annotations:
            rule, inverse = rule["not"], not inverse
            scope = scope.at(rule)
        elif len(keys) == 1 and keys <= LINKS:
            key = next(iter(keys))
            rule, scope = scope.lookup(rule[key], key)
        else:
            cache[state] = None  # Mark recursive edges through shared targets.
            context = annotations or not keys.isdisjoint({"unevaluatedProperties", "unevaluatedItems"})
            fields = frozenset(_assertion(k, rule[k], scope, cache, context) for k in keys)
            cache[state] = conjunction(rule.dialect, fields, context)
            break
    test, negated = (rule, False) if isinstance(rule, bool) else cache[state]
    inverse = inverse != negated
    return (test != inverse, False) if isinstance(test, bool) else (test, inverse)
