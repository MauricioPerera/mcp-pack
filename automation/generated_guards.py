"""Static paths through JSON Schema guards, without inventing instance data."""
from dataclasses import dataclass

FIRST, ALL_ERRORS, ANNOTATIONS = "first", "all", "annotations"
JSON_TYPES = {"null", "boolean", "object", "array", "number", "string"}

# A term requires its first set of keys and forbids the simultaneous
# presence of any group in its second set. A set of terms is a disjunction.
EMPTY = frozenset()
ANY = frozenset({(EMPTY, EMPTY)})
MAX_TERMS = 32


@dataclass(frozen=True)
class Condition:
    """Paths that can succeed, fail or recurse on the same instance."""
    yes: frozenset
    no: frozenset
    loop: frozenset = EMPTY


CYCLE = Condition(EMPTY, EMPTY, ANY)
CONSTANTS = {True: Condition(ANY, EMPTY), False: Condition(EMPTY, ANY), None: Condition(ANY, ANY)}


def _paths(value):
    return value if isinstance(value, Condition) else CONSTANTS[value]


def _result(yes, no, loop=EMPTY):
    if not yes and not no:
        return CYCLE
    if not loop:
        if not no:
            return True
        if not yes:
            return False
        if yes == no == ANY:
            return None
    return Condition(yes, no, loop)


def no_safe_match(value):
    return isinstance(value, Condition) and bool(value.loop) and not value.yes


def requirement(names):
    group = frozenset(names)
    if not group:
        return True
    return Condition(frozenset({(group, EMPTY)}), frozenset({(EMPTY, frozenset({group}))}))


def negate(value):
    if isinstance(value, Condition):
        return _result(value.no, value.yes, value.loop)
    return not value if isinstance(value, bool) else value


def _union(*options):
    terms = EMPTY.union(*options)
    return ANY if len(terms) > MAX_TERMS or (EMPTY, EMPTY) in terms else terms


def _intersect(left, right):
    """Bound work on nested alternatives. On overflow any keys may be possible."""
    if left == ANY:
        return right
    if right == ANY:
        return left
    terms = set()
    for required, forbidden in left:
        for keys, groups in right:
            present = required | keys
            absent = forbidden | groups
            if not any(group <= present for group in absent):
                terms.add((present, absent))
                if len(terms) > MAX_TERMS:
                    return ANY
    return frozenset(terms)


def combine(results, *, stop=False, exhaustive=False):
    """Conjoin guards. For disjunction apply De Morgan's law in evaluation order."""
    yes, no, loop = ANY, EMPTY, EMPTY
    for value in results:
        p = _paths(negate(value) if stop else value)
        # A first error ends this path. Exhaustive validation keeps running
        # after that error, so the next branch can still recurse.
        active = _union(yes, no) if exhaustive else yes
        loop = _union(loop, _intersect(active, p.loop))
        if exhaustive:
            no = _intersect(no, _union(p.yes, p.no))
        no = _union(no, _intersect(yes, p.no))
        yes = _intersect(yes, p.yes)
        if not yes and (not exhaustive or not no):
            break
    return _result(no, yes, loop) if stop else _result(yes, no, loop)


def dependency(name, outcome, *, object_only):
    """A missing trigger skips its rule even during exhaustive validation."""
    trigger = requirement([name])
    if not object_only:
        # A non-object satisfies 'required' but never triggers a dependency.
        trigger = combine((None, trigger))
    return combine((negate(trigger), outcome), stop=True)


def alternatives(key, rules, child, mode):
    if key == "allOf":
        return combine((child(rule, mode) for rule in rules), exhaustive=mode == ALL_ERRORS)
    if key == "anyOf":
        return combine((child(rule, ALL_ERRORS) for rule in rules), stop=True)

    # oneOf consumes all errors before its first match. Each remaining
    # alternative then runs in first-error mode, even after two matches.
    none, one, many, loop = ANY, EMPTY, EMPTY, EMPTY
    for rule in rules:
        before = _paths(child(rule, ALL_ERRORS) if none else False)
        after = _paths(child(rule, FIRST) if one or many else False)
        loop = _union(loop, _intersect(none, before.loop),
                      _intersect(_union(one, many), after.loop))
        many = _union(_intersect(many, _union(after.yes, after.no)), _intersect(one, after.yes))
        one = _union(_intersect(one, after.no), _intersect(none, before.yes))
        none = _intersect(none, before.no)
        if not (none or one or many):
            return CYCLE
    return _result(one, _union(none, many), loop)


def conditional(node, condition, child):
    gate = _paths(condition)
    yes = _paths(child(node.get("then", True)) if gate.yes else False)
    no = _paths(child(node.get("else", True)) if gate.no else False)

    def reached(left, right):
        return _union(_intersect(gate.yes, left), _intersect(gate.no, right))

    return _result(reached(yes.yes, no.yes), reached(yes.no, no.no),
                   _union(gate.loop, reached(yes.loop, no.loop)))


def simple(key, rule, kind):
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
    if key == "required" and isinstance(rule, list):
        return requirement(rule)
    if key == "uniqueItems" and rule is False:
        return True
    return None
