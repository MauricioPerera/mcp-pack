"""Follow evaluation and track whether a location can still be uncovered."""
from dataclasses import replace

if __package__:
    from .generated_conditions import (ANY, EMPTY, Condition, FieldSelector, Term, intersect, paths_of,
                                       reachable, requirement, summarize, union)
    from .generated_coverage import MATCH_ALL
    from .generated_guards import ANNOTATIONS, FIRST, combine, contains_outcome, guarded, member_outcome
    from .generated_resources import LEGACY, references
else:
    from generated_conditions import (ANY, EMPTY, Condition, FieldSelector, Term, intersect, paths_of,
                                      reachable, requirement, summarize, union)
    from generated_coverage import MATCH_ALL
    from generated_guards import ANNOTATIONS, FIRST, combine, contains_outcome, guarded, member_outcome
    from generated_resources import LEGACY, references


def covers_items(node):
    return ("items" in node and (not isinstance(node["items"], list)
                                 or "additionalItems" in node))


def prefix_size(node):
    if isinstance(node.get("items"), list):
        return len(node["items"])
    if "prefixItems" in node.dialect.VALIDATORS:
        return len(node.get("prefixItems", ()))
    return 0


def remaining_names(node):
    return FieldSelector(names=frozenset(node.get("properties", ())),
                         covered=frozenset(node.get("patternProperties", ())))


def _partial(node, kind):
    # Distinct partial annotations may jointly cover the container. Never
    # infer that an uncovered location must exist from just one of them.
    if kind == "array":
        count = prefix_size(node)
        if count:
            return Condition(frozenset({Term(minimum=count + 1)}), ANY)
    elif node.get("properties") or node.get("patternProperties"):
        field = remaining_names(node)
        if field.covered & MATCH_ALL:
            return False
        return Condition(frozenset({Term(coverage=frozenset({field}))}), EMPTY)
    return True


def uncovered_properties(node, coverage, descend):
    """Apply the rule once to the keys left by all successful branches on each path."""
    def clear(terms):
        return frozenset(replace(term, coverage=EMPTY) for term in terms)

    paths = paths_of(coverage)
    yes, no = clear(paths.no), EMPTY
    children = [(ANY, paths)]
    if paths.yes:
        outcomes = {}
        own = remaining_names(node)
        for term in paths.yes:
            active = clear((term,))
            if None in term.coverage:  # Term limit reached. Full coverage is also possible.
                yes = union(yes, active)
            field = own.remaining(term.coverage - {None})
            if field not in outcomes:
                outcomes[field] = paths_of(member_outcome(descend(field), field=field))
            result = outcomes[field]
            yes = union(yes, intersect(active, result.yes))
            no = union(no, intersect(active, result.no))
            children.append((active, result))
    return summarize(yes, no, clear(paths.loop), reachable(*children))


def annotations(node, resolver, kind, visit, descend):
    """A match here means a slot may remain, a miss that it may be covered."""
    keyword = "unevaluatedItems" if kind == "array" else "unevaluatedProperties"

    def nested(rule, scope):
        if isinstance(rule, bool):
            return True
        if keyword in rule and keyword in rule.dialect.VALIDATORS:
            return False
        reached = visit(rule, scope, kind, ANNOTATIONS)
        if rule.dialect in LEGACY and "$ref" in rule:
            return reached
        return combine((_partial(rule, kind), reached), exhaustive=True)

    def child(rule, mode=ANNOTATIONS):
        scope = resolver.at(rule)
        return nested(rule, scope) if mode == ANNOTATIONS else visit(rule, scope, kind, mode)

    if node.dialect in LEGACY and "$ref" in node:
        yield nested(*resolver.lookup(node["$ref"]))
        return
    if kind == "array" and covers_items(node):
        yield False
        return
    if kind == "object" and "additionalProperties" in node:
        yield False
    for key, ref in references(node):
        yield nested(*resolver.lookup(ref, key))
    for key, rule in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key == "contains" and kind == "array":
            # Collecting indices tests each item before later keywords can
            # fail. A miss contributes no index and does not end collection.
            value = descend(rule, resolver, None, FIRST)
            yield contains_outcome(value, 0, None)
            paths = paths_of(value)
            yield summarize(paths.no, paths.yes)
        elif key in ("allOf", "anyOf", "oneOf"):
            for branch in rule:
                # Collection rechecks every alternative in first-error mode.
                yield guarded(child(branch, FIRST), lambda: child(branch))
        elif key == "dependentSchemas" and kind == "object":
            for name, sub in rule.items():
                yield guarded(requirement([name]), lambda: child(sub))
        elif key == "if":
            def matched():
                return combine((child(sub) for sub in (rule, node.get("then", True))), exhaustive=True)

            yield guarded(child(rule, FIRST), matched, lambda: child(node.get("else", True)))
