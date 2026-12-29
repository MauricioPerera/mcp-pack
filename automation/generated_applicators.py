"""Static outcomes for JSON Schema applicators in the offline output verifier."""
from jsonschema import SchemaError

if __package__:
    from .generated_guards import (ALL_ERRORS, ANNOTATIONS, CYCLE, FIRST, alternatives,
                                   combine, conditional, dependency, negate,
                                   no_safe_match, requirement, simple)
    from .generated_resources import LEGACY, children
else:
    from generated_guards import (ALL_ERRORS, ANNOTATIONS, CYCLE, FIRST, alternatives,
                                  combine, conditional, dependency, negate,
                                  no_safe_match, requirement, simple)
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


def _target(key, rule, resolver):
    return resolver.lookup(rule, key)


def annotations(node, resolver, kind, visit):
    """Find evaluated locations only if validation reaches unevaluated*.

    jsonschema tests each alternative for validity before collecting from
    that alternative. A failing allOf can stop before any collection at all.
    """
    def child(rule, mode=ANNOTATIONS):
        return visit(rule, resolver.at(rule), kind, mode)

    for key, rule in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key in ("$ref", "$dynamicRef", "$recursiveRef"):
            target = _target(key, rule, resolver)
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


def outcomes(node, resolver, kind, mode, visit, descend):
    """Follow the active dialect and keep data descent separate from same-instance calls."""
    def child(rule, how=mode):
        return visit(rule, resolver.at(rule), kind, how)

    for key, rule in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key != "$ref" and "$ref" in node and node.dialect in LEGACY:
            continue
        if not _active(key, kind):
            continue
        if key == "additionalItems" and not isinstance(node.get("items"), list):
            continue
        if key in ("$ref", "$dynamicRef", "$recursiveRef"):
            target = _target(key, rule, resolver)
            yield visit(target.contents, target.resolver, kind, mode)
        elif key in ("allOf", "anyOf", "oneOf"):
            yield alternatives(key, rule, child, mode)
        elif key == "not":
            yield negate(child(rule, FIRST))
        elif key == "if":
            yield conditional(node, child(rule, FIRST), child)
        elif key in ("properties", "dependentSchemas", "dependentRequired", "dependencies"):
            object_only = kind == "object" or node.get("type") in ("object", ["object"])
            for name, sub in rule.items():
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
            if key in ("patternProperties", "prefixItems", "propertyNames",
                       "items", "additionalItems", "additionalProperties",
                       "unevaluatedProperties", "unevaluatedItems"):
                # JSON object keys are strings. Field values can be any JSON type.
                if key == "patternProperties":
                    rules = rule.values()
                elif isinstance(rule, list):
                    rules = rule
                else:
                    rules = [rule]
                shape = "string" if key == "propertyNames" else None
                how = ALL_ERRORS if key == "unevaluatedProperties" else mode
                summaries = [descend(sub, resolver, shape, how) for sub in rules]
                yield True if all(s is True for s in summaries) else None
            else:
                for sub in children({key: rule}, node.dialect):
                    descend(sub, resolver, None, FIRST)
                yield simple(key, rule, kind)
                if not kind and key == "type" and isinstance(rule, str):
                    kind = rule


def check_cycles(schema, resolver):
    """Track the instance type, caller scope and validation mode on each path."""
    pending = [(schema, resolver, "object", FIRST)]
    results = {}

    def descend(node, parent, kind, mode):
        if isinstance(node, bool):
            return node
        state = (node, parent.at(node), kind, mode)
        # A nested schema may prove an unconditional match, but a back edge
        # through data is legal. Check it independently after the parent.
        pending.append(state)
        return visit(*state)

    def visit(node, resolver, kind, mode):
        if isinstance(node, bool):
            return node
        key = id(node), kind, mode, resolver.base, resolver.callers
        if key not in results:
            results[key] = CYCLE
            if mode == ANNOTATIONS:
                results[key] = annotations(node, resolver, kind, visit)
            else:
                values = outcomes(node, resolver, kind, mode, visit, descend)
                results[key] = combine(values, exhaustive=mode == ALL_ERRORS)
            if results[key] is CYCLE:
                # An ancestor may still be in progress across a data boundary.
                del results[key]
                return CYCLE
        return results[key]

    while pending:
        if no_safe_match(visit(*pending.pop())):
            raise SchemaError("Circular output references on the same instance")
