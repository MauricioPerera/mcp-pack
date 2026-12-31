"""Evaluate pure presence guards on the required keys of an input object."""
from typing import NamedTuple

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_resources import LEGACY, references
else:
    from generated_resources import LEGACY, references

UNRESOLVED = (Unresolvable, SchemaError, RecursionError)


class WorkLimit(ValueError):
    """The remaining paths cannot be proved within the sampling budget."""


class Decision(NamedTuple):
    """Changing the result by adding keys requires at least one listed key."""

    matches: bool
    additions: dict  # Missing keys and their declaration depths relative to this guard.


def _combine(op, tests):
    if None in tests:
        return None
    count = sum(t.matches for t in tests)
    if op == "allOf" and count < len(tests):
        # Every false conjunct would have to change, so one suffices to branch.
        return next(t for t in tests if not t.matches)
    if op == "anyOf" and count:
        return next(t for t in tests if t.matches)
    # For an exclusive choice, either gaining or losing a match can flip it.
    matches = count == 1 if op == "oneOf" else op == "allOf"
    additions = {k: d for test in tests for k, d in test.additions.items()}
    return Decision(matches, additions)


class Presence:
    """Cache only within one proof. A different dynamic scope can change a target."""

    def __init__(self, budget):
        self.budget = budget
        self.tests = {}
        self.targets = {}

    def spend(self):
        if self.budget[0] <= 0:
            raise WorkLimit
        self.budget[0] -= 1

    def resolve(self, scope, keyword, ref):
        key = scope, keyword, ref
        if key not in self.targets:
            self.spend()
            self.targets[key] = scope.lookup(ref, keyword)
        return self.targets[key]

    def condition(self, rule, scope, present):
        """Return None for guards that depend on values, unresolved paths or cycles."""
        scope = scope.at(rule)
        key = id(rule), scope
        if key in self.tests:
            if self.tests[key] is None:
                return None
            names, results = self.tests[key]
            state = present.intersection(names)
            if state in results:
                return results[state]
        else:
            names, results = set(), {}
            self.tests[key] = None  # A cycle or value test cannot prove presence.
        self.spend()
        try:
            test = self._inspect(rule, scope, present, names)
        except UNRESOLVED:
            return None
        if test is not None:
            # New, unrelated arguments do not change a pure presence test.
            results[present.intersection(names)] = test
            self.tests[key] = names, results
        return test

    def _inspect(self, rule, scope, present, names):
        def child(node, local=scope):
            test = self.condition(node, local, present)
            if test is not None:
                names.update(self.tests[id(node), local.at(node)][0])
                return Decision(test.matches, {k: d + 1 for k, d in test.additions.items()})

        if isinstance(rule, bool):
            return Decision(rule, {})
        tests = [child(*self.resolve(scope, op, ref)) for op, ref in references(rule)]
        if rule.dialect in LEGACY and "$ref" in rule:
            return _combine("allOf", tests)
        active = rule.keys() & rule.dialect.VALIDATORS.keys()
        if active - {"type", "required", "properties", "allOf", "oneOf", "anyOf", "not",
                     "$ref", "$dynamicRef", "$recursiveRef"}:
            return None
        kinds = rule.get("type", "object")
        if "object" not in (kinds if isinstance(kinds, list) else [kinds]):
            return Decision(False, {})
        for value in rule.get("properties", {}).values():
            self.spend()
            if value is not True and (not isinstance(value, dict) or value.keys() & value.dialect.VALIDATORS.keys()):
                return None
        names.update(rule.get("required", ()))
        missing = {k: 1 for k in rule.get("required", ()) if k not in present}
        tests.append(Decision(not missing, missing))
        tests.extend(child(part) for part in rule.get("allOf", ()))
        for op in ("oneOf", "anyOf"):
            if op in rule:
                tests.append(_combine(op, [child(part) for part in rule[op]]))
        if "not" in rule:
            test = child(rule["not"])
            if test is None:
                return None
            tests.append(Decision(not test.matches, test.additions))
        return _combine("allOf", tests)
