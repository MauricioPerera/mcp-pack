"""Bounded type, key, predicate and size constraints on one JSON instance."""
from dataclasses import dataclass
import re
from sys import maxsize


JSON_TYPES = {"null", "boolean", "object", "array", "number", "string"}
MAX_TERMS = 32
EMPTY = frozenset()
ANNOTATION_KEYS = {"title", "description", "$comment", "default", "examples",
                   "deprecated", "readOnly", "writeOnly"}


@dataclass(frozen=True)
class FieldSelector:
    """Match an explicit pattern or the keys left to an additional property rule."""
    pattern: str | None = None
    names: frozenset = EMPTY
    covered: frozenset = EMPTY

    def accepts(self, name):
        if self.pattern is not None:
            return re.search(self.pattern, name) is not None
        return name not in self.names and not any(re.search(p, name) for p in self.covered)


@dataclass(frozen=True)
class Term:
    """Require keys, exclude simultaneous key groups and constrain instance size."""
    required: frozenset = EMPTY
    forbidden: frozenset = EMPTY
    minimum: int = 0
    maximum: int = maxsize
    blocked: frozenset = EMPTY
    needed: frozenset = EMPTY
    matches: frozenset = EMPTY
    misses: frozenset = EMPTY

    def meet(self, other):
        required = self.required | other.required
        forbidden = self.forbidden | other.forbidden
        low = max(self.minimum, other.minimum, len(required))
        high = min(self.maximum, other.maximum)
        matches = self.matches | other.matches
        misses = self.misses | other.misses
        blocked = self.blocked | other.blocked
        needed = self.needed | other.needed
        # With no free slot, each active rule has to match a known key.
        if high == len(required) and any(not any(f.accepts(k) for k in required) for f in needed):
            return None
        if (low <= high and matches.isdisjoint(misses) and blocked.isdisjoint(needed)
                and not any(group <= required for group in forbidden)
                and not any(f.accepts(k) for f in blocked for k in required)):
            return Term(required, forbidden, low, high, blocked, needed, matches, misses)


ANY = frozenset({Term()})


def _key(value, data=False):
    """Keep JSON types and resource scopes distinct, even inside a literal."""
    if isinstance(value, dict):
        # A pointer can also index a const or enum object as a schema.
        # Its literal occurrence still retains every key, including "title".
        dialect = None if data else getattr(value, "dialect", None)
        base = getattr(value, "base", None) if dialect else None
        fields = frozenset(
            (k, _key(v, data or (dialect is not None and k in ("const", "enum"))))
            for k, v in value.items() if dialect is None or k not in ANNOTATION_KEYS
        )
        return dict, dialect, base, fields
    if isinstance(value, list):
        return list, tuple(_key(item, data) for item in value)
    return type(value), value


def predicate(rule, scope, field=None):
    """The same rule on one instance cannot both match and fail."""
    inverse = False
    if field is not None:
        # Child constraints cannot be projected onto the parent. Preserve
        # only the truth of this particular field's test and its complement.
        seen = set()
        while isinstance(rule, dict) and id(rule) not in seen:
            seen.add(id(rule))
            active = rule.keys() - ANNOTATION_KEYS
            if active == {"not"}:
                inverse = not inverse
                rule = rule["not"]
                scope = scope.at(rule)
            elif active == {"$ref"}:
                rule, scope = scope.lookup(rule["$ref"])
            else:
                break
    key = frozenset({(field, scope.base, scope.callers, _key(rule))})
    yes, no = frozenset({Term(matches=key)}), frozenset({Term(misses=key)})
    return (no, yes) if inverse else (yes, no)


def cardinality(key, count):
    """Split lengths into complementary ranges for a minimum or maximum."""
    # len() cannot exceed maxsize. Never expand a large decimal exponent.
    minimum = key.startswith("min")
    if count > maxsize:
        return (EMPTY, ANY) if minimum else (ANY, EMPTY)
    cut = int(count) if minimum else int(count) + 1
    below = frozenset({Term(maximum=cut - 1)}) if cut else EMPTY
    above = frozenset({Term(minimum=cut)}) if cut <= maxsize else EMPTY
    return (above, below) if minimum else (below, above)


def union(*options):
    terms = EMPTY.union(*options)
    return ANY if len(terms) > MAX_TERMS or ANY <= terms else terms


def intersect(left, right):
    """On overflow retain the possibility of every size and key combination."""
    if left == ANY:
        return right
    if right == ANY:
        return left
    terms = set()
    for a in left:
        for b in right:
            term = a.meet(b)
            if term is not None:
                terms.add(term)
                if len(terms) > MAX_TERMS:
                    return ANY
    return frozenset(terms)


def reachable(*sources):
    """Keep conditions on delayed child checks until their parent path is known."""
    found = {}
    for path, result in sources:
        for index, terms in result.children:
            conditions = intersect(path, terms)
            if conditions:
                found[index] = union(found.get(index, EMPTY), conditions)
    return tuple(found.items())


@dataclass(frozen=True)
class Condition:
    """Paths that match, fail, recurse or require a separate child check."""
    yes: frozenset
    no: frozenset
    loop: frozenset = EMPTY
    children: tuple = ()


CYCLE = Condition(EMPTY, EMPTY, ANY)
CONSTANTS = {True: Condition(ANY, EMPTY), False: Condition(EMPTY, ANY), None: Condition(ANY, ANY)}


def paths_of(value):
    return value if isinstance(value, Condition) else CONSTANTS[value]


def summarize(yes, no, loop=EMPTY, children=()):
    if not yes and not no and not children:
        return CYCLE
    if not loop and not children:
        if not no:
            return True
        if not yes:
            return False
        if yes == no == ANY:
            return None
    return Condition(yes, no, loop, children)


def across_types(visit):
    """Evaluate type checks in keyword order, including errors consumed by alternatives."""
    paths = [paths_of(visit(kind)) for kind in sorted(JSON_TYPES | {"integer"})]
    return summarize(union(*(p.yes for p in paths)), union(*(p.no for p in paths)),
                     union(*(p.loop for p in paths)), reachable(*((ANY, p) for p in paths)))


def requirement(names):
    group = frozenset(names)
    if not group:
        return True
    return Condition(frozenset({Term(required=group, minimum=len(group))}),
                     frozenset({Term(forbidden=frozenset({group}))}))


def simple(key, rule, kind):
    """Infer constants and key or size constraints for the active instance type."""
    if key == "type":
        types = rule if isinstance(rule, list) else [rule]
        if kind:
            # Integers get their own path alongside non-integral numbers.
            return kind in types or (kind == "integer" and "number" in types)
        if all(isinstance(t, str) for t in types) and JSON_TYPES.issubset(types):
            return True
    if key in ("const", "enum") and kind in ("object", "array", "string"):
        cls = {"object": dict, "array": list, "string": str}[kind]
        values = [v for v in ([rule] if key == "const" else rule) if isinstance(v, cls)]
        if not values:
            return False
        if not any(values):
            return summarize(*cardinality("maximum", 0))
    if key in ("minProperties", "minItems", "minLength", "maxProperties", "maxItems", "maxLength"):
        return summarize(*cardinality(key, rule))
    if key == "required" and isinstance(rule, list):
        return requirement(rule)
    if key == "uniqueItems" and rule is False:
        return True
    return None
