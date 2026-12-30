"""Preflight recognizes equivalent conjunctions and genuine numeric exits."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_review_predicates import paired
import test_reference_modes


DRAFT4 = "http://json-schema.org/draft-04/schema#"


class ConditionEquivalence(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_reordered_conjunction_stops_before_pagination_and_writes(self):
        for dialect, _ in DIALECTS:
            left = {"type": "string"}
            right = {"minLength": 1}
            for terms in ([right, left], [right, left, right]):
                with self.subTest(dialect=dialect, terms=terms):
                    self.stop(paired(dialect, {"allOf": [left, right]}, {"allOf": terms}))

    def test_order_inside_literal_arrays_and_tuple_positions_still_matters(self):
        for dialect, _ in DIALECTS:
            keyword = "prefixItems" if "2020-12" in dialect else "items"
            for left, right in (({"const": [1, 2]}, {"const": [2, 1]}),
                                ({keyword: [{"const": 1}, {"const": 2}]},
                                 {keyword: [{"const": 2}, {"const": 1}]})):
                doc = paired(dialect, {"allOf": [left, {"type": "array"}]},
                             {"allOf": [{"type": "array"}, right]})
                with self.subTest(dialect=dialect, left=left):
                    self.assertTrue(generated.output_validator(doc, exact=True).is_valid({"x": [2, 1]}))

    def test_draft_four_boolean_bounds_in_referenced_resources(self):
        for dialect, _ in DIALECTS:
            for bound in ("minimum", "maximum"):
                flag = "exclusive" + bound.capitalize()
                for exclusive in (True, False):
                    doc = paired(dialect, {"$ref": "#/definitions/a"}, {"$ref": "#/definitions/b"})
                    base = {"$schema": DRAFT4, "type": "number", bound: 0}
                    doc["definitions"] = {"a": {**base, "id": "urn:a", flag: exclusive},
                                          "b": {**base, "id": "urn:b", flag: False}}
                    with self.subTest(dialect=dialect, bound=bound, exclusive=exclusive):
                        if exclusive:
                            check = generated.output_validator(doc, exact=True)
                            self.assertTrue(check.is_valid({"x": 0}))
                        else:
                            del doc["definitions"]["b"][flag]
                            self.stop(doc)
