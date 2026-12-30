"""Static outcomes for JSON Schema applicators in the offline output verifier."""
from jsonschema import SchemaError

if __package__:
    from .generated_annotations import annotations, prefix_size, remaining_names, uncovered_properties
    from .generated_conditions import (CYCLE, KINDS, Condition, FieldSelector, across_types,
                                       paths_of, requirement, simple)
    from .generated_coverage import field_kinds
    from .generated_guards import (ALL_ERRORS, ANNOTATIONS, FIRST, alternatives, child_outcome,
                                   combine, conditional, contains_outcome, correlate, dependency,
                                   guarded, has_loop, member_outcome, negate, no_safe_match)
    from .generated_resources import LEGACY
else:
    from generated_annotations import annotations, prefix_size, remaining_names, uncovered_properties
    from generated_conditions import (CYCLE, KINDS, Condition, FieldSelector, across_types,
                                      paths_of, requirement, simple)
    from generated_coverage import field_kinds
    from generated_guards import (ALL_ERRORS, ANNOTATIONS, FIRST, alternatives, child_outcome,
                                  combine, conditional, contains_outcome, correlate, dependency,
                                  guarded, has_loop, member_outcome, negate, no_safe_match)
    from generated_resources import LEGACY


OBJECT = {"properties", "patternProperties", "additionalProperties", "propertyNames",
          "dependentRequired", "dependentSchemas", "dependencies", "unevaluatedProperties",
          "minProperties", "maxProperties", "required"}
ARRAY = {"items", "additionalItems", "prefixItems", "contains", "uniqueItems",
         "minItems", "maxItems", "unevaluatedItems"}
NUMBER = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf"}
STRING = {"format", "minLength", "maxLength", "pattern"}


def _active(key, kind):
    if key in OBJECT:
        return kind == "object"
    if key in ARRAY:
        return kind == "array"
    if key in NUMBER:
        return kind in ("number", "integer")
    return key not in STRING or kind == "string"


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
            target = resolver.lookup(rule, key)
            yield visit(target.contents, target.resolver, kind, mode)
        elif key in ("allOf", "anyOf", "oneOf"):
            yield alternatives(key, rule, child, mode)
        elif key == "not":
            yield negate(child(rule, FIRST))
        elif key == "if":
            yield conditional(node, child(rule, FIRST), child)
        elif key in ("properties", "dependentSchemas", "dependentRequired", "dependencies"):
            for name, sub in rule.items():
                if key == "properties":
                    outcome = descend(sub, resolver, None, mode, field=name)
                    outcome = correlate(outcome, sub, resolver.at(sub), field=name)
                else:
                    # Dependencies keep the trigger and rule on the same object.
                    outcome = requirement(sub) if isinstance(sub, list) else child(sub)
                yield dependency(name, outcome)
        elif key in ("unevaluatedProperties", "unevaluatedItems"):
            coverage = visit(node, resolver, kind, ANNOTATIONS)
            if kind == "array":
                yield guarded(coverage, lambda: member_outcome(descend(rule, resolver, None, FIRST),
                                                               position=prefix_size(node) + 1))
            else:
                yield uncovered_properties(node, coverage,
                                           lambda field: descend(rule, resolver, None, ALL_ERRORS, field=field))
        elif key == "patternProperties":
            for expr, sub in rule.items():
                field = FieldSelector(pattern=expr)
                yield member_outcome(descend(sub, resolver, None, mode, field=field), field=field)
        elif key in ("prefixItems", "propertyNames", "items", "additionalItems", "additionalProperties"):
            # JSON object keys are strings. Field values can be any JSON type.
            rules = rule if isinstance(rule, list) else [rule]
            shape = "string" if key == "propertyNames" else None
            field = remaining_names(node) if key == "additionalProperties" else None
            tail = key in ("items", "additionalItems") and not isinstance(rule, list)
            offset = prefix_size(node) if tail else 0
            for index, sub in enumerate(rules, 1 + offset):
                value = descend(sub, resolver, shape, mode, field=field)
                yield member_outcome(value, position=index, field=field)
        elif key == "contains":
            minimum, maximum = 1, None
            if node.dialect not in LEGACY:
                minimum, maximum = node.get("minContains", 1), node.get("maxContains")
            yield contains_outcome(descend(rule, resolver, None, FIRST), minimum, maximum)
        else:
            yield simple(key, rule, kind)


def check_aliases(declarations, aliases):
    """Named definitions must terminate even when the current output omits them."""
    for start in declarations:
        path = set()
        while start in aliases:
            path.add(start)
            start = aliases.pop(start)
            if start in path:
                raise SchemaError("Circular chain of output $ref values")


def check_cycles(schema, resolver):
    """Track the instance type, caller scope and validation mode on each path."""
    pending = [(schema, resolver, "object", FIRST)]
    results = {}
    provisional, delayed = [], []

    def descend(node, parent, kind, mode, field=None):
        if isinstance(node, bool):
            return node
        state = (node, parent.at(node), kind, mode)
        # A nested schema may prove an unconditional match, but a back edge
        # through data is legal. Check it independently after the parent.
        provisional.append(set())
        if field is None:
            summary = visit(*state)
        else:
            summary = {k: paths_of(visit(node, state[1], k, mode)) for k in sorted(KINDS)}
        # A cycle may cross an in-progress parent. Discard even conditional
        # loops at this boundary until the child is checked independently.
        for key in provisional.pop():
            del results[key]
        # A child is checked independently only if its entire parent path is viable.
        delayed.append((field, state))
        return child_outcome(summary, len(delayed) - 1, field)

    def visit(node, resolver, kind, mode):
        if isinstance(node, bool):
            return True if mode == ANNOTATIONS else node
        key = id(node), kind, mode, resolver.base, resolver.callers
        if key not in results:
            results[key] = CYCLE
            if kind is None or isinstance(kind, frozenset):
                results[key] = across_types(lambda shape: visit(node, resolver, shape, mode), kind or KINDS)
            elif mode == ANNOTATIONS:
                # Annotation collection can recheck later branches even when
                # an earlier branch already covered every location.
                results[key] = combine(annotations(node, resolver, kind, visit, descend), exhaustive=True)
            else:
                values = outcomes(node, resolver, kind, mode, visit, descend)
                value = combine(values, exhaustive=mode == ALL_ERRORS)
                results[key] = correlate(value, node, resolver)
            if provisional and has_loop(results[key]):
                provisional[-1].add(key)
        return results[key]

    seen = set()
    while pending:
        result = visit(*pending.pop())
        if no_safe_match(result):
            raise SchemaError("Circular output references on the same instance")
        if not isinstance(result, Condition):
            continue
        for index, paths in result.children:
            field, (node, scope, kind, mode) = delayed[index]
            if field is not None:
                kind = field_kinds(paths, field)
                if not kind:
                    continue
            marker = id(node), scope, kind, mode
            if marker not in seen:
                pending.append((node, scope, kind, mode))
                seen.add(marker)
