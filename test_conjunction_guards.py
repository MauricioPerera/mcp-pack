"""Distinguish an impossible nonempty object from a viable writing path."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, REF
from test_predicate_annotations import schema
import test_reference_modes
from test_review_predicates import paired


def pattern(expr, kind):
    return {"patternProperties": {expr: {"type": kind}}}


class ConjunctionGuards(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_incompatible_universal_patterns_force_an_empty_object(self):
        for dialect, _ in DIALECTS:
            for left, right in ((".*", ".*"), ("", "^"), ("$", ".*")):
                terms = [pattern(left, "string"), pattern(right, "number")]
                for order in (terms, terms[::-1]):
                    with self.subTest(dialect=dialect, order=order):
                        self.stop(schema(dialect, {"allOf": order}, first={"maxProperties": 0}))

    def test_nonempty_exits_survive_compatible_or_partial_patterns(self):
        for dialect, _ in DIALECTS:
            for left, right, value in ((pattern(".*", "string"), pattern(".*", "string"), "ok"),
                                       (pattern(".*", "integer"), pattern("$", "number"), 1),
                                       (pattern("^x", "string"), pattern("^x", "number"), True),
                                       (pattern(".*", "string"), pattern("^x", "number"), "ok"),
                                       (pattern("^x", "string"), pattern(".*", "number"), 1)):
                with self.subTest(dialect=dialect, left=left, right=right):
                    doc = schema(dialect, {"allOf": [left, right]}, first={"maxProperties": 0})
                    self.assertTrue(generated.output_validator(doc).is_valid({"y": value}))

    def test_true_is_neutral_for_conjunction_identity(self):
        rule = {"minLength": 2}
        for dialect, _ in DIALECTS:
            for terms in ([True, rule], [rule, True, True], [{"allOf": [True, rule]}, True],
                          [{"$ref": "#/definitions/yes"}, rule], [{}, rule]):
                with self.subTest(dialect=dialect, terms=terms):
                    doc = paired(dialect, rule, {"allOf": terms})
                    doc["definitions"] = {"yes": True}
                    self.stop(doc)

    def test_other_predicates_and_validation_order_are_not_normalized_away(self):
        rule = {"minLength": 2}
        for dialect, _ in DIALECTS:
            for left, right, value in (({"allOf": [False, rule]}, rule, "ok"),
                                       (rule, {"anyOf": [True, rule]}, "x"),
                                       ({"allOf": [True, {"minLength": 4}]}, rule, "ok"),
                                       ({"const": [1]}, {"const": [True, 1]}, [True, 1])):
                with self.subTest(dialect=dialect, left=left, right=right):
                    check = generated.output_validator(paired(dialect, left, right))
                    self.assertTrue(check.is_valid({"x": value}))
            safe = {"$schema": dialect, "not": {"allOf": [True, False, REF]}}
            self.assertTrue(generated.output_validator(safe).is_valid({}))
            self.stop({"$schema": dialect, "not": {"allOf": [True, REF, False]}})
