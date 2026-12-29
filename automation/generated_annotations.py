"""Follow the same-instance checks needed to collect evaluated locations."""
from jsonschema import Draft201909Validator

if __package__:
    from .generated_conditions import requirement
    from .generated_guards import ANNOTATIONS, FIRST, combine, contains_outcome, guarded
    from .generated_resources import LEGACY
else:
    from generated_conditions import requirement
    from generated_guards import ANNOTATIONS, FIRST, combine, contains_outcome, guarded
    from generated_resources import LEGACY


def covers_items(node):
    return ("items" in node and (not isinstance(node["items"], list)
                                 or "additionalItems" in node))


def annotations(node, resolver, kind, visit, descend):
    """A completed collection succeeds even if some alternatives are invalid."""
    def child(rule, mode=ANNOTATIONS):
        return visit(rule, resolver.at(rule), kind, mode)

    covered = kind == "array" and covers_items(node)
    if covered and node.dialect is not Draft201909Validator:
        return
    # Draft 2019-09 follows references before checking item coverage.
    for key in ("$ref", "$dynamicRef", "$recursiveRef"):
        if key in node and key in node.dialect.VALIDATORS:
            target = resolver.lookup(node[key], key)
            yield visit(target.contents, target.resolver, kind, ANNOTATIONS)
    if covered or (node.dialect in LEGACY and "$ref" in node):
        return
    for key, rule in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key == "contains" and kind == "array":
            # Collecting indices tests each item before later keywords can
            # fail. A miss contributes no index and does not end collection.
            yield contains_outcome(descend(rule, resolver, None, FIRST), 0, None)
        elif key in ("allOf", "anyOf", "oneOf"):
            for branch in rule:
                # Collection rechecks every alternative in first-error mode.
                yield guarded(child(branch, FIRST), lambda: child(branch))
        elif key == "dependentSchemas" and kind == "object":
            for name, sub in rule.items():
                yield guarded(requirement([name]), lambda: child(sub))
        elif key == "if":
            def matched():
                return combine(child(sub) for sub in (rule, node.get("then", True)))

            yield guarded(child(rule, FIRST), matched, lambda: child(node.get("else", True)))
