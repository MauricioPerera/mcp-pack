"""Scoped predicates used by the static JSON Schema path analysis."""
import re

if __package__:
    from .generated_guards import MAX_TERMS, NONEMPTY, correlate, dependency, negate, requirement
else:
    from generated_guards import MAX_TERMS, NONEMPTY, correlate, dependency, negate, requirement


JSON_TYPES = {"null", "boolean", "object", "array", "number", "string"}


def guard(rule, resolver, result):
    """Keep an opaque condition and its negation tied to the same resource."""
    if isinstance(rule, bool) or isinstance(result, bool):
        return result
    inverse, seen = False, set()
    scope = resolver.at(rule)
    while isinstance(rule, dict) and len(rule) == 1:
        if id(rule) in seen:
            return result
        seen.add(id(rule))
        if "not" in rule:
            inverse = not inverse
            rule = rule["not"]
            scope = scope.at(rule)
        elif "$ref" in rule:
            rule, scope = scope.lookup(rule["$ref"])
        else:
            break
    token = ("guard", scope.base, scope.callers, getattr(rule, "dialect", None), repr(rule))
    return correlate(result, token, inverse)


def known_keys(document):
    """Patterns can constrain named fields without enumerating arbitrary keys."""
    names = set()
    for node in document.nodes:
        for key in ("properties", "required", "dependencies", "dependentSchemas", "dependentRequired"):
            fields = node.get(key)
            if isinstance(fields, (dict, list)):
                for name in fields:
                    if isinstance(name, str):
                        names.add(name)
                        if len(names) >= MAX_TERMS:
                            return names
    return names


def patterns(rule, resolver, mode, descend, names, object_only):
    for pattern, sub in rule.items():
        value = descend(sub, resolver, None, mode)
        if value is False:
            for name in names:
                if re.search(pattern, name):
                    yield dependency(name, False, object_only=object_only)
        # Other names may also match, so presence of the named keys alone
        # cannot prove that a pattern succeeds.
        if value is not True:
            yield None


def simple(key, rule, kind, missing):
    """Infer a constant only when it holds for the known instance type."""
    if key == "type":
        types = rule if isinstance(rule, list) else [rule]
        if kind:
            if kind == "number" and "integer" in types and "number" not in types:
                return None
            return kind in types or (kind == "integer" and "number" in types)
        if all(isinstance(t, str) for t in types) and JSON_TYPES.issubset(types):
            return True
    if key in ("const", "enum") and kind in ("object", "array", "string"):
        cls = {"object": dict, "array": list, "string": str}[kind]
        if not any(isinstance(value, cls) for value in ([rule] if key == "const" else rule)):
            return False
    if key in ("minProperties", "minItems", "minLength") and rule == 0:
        return True
    if kind == "object" and type(rule) is int:
        if NONEMPTY in missing and key in ("minProperties", "maxProperties"):
            return key == "maxProperties"
        if key == "minProperties":
            return requirement([("size", rule)])
        if key == "maxProperties":
            return negate(requirement([("size", rule + 1)]))
    if key == "required" and isinstance(rule, list):
        if kind == "object" and rule and (NONEMPTY in missing or not missing.isdisjoint(rule)):
            return False
        return requirement(rule)
    if key == "uniqueItems" and rule is False:
        return True
    return None
