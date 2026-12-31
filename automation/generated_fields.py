"""Find sample values in declarations that apply together to one required field."""
from copy import copy
import re

if __package__:
    from .generated_bounds import number_candidates, numeric_constraints
    from .generated_choices import SAMPLE_ERRORS, field_choices
    from .generated_numbers import schema_numbers, wire_arguments
else:
    from generated_bounds import number_candidates, numeric_constraints
    from generated_choices import SAMPLE_ERRORS, field_choices
    from generated_numbers import schema_numbers, wire_arguments


def field_rules(parts, name):
    """An additionalProperties rule applies only within its own object fragment."""
    for node, scope, depth in parts:
        props = node.get("properties", {})
        matched = name in props
        if matched:
            yield props[name], scope, depth
        for pattern, rule in node.get("patternProperties", {}).items():
            if re.search(pattern, name):
                yield rule, scope, depth
                matched = True
        if not matched and "additionalProperties" in node:
            yield node["additionalProperties"], scope, depth


def _kinds(declarations):
    allowed = None
    for rule, _, _ in declarations:
        if isinstance(rule, dict) and "type" in rule:
            kind = rule["type"]
            types = set(kind) if isinstance(kind, list) else {kind}
            if "number" in types:
                types.add("integer")
            allowed = types if allowed is None else allowed & types
    if allowed is None:
        return (None,)
    if not allowed:
        raise ValueError("Incompatible field types")
    order = ("number", "integer", "string", "boolean", "object", "array", "null")
    return tuple(kind for kind in order if kind in allowed)


def _options(parts, alternatives):
    varied = bool(alternatives) or any(isinstance(r, dict) and isinstance(r.get("type"), list)
                                       and len(r["type"]) > 1 for r, _, _ in parts)
    for kind in _kinds(parts):
        for rule, scope, depth in parts:
            if kind and isinstance(rule, dict) and rule.get("type") != kind:
                rule = copy(rule)
                rule["type"] = kind
            yield rule, scope, depth
            if isinstance(rule, dict) and ("default" in rule or "examples" in rule):
                # Try the remaining hints even when only one type is possible.
                for i, example in enumerate(rule.get("examples", ())):
                    if i or "default" in rule:
                        yield {"const": example}, scope, depth
                if varied:
                    plain = copy(rule)
                    plain.pop("default", None)
                    plain.pop("examples", None)
                    yield plain, scope, depth
        if kind in ("integer", "number") and (len(parts) > 1 or alternatives):
            try:
                combined = numeric_constraints(parts, kind)
                level = max(d for _, _, d in parts)
                for number in number_candidates(combined, kind, False):
                    yield {"const": number}, parts[0][1], level
            except SAMPLE_ERRORS:
                continue
    # A default or an example can mask the first enum value in the ordinary sample.
    for rule, scope, depth in parts:
        if isinstance(rule, dict):
            for value in rule.get("enum", ()):
                yield {"const": value}, scope, depth


def field_value(check, name, rules, sample, budget, max_depth, max_fields):
    """Keep each rule's resolver and validate the JSON value against every original rule."""
    def validated(raw, selected):
        candidate = wire_arguments({name: raw})
        if candidate is not None:
            value = schema_numbers(candidate[name])
            if all(next(check.descend(value, part, resolver=local.at(part)), None) is None
                   for part, local, _ in (*selected, *rules)):
                return candidate

    for parts, selected in field_choices(rules, budget, max_depth):
        try:
            for rule, scope, depth in _options(parts, selected):
                if budget[0] <= 0:
                    break
                try:
                    raw = sample(rule, scope, name, depth=depth, budget=budget)
                    candidate = validated(raw, selected)
                    if candidate is not None:
                        return candidate[name]
                except SAMPLE_ERRORS:
                    continue

            # An object may need properties from different fragments of this branch.
            objects = [(r, s, d + 1) for r, s, d in parts if isinstance(r, dict)]
            needed = {k: (s, d) for r, s, d in objects for k in r.get("required", ())}
            if needed and len(needed) <= max_fields and budget[0] > 0:
                budget[0] -= 1
                values = {}
                for key in sorted(needed):
                    local, depth = needed[key]
                    children = list(field_rules(objects, key)) or [({}, local, depth)]
                    values[key] = field_value(check, key, children, sample, budget, max_depth, max_fields)
                candidate = validated(values, selected)
                if candidate is not None:
                    return candidate[name]
        except SAMPLE_ERRORS:
            continue
    raise ValueError("No compatible field example")
