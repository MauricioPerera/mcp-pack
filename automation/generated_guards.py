"""Compose JSON Schema predicates in the validator's evaluation order."""
if __package__:
    from .generated_conditions import (ANY, EMPTY, KINDS, Condition, FieldSelector,
                                       Term, cardinality, intersect, paths_of, predicate, reachable,
                                       requirement, summarize, union)
    from .generated_coverage import MATCH_ALL
else:
    from generated_conditions import (ANY, EMPTY, KINDS, Condition, FieldSelector,
                                      Term, cardinality, intersect, paths_of, predicate, reachable,
                                      requirement, summarize, union)
    from generated_coverage import MATCH_ALL


FIRST, ALL_ERRORS, ANNOTATIONS = "first", "all", "annotations"


def child_outcome(value, index, field=None):
    """Keys inside a property value do not constrain the parent object."""
    if field is not None:
        # Keep type information on the named field only. A provisional loop
        # across data must stay possible until the child is checked in isolation.
        def possible(side):
            kinds = frozenset(k for k, p in value.items() if p.loop or getattr(p, side))
            if not kinds or kinds == KINDS:
                return ANY if kinds else EMPTY
            return frozenset({Term(fields=frozenset({(field, kinds)}))})

        return Condition(possible("yes"), possible("no"), children=((index, ANY),))
    p = paths_of(value)
    result = summarize(p.yes, p.no, p.loop)
    valid = paths_of(result if isinstance(result, bool) else None)
    return Condition(valid.yes, valid.no, EMPTY, ((index, ANY),))


def contains_outcome(value, minimum, maximum):
    """Only nonempty arrays visit a child. Count matches, not the array length."""
    child = paths_of(value)
    enough, short = cardinality("minItems", minimum)
    within, over = (ANY, EMPTY) if maximum is None else cardinality("maxItems", maximum)
    if not child.yes:
        yes, no = (EMPTY, ANY) if minimum else (ANY, EMPTY)
    elif maximum is not None and maximum < minimum:
        yes, no = EMPTY, ANY
    elif child.no:
        yes, no = enough, ANY if minimum else over
    else:
        yes, no = intersect(enough, within), union(short, over)
    return summarize(yes, no, children=reachable((frozenset({Term(minimum=1)}), child)))


def member_outcome(value, *, field=None, position=1):
    """A property or item can only be checked if the container is large enough."""
    if field is not None and field.covered & MATCH_ALL:
        return True
    paths = paths_of(value)
    selectors = frozenset({field}) if field is not None else EMPTY
    active = frozenset({Term(minimum=position, needed=selectors)})
    # Success constrains every selected value. Failure may concern some other key.
    yes = paths.yes if field is not None else ANY
    if not paths.yes:
        if field is None or field == FieldSelector() or field.pattern in MATCH_ALL:
            yes = frozenset({Term(maximum=position - 1)})
        else:
            yes = frozenset({Term(blocked=selectors)})
    return summarize(yes, active if paths.no else EMPTY, children=reachable((active, paths)))


def has_loop(value):
    return isinstance(value, Condition) and bool(value.loop)


def no_safe_match(value):
    return has_loop(value) and not value.yes


def correlate(value, rule, scope, field=None):
    """Keep overlapping outcomes distinct across repeated same-instance tests."""
    paths = paths_of(value)
    if not paths.yes or not paths.no or not intersect(paths.yes, paths.no):
        return value
    yes, no = predicate(rule, scope, field)
    return summarize(intersect(paths.yes, yes), intersect(paths.no, no), paths.loop, paths.children)


def negate(value):
    if isinstance(value, Condition):
        return summarize(value.no, value.yes, value.loop, value.children)
    return not value if isinstance(value, bool) else value


def combine(results, *, stop=False, exhaustive=False):
    """Conjoin guards. For disjunction apply De Morgan's law in evaluation order."""
    yes, no, loop = ANY, EMPTY, EMPTY
    children = []
    for value in results:
        p = paths_of(negate(value) if stop else value)
        # A first error ends this path. Exhaustive validation keeps running
        # after that error, so the next branch can still recurse.
        active = union(yes, no) if exhaustive else yes
        if p.children:
            children.append((active, p))
        loop = union(loop, intersect(active, p.loop))
        if exhaustive:
            no = intersect(no, union(p.yes, p.no))
        no = union(no, intersect(yes, p.no))
        yes = intersect(yes, p.yes)
        if not yes and (not exhaustive or not no):
            break
    value = summarize(yes, no, loop, reachable(*children))
    return negate(value) if stop else value


def dependency(name, outcome):
    """A missing trigger skips its rule even during exhaustive validation."""
    trigger = requirement([name])
    return combine((negate(trigger), outcome), stop=True)


def alternatives(key, rules, child, mode):
    if key == "allOf":
        return combine((child(rule, mode) for rule in rules), exhaustive=mode == ALL_ERRORS)
    if key == "anyOf":
        return combine((child(rule, ALL_ERRORS) for rule in rules), stop=True)

    # oneOf consumes all errors before its first match. Each remaining
    # alternative then runs in first-error mode, even after two matches.
    none, one, many, loop = ANY, EMPTY, EMPTY, EMPTY
    children = []
    for rule in rules:
        before = paths_of(child(rule, ALL_ERRORS) if none else False)
        after = paths_of(child(rule, FIRST) if one or many else False)
        children.extend(((none, before), (union(one, many), after)))
        loop = union(loop, intersect(none, before.loop),
                     intersect(union(one, many), after.loop))
        many = union(intersect(many, union(after.yes, after.no)), intersect(one, after.yes))
        one = union(intersect(one, after.no), intersect(none, before.yes))
        none = intersect(none, before.no)
        if not (none or one or many):
            break
    return summarize(one, union(none, many), loop, reachable(*children))


def conditional(node, condition, child):
    return guarded(condition, lambda: child(node.get("then", True)),
                   lambda: child(node.get("else", True)))


def guarded(condition, on_match, otherwise=lambda: True):
    """Evaluate reachable branches and keep the conditions governing each path."""
    gate = paths_of(condition)
    yes = paths_of(on_match() if gate.yes else False)
    no = paths_of(otherwise() if gate.no else False)

    def reached(left, right):
        return union(intersect(gate.yes, left), intersect(gate.no, right))

    return summarize(reached(yes.yes, no.yes), reached(yes.no, no.no),
                     union(gate.loop, reached(yes.loop, no.loop)),
                     reachable((ANY, gate), (gate.yes, yes), (gate.no, no)))
