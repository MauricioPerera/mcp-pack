"""Static outcomes for JSON Schema applicators in the offline output verifier."""
from jsonschema import SchemaError

if __package__:
    from .generated_conditions import guard, known_keys, patterns, simple
    from .generated_guards import (ALL_ERRORS, ANNOTATIONS, CYCLE, EMPTY, FIRST, NONEMPTY,
                                   alternatives, combine, conditional, dependency, negate,
                                   no_safe_match, requirement)
    from .generated_resources import LEGACY, children
else:
    from generated_conditions import guard, known_keys, patterns, simple
    from generated_guards import (ALL_ERRORS, ANNOTATIONS, CYCLE, EMPTY, FIRST, NONEMPTY,
                                  alternatives, combine, conditional, dependency, negate,
                                  no_safe_match, requirement)
    from generated_resources import LEGACY, children


OBJECT = {"properties", "patternProperties", "additionalProperties", "propertyNames",
          "dependentRequired", "dependentSchemas", "dependencies", "unevaluatedProperties",
          "minProperties", "maxProperties", "required"}
ARRAY = {"items", "additionalItems", "prefixItems", "contains", "uniqueItems",
         "minItems", "maxItems", "unevaluatedItems"}
NUMBER = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf"}
STRING = {"format", "minLength", "maxLength", "pattern"}


def _active(key, kind):
    if not kind:
        return True
    if key in OBJECT:
        return kind == "object"
    if key in ARRAY:
        return kind == "array"
    if key in NUMBER:
        return kind in ("number", "integer")
    return key not in STRING or kind == "string"


def annotations(node, resolver, kind, visit):
    """Find evaluated locations only if validation reaches unevaluated*.

    jsonschema tests each alternative for validity before collecting from
    that alternative. A failing allOf can stop before any collection at all.
    """
    def child(rule, mode=ANNOTATIONS, absent=EMPTY):
        return visit(rule, resolver.at(rule), kind, mode, absent)

    for key, rule in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key in ("$ref", "$dynamicRef", "$recursiveRef"):
            target = resolver.lookup(rule, key)
            if visit(target.contents, target.resolver, kind, ANNOTATIONS) is CYCLE:
                return CYCLE
        elif key in ("allOf", "anyOf", "oneOf"):
            for branch in rule:
                valid = child(branch, FIRST)
                if valid is CYCLE or (valid is not False and child(branch) is CYCLE):
                    return CYCLE
        elif key == "if":
            valid = child(rule, FIRST)
            if (valid is True and child(rule) is CYCLE
                    or conditional(node, valid, child) is CYCLE):
                return CYCLE
    return None


def outcomes(node, resolver, kind, mode, visit, descend, missing, names):
    """Follow the active dialect and keep data descent separate from same-instance calls."""
    def child(rule, how=mode, absent=EMPTY):
        return visit(rule, resolver.at(rule), kind, how, absent)

    for key, rule in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key != "$ref" and "$ref" in node and node.dialect in LEGACY:
            continue
        if not _active(key, kind):
            continue
        if NONEMPTY in missing and key in ("properties", "patternProperties", "propertyNames",
                                           "additionalProperties", "dependencies", "dependentSchemas",
                                           "dependentRequired"):
            continue
        if key == "additionalItems" and not isinstance(node.get("items"), list):
            continue
        if key in ("$ref", "$dynamicRef", "$recursiveRef"):
            target = resolver.lookup(rule, key)
            yield visit(target.contents, target.resolver, kind, mode)
        elif key in ("allOf", "anyOf", "oneOf"):
            yield alternatives(key, rule, child, mode)
        elif key == "not":
            yield negate(child(rule, FIRST))
        elif key == "if":
            yield conditional(node, guard(rule, resolver, child(rule, FIRST)), child)
        elif key in ("properties", "patternProperties", "dependentSchemas", "dependentRequired", "dependencies"):
            object_only = kind == "object" or node.get("type") in ("object", ["object"])
            if key == "patternProperties":
                yield from patterns(rule, resolver, mode, descend, names, object_only)
                continue
            for name, sub in rule.items():
                if name in missing:
                    continue
                if key == "properties":
                    # An impossible value forbids its key. Conditions inside
                    # the value constrain a different instance.
                    value = descend(sub, resolver, None, mode)
                    outcome = value if isinstance(value, bool) else None
                else:
                    # Dependencies keep the trigger and rule on the same object.
                    outcome = (requirement(sub) if isinstance(sub, list)
                               else visit(sub, resolver.at(sub), "object", mode))
                yield dependency(name, outcome, object_only=object_only)
        else:
            if (key == "unevaluatedProperties" or
                    key == "unevaluatedItems" and not isinstance(node.get("items"), (dict, bool))):
                if visit(node, resolver, kind, ANNOTATIONS) is CYCLE:
                    yield CYCLE
            if key in ("prefixItems", "propertyNames",
                       "items", "additionalItems", "additionalProperties",
                       "unevaluatedProperties", "unevaluatedItems"):
                # JSON object keys are strings. Field values can be any JSON type.
                rules = rule if isinstance(rule, list) else [rule]
                shape = "string" if key == "propertyNames" else None
                how = ALL_ERRORS if key == "unevaluatedProperties" else mode
                summaries = [descend(sub, resolver, shape, how) for sub in rules]
                yield True if all(s is True for s in summaries) else None
            else:
                for sub in children({key: rule}, node.dialect):
                    descend(sub, resolver, None, FIRST)
                yield simple(key, rule, kind, missing)
                if not kind and key == "type" and isinstance(rule, str):
                    kind = rule


def check_cycles(schema, resolver):
    """Track the instance type, caller scope and validation mode on each path."""
    pending = [(schema, resolver, "object", FIRST)]
    results = {}
    names = known_keys(resolver.document)

    def descend(node, parent, kind, mode):
        if isinstance(node, bool):
            return node
        state = (node, parent.at(node), kind, mode)
        # A nested schema may prove an unconditional match, but a back edge
        # through data is legal. Check it independently after the parent.
        pending.append(state)
        return visit(*state)

    def visit(node, resolver, kind, mode, missing=EMPTY):
        def same(rule, scope, shape, how, absent=EMPTY):
            return visit(rule, scope, shape, how, frozenset(excluded) | absent)

        if isinstance(node, bool):
            return node
        key = id(node), kind, mode, resolver.base, resolver.callers, missing
        if key not in results:
            results[key] = CYCLE
            excluded = set(missing)
            if mode == ANNOTATIONS:
                results[key] = annotations(node, resolver, kind, same)
            else:
                values = outcomes(node, resolver, kind, mode, same, descend, excluded, names)
                results[key] = combine(values, exhaustive=mode == ALL_ERRORS, excluded=excluded)
            if results[key] is CYCLE:
                # An ancestor may still be in progress across a data boundary.
                del results[key]
                return CYCLE
        return results[key]

    while pending:
        if no_safe_match(visit(*pending.pop())):
            raise SchemaError("Circular output references on the same instance")
