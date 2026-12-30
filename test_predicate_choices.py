"""Logical choices have no ordering, but oneOf counts repeated matches."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_review_predicates import paired
import test_reference_modes


class PredicateChoices(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_reordered_alternatives_stop_before_the_first_call(self):
        a, b = {"pattern": "^a"}, {"pattern": "b$"}
        for dialect, _ in DIALECTS:
            for op in ("oneOf", "anyOf"):
                terms = [a, b, a] if op == "anyOf" else [a, b]
                with self.subTest(dialect=dialect, op=op):
                    self.stop(paired(dialect, {op: terms}, {op: [b, a]}))

    def test_flat_and_nested_conjunctions_match_in_the_same_scope(self):
        for dialect, _ in DIALECTS:
            left = {"type": "string", "minLength": 1}
            for right in ({"allOf": [{"minLength": 1}, {"type": "string"}]},
                          {"type": "string", "allOf": [{"minLength": 1}]},
                          {"allOf": [{"type": "string"}, {"allOf": [{"minLength": 1}]}]}):
                with self.subTest(dialect=dialect, right=right):
                    self.stop(paired(dialect, left, right))

    def test_multiplicity_and_keyword_interactions_can_create_a_real_exit(self):
        a, b = {"pattern": "^a"}, {"pattern": "b$"}
        for dialect, _ in DIALECTS:
            for first, second, value in (
                    ({"oneOf": [a, b, a]}, {"oneOf": [b, a]}, "apple"),
                    ({"allOf": [{"properties": {"x": True}}, {"additionalProperties": False}]},
                     {"properties": {"x": True}, "additionalProperties": False}, {"x": 1}),
                    ({"if": True, "then": False}, {"allOf": [{"if": True}, {"then": False}]}, {})):
                with self.subTest(dialect=dialect, first=first):
                    check = generated.output_validator(paired(dialect, first, second), exact=True)
                    self.assertTrue(check.is_valid({"x": value}))
