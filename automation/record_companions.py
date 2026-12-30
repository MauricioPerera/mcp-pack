"""Collect the applicable declarations of one bounded input alternative."""
from collections import defaultdict

if __package__:
    from .generated_fields import SAMPLE_ERRORS, field_rules, field_value
    from .generated_numbers import schema_numbers
    from .generated_resources import LEGACY, references
    from .record_requirements import _condition, mandatory_fields
else:
    from generated_fields import SAMPLE_ERRORS, field_rules, field_value
    from generated_numbers import schema_numbers
    from generated_resources import LEGACY, references
    from record_requirements import _condition, mandatory_fields


class _Choice(Exception):
    """A previously unseen choice needs a separate attempt for each alternative."""


def _collect(check, known, choices, arms, budget, max_depth, max_fields, update):
    if update is None:
        required, parts, dependencies, guards = {}, [], defaultdict(list), {}
    else:
        required, parts, dependencies, guards, additions = update

    def require(names, depth):
        for name in names:
            required.setdefault(name, depth)
            if len(required) > max_fields:
                raise ValueError("too many fields")

    def visit(node, scope, depth):
        budget[0] -= 1
        if depth > max_depth or budget[0] < 0:
            raise ValueError("Excessive input conjunction")
        # A provisional arm can contain false. Only the final validator can reject it.
        if isinstance(node, bool):
            return
        if isinstance(node, list):
            require(node, depth)
            return
        scope = scope.at(node)
        for keyword, ref in references(node):
            visit(*scope.lookup(ref, keyword), depth + 1)
        if node.dialect in LEGACY and "$ref" in node:
            return
        require(node.get("required", ()), depth + 1)
        parts.append((node, scope, depth + 1))
        for child in node.get("allOf", ()):
            visit(child, scope, depth + 1)
        for op in ("oneOf", "anyOf"):
            if op in node:
                key = id(node), scope, op
                if key not in choices:
                    raise _Choice(key, node[op])
                visit(choices[key], scope, depth + 1)
        active = node.dialect.VALIDATORS
        for op in ("dependencies", "dependentSchemas", "dependentRequired"):
            if op in active:
                for key, rule in node.get(op, {}).items():
                    dependencies[key].append((rule, scope, depth + 1))
        if "if" in active and "if" in node:
            key = id(node), scope, depth + 1
            guards[key] = node
            if key in arms:
                visit(node[arms[key]], scope, depth + 1)

    if update is None:
        require(known, 1)
        visit(check.schema, check._resolver, 0)
    else:
        for key in additions:
            _, scope, depth = key
            visit(guards[key][arms[key]], scope, depth)
    while (trigger := next((k for k in required if k in dependencies), None)) is not None:
        for rule in dependencies.pop(trigger):
            visit(*rule)
    return required, parts, dependencies, guards


def _select(check, guards, required, args):
    selected = {}
    for key, node in guards.items():
        _, scope, _ = key
        guard = node["if"]
        yes, keys = _condition(guard, scope)
        if keys:
            yes = keys <= required.keys()
        elif yes is None:
            yes = next(check.descend(args, guard, resolver=scope.at(guard)), None) is None
        arm = "then" if yes else "else"
        # Boolean arms add no declarations. Their validity depends on the final call.
        if isinstance(node.get(arm), dict):
            selected[key] = arm
    return selected


def companion_sets(check, budget, max_depth, max_fields, sample, bindings):
    """Rebuild after an arm changes so stale requirements and values disappear."""
    values, fallback = {}, {}
    known = (*bindings, *mandatory_fields(check))

    def value(name, parts, depth):
        rules = list(field_rules(parts, name)) or [(fallback, check._resolver, depth)]
        # Unchanged declarations need not spend the sample budget again.
        key = name, tuple((id(rule), scope, level) for rule, scope, level in rules)
        if key not in values:
            values[key] = field_value(check, name, rules, sample, budget, max_depth, max_fields)
        return values[key]

    def search(choices, arms):
        seen, update = set(), None
        while budget[0] > 0 and (state := frozenset(arms.items())) not in seen:
            seen.add(state)
            try:
                context = _collect(check, known, choices, arms, budget, max_depth, max_fields, update)
                required, parts, _, guards = context
                args = dict(bindings)
                for name in sorted(required.keys() - bindings.keys()):
                    try:
                        args[name] = value(name, parts, required[name])
                    except SAMPLE_ERRORS:
                        # A provisional arm can be impossible and disappear on the next pass.
                        if not guards:
                            return
                selected = _select(check, guards, required, schema_numbers(args))
                if selected == arms:
                    if len(args) == len(required):
                        yield args
                    return
                # Adding an arm preserves previous declarations. A change of arm does not.
                update = None
                if arms.items() <= selected.items():
                    update = (*context, [k for k in selected if k not in arms])
                arms = selected
            except _Choice as pending:
                key, options = pending.args
                for child in options:
                    if budget[0] <= 0:
                        break
                    if child is not False:
                        yield from search(choices | {key: child}, arms)
                return
            except SAMPLE_ERRORS:
                return

    yield from search({}, {})
