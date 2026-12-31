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
        """Selectors here concern unnamed keys. Concrete names keep every exception."""
        if isinstance(field, str):
            return self.accepts(field)
        return (self == field or self.pattern in MATCH_ALL
                or self.pattern is None and self.covered <= field.covered)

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


class FieldOptions:
    """Split a path's keys into named exceptions and the remaining selectors."""

    def __init__(self, fields, blocked, required, forbidden):
        self.fields, self.blocked = fields, blocked
        names = set(required)
        for field in fields.keys() | blocked:
            if isinstance(field, FieldSelector):
                names.update(field.names)
            else:
                names.add(field)
        self.named = {}
        for name in names:
            if any(group <= required | {name} for group in forbidden):
                continue
            if not any(f.accepts(name) for f in blocked) and (types := allowed(fields, name)):
                self.named[name] = types

    def remaining(self, field):
        """Intersect the possible value types for one key outside the finite set."""
        if field.covered & MATCH_ALL or any(rule.covers(field) for rule in self.blocked):
            return EMPTY
        kinds = allowed(self.fields, field)
        for rule in self.fields.keys() | self.blocked:
            if not isinstance(rule, FieldSelector) or rule.pattern is not None:
                continue
            # A type excluded by an additional rule must survive at least one
            # of its patterns. Distinct patterns may overlap, so never assume
            # a key matching one cannot also match another.
            possible = EMPTY if rule in self.blocked else self.fields[rule]
            for expr in rule.covered - field.covered:
                pattern = FieldSelector(pattern=expr)
                if pattern not in self.blocked:
                    possible |= self.fields.get(pattern, KINDS)
            kinds &= possible
        return kinds

    def kinds(self, field, fixed=None):
        keys = self.named if fixed is None else self.named.keys() & fixed
        named = EMPTY.union(*(self.named[key] for key in keys if field.accepts(key)))
        return named | self.remaining(field) if fixed is None else named


def _reachable_kinds(term, field):
    fields = dict(term.fields)
    if isinstance(field, str):
        return allowed(fields, field)
    options = FieldOptions(fields, term.blocked, term.required, term.forbidden)
    fixed = term.required if term.maximum == len(term.required) else None
    return options.kinds(field, fixed)


def field_kinds(terms, name):
    """Combine only this field's types on reachable parent paths."""
    return EMPTY.union(*(_reachable_kinds(term, name) for term in terms))
