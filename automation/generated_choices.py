"""Expand compatible field declarations one alternative at a time."""
from copy import copy

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_resources import LEGACY, SchemaObject, references
else:
    from generated_resources import LEGACY, SchemaObject, references


SAMPLE_ERRORS = (LookupError, ValueError, TypeError, ArithmeticError, RecursionError,
                 SchemaError, Unresolvable)


def field_choices(rules, budget, max_depth):
    """Share the common work, depth and resolver when forking a field choice."""
    def expand(work, parts, selected):
        while work:
            rule, scope, depth = work.pop()
            if depth > max_depth or budget[0] <= 0 or rule is False:
                return
            if isinstance(rule, list):
                # Only one branch at a time, even for a large disjunction.
                for child in rule:
                    if budget[0] <= 0:
                        return
                    budget[0] -= 1
                    item = child, scope, depth
                    yield from expand(work + [item], parts.copy(), selected + [item])
                return
            if rule is True:
                parts.append((rule, scope, depth))
                continue
            if isinstance(rule, SchemaObject) and rule.dialect is None:
                return
            scope = scope.at(rule)
            refs = list(references(rule)) if getattr(rule, "dialect", None) else []
            children = []
            for key, ref in refs:
                budget[0] -= 1
                try:
                    children.append((*scope.lookup(ref, key), depth + 1))
                except SAMPLE_ERRORS:
                    return
            if not refs or rule.dialect not in LEGACY:
                conjunction = rule.get("allOf", ())
                budget[0] -= len(conjunction)
                if budget[0] <= 0:
                    return
                children.extend((item, scope, depth + 1) for item in conjunction)
                children.extend((rule[op], scope, depth + 1) for op in ("oneOf", "anyOf") if op in rule)
            if children:
                work.extend(reversed(children))
                if refs and rule.dialect in LEGACY:
                    continue
                rule = copy(rule)
                for key in ("allOf", "anyOf", "oneOf", *(key for key, _ in refs)):
                    rule.pop(key, None)
                if not rule:
                    continue
            parts.append((rule, scope, depth))
        if parts:
            yield parts, selected

    yield from expand(list(reversed(rules)), [], [])
