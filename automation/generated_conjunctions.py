"""Canonical conjunctions of signed predicates on a single instance."""
from jsonschema import Draft4Validator


# These assertions read neighbouring keywords. Keep their operands in
# the same atom even when another allOf branch uses the same keywords.
COUPLED = {
    "additionalProperties": {"properties", "patternProperties"},
    "items": {"prefixItems", "additionalItems"},
    "contains": {"minContains", "maxContains"},
    "if": {"then", "else"},
}
SWITCHES = {"minimum": {"exclusiveMinimum"}, "maximum": {"exclusiveMaximum"}}


def conjunction(dialect, fields, annotations):
    """Flatten independent conjunctions without distributing a negation."""
    if annotations:
        # In an annotation-producing context a double negation, for
        # example, has the same truth as its child but covers no fields.
        return (dialect, fields), False

    terms = set()

    def include(test, inverse):
        if isinstance(test, bool):
            if test == inverse:
                terms.add((False, False))
        elif isinstance(test, frozenset) and not inverse:
            terms.update(test)
        else:
            terms.add((test, inverse))

    active = dict(fields)
    groups = COUPLED | SWITCHES if dialect is Draft4Validator else COUPLED
    for key, dependencies in groups.items():
        if key in active:
            group = frozenset((k, active[k]) for k in dependencies | {key} if k in active)
            terms.add(((dialect, group), False))
            fields = fields - group
    for key, value in fields:
        if key == "allOf":
            for child in value:
                include(*child)
        elif key in ("not", "$ref"):
            test, inverse = value
            include(test, inverse != (key == "not"))
        else:
            terms.add(((dialect, frozenset({(key, value)})), False))

    if len(terms) == 1:
        return next(iter(terms))
    return (frozenset(terms) if terms else True), False
