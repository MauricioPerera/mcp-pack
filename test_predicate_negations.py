"""Polarities are part of a conjunction, including aliases and repetitions."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, DRAFT7
import test_reference_modes
from test_review_predicates import paired


CLOSED = {"additionalProperties": False}
NONEMPTY = {"not": CLOSED}
OBJECT = {"type": "object"}


class PredicateNegations(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_repeated_negations_and_independent_terms_stop_before_invoking_tools(self):
        for dialect, _ in DIALECTS:
            for left, right in (
                    (NONEMPTY, {**NONEMPTY, "allOf": [NONEMPTY, True]}),
                    ({**NONEMPTY, **OBJECT}, {"allOf": [NONEMPTY, OBJECT]}),
                    ({**NONEMPTY, **OBJECT}, {"allOf": [OBJECT, {"allOf": [NONEMPTY, NONEMPTY]}]}),
                    (NONEMPTY, {"not": {"not": NONEMPTY}, "allOf": [NONEMPTY]}),
                    ({"not": {"pattern": "a"}, "minLength": 1},
                     {"allOf": [{"minLength": 1}, {"not": {"pattern": "a"}}]})):
                with self.subTest(dialect=dialect, left=left, right=right):
                    a, b = [generated.validator({"$schema": dialect, **part}) for part in (left, right)]
                    for sample in (None, False, 1, "", "a", "b", [], {}, {"k": True}):
                        self.assertEqual(a.is_valid(sample), b.is_valid(sample))
                    self.stop(paired(dialect, left, right))
                    self.stop(paired(dialect, right, left))

    def test_negative_aliases_and_their_siblings_keep_the_effective_dialect(self):
        for dialect, _ in DIALECTS:
            alias = {"$ref": "#/definitions/r"}
            direct = {**alias, **OBJECT}
            other = NONEMPTY if dialect == DRAFT7 else {"allOf": [OBJECT, NONEMPTY]}
            with self.subTest(dialect=dialect):
                doc = paired(dialect, direct, other)
                doc["definitions"] = {"r": NONEMPTY}
                self.stop(doc)

    def test_polarity_and_context_sensitive_rules_keep_real_exits(self):
        names = {"properties": {"x": True}}
        for dialect, _ in DIALECTS:
            for first, second, value in (
                    ({**NONEMPTY, "type": "string"}, NONEMPTY, {"k": 1}),
                    ({"allOf": [NONEMPTY, OBJECT]}, {"allOf": [CLOSED, OBJECT]}, {}),
                    ({"allOf": [CLOSED, names]}, {**CLOSED, **names}, {"x": 1}),
                    ({"if": {"type": "number"}, "then": False},
                     {"allOf": [{"if": {"type": "number"}}, {"then": False}]}, 3)):
                with self.subTest(dialect=dialect, first=first, second=second):
                    check = generated.output_validator(paired(dialect, first, second))
                    self.assertTrue(check.is_valid({"x": value}))

    def test_a_double_negation_does_not_supply_an_annotation(self):
        for dialect, _ in DIALECTS[1:]:
            names = {"properties": {"k": True}}
            left = {"allOf": [{"not": {"not": names}}], "unevaluatedProperties": False}
            right = {"allOf": [names], "unevaluatedProperties": False}
            with self.subTest(dialect=dialect):
                check = generated.output_validator(paired(dialect, left, right))
                self.assertTrue(check.is_valid({"x": {"k": 1}}))
