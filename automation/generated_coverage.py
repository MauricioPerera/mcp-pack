"""Selectors for object members and type constraints on matching fields."""
from dataclasses import dataclass
import re


EMPTY = frozenset()
JSON_TYPES = {"null", "boolean", "object", "array", "number", "string"}
KINDS = frozenset(JSON_TYPES | {"integer"})
MATCH_ALL = frozenset({"", "^", "$", ".*"})


@dataclass(frozen=True)
class FieldSelector:
    """Match a pattern or the keys left to an additional property rule."""
    pattern: str | None = None
    names: frozenset = EMPTY
    covered: frozenset = EMPTY

    def accepts(self, name):
        if self.pattern is not None:
            return re.search(self.pattern, name) is not None
        return name not in self.names and not any(re.search(p, name) for p in self.covered)

    def covers(self, field):
        """Only propagate to a whole selector when containment is certain."""
        if isinstance(field, str):
            return self.accepts(field)
        if self == field or self.pattern in MATCH_ALL or self == FieldSelector():
            return True
        return (self.pattern is None and field.pattern is None
                and self.names <= field.names and self.covered <= field.covered)

    def remaining(self, annotations):
        """A single remaining key must escape every successful annotation."""
        return FieldSelector(names=self.names.union(*(a.names for a in annotations)),
                             covered=self.covered.union(*(a.covered for a in annotations)))


def allowed(fields, name):
    result = fields.get(name, KINDS)
    for selector, kinds in fields.items():
        if isinstance(selector, FieldSelector) and selector.covers(name):
            result &= kinds
    return result


def field_kinds(terms, name):
    """Combine only this field's types on reachable parent paths."""
    return EMPTY.union(*(allowed(dict(term.fields), name) for term in terms))
