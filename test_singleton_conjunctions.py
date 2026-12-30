"""A lone predicate keeps its own keywords when TRUE drops out of allOf."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
import test_reference_modes
from test_review_predicates import paired


class SingletonConjunctions(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_coupled_predicate_keeps_its_identity_in_a_neutral_wrapper(self):
        closed = {"additionalProperties": False}
        for dialect, _ in DIALECTS:
            for rule in (closed, {"items": {"type": "string"}}, {"not": closed},
                         {"if": {"required": ["a"]}, "then": closed}):
                for terms in ([True, rule], [rule, {}, True], [{"allOf": [True, rule]}, True],
                              [{"$ref": "#/definitions/truth"}, rule, rule]):
                    with self.subTest(dialect=dialect, rule=rule, terms=terms):
                        doc = paired(dialect, rule, {"allOf": terms})
                        doc["definitions"] = {"truth": True}
                        self.stop(doc)

    def test_unrelated_siblings_and_non_neutral_terms_stay_separate(self):
        closed = {"additionalProperties": False}
        names = {"properties": {"k": True}}
        for dialect, _ in DIALECTS:
            for left, right, value in (
                    (closed, {"allOf": [True, {"additionalProperties": True}]}, {"k": 1}),
                    ({**names, "allOf": [True, closed]}, {**names, **closed}, {"k": 1}),
                    ({"allOf": [True, names, closed]}, {**names, **closed}, {"k": 1}),
                    ({"allOf": [False, closed]}, closed, {}),
                    ({"const": [True, 1]}, {"allOf": [True, {"const": [1, True]}]}, [1, True])):
                with self.subTest(dialect=dialect, left=left, right=right):
                    check = generated.output_validator(paired(dialect, left, right))
                    self.assertTrue(check.is_valid({"x": value}))
