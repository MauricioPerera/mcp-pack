"""Uncovered property values inherit the types of their own selected fields."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
import test_reference_modes
import test_review_reachability


def remaining(dialect, condition, arm="then", *, array=False, covered=None):
    base = "#/" + arm + "/unevaluatedProperties/"
    child = ({"items": {"$ref": base + "items"}} if array else
             {"properties": {"y": {"$ref": base + "properties/y"}}})
    return {"$schema": dialect, "if": condition, arm: {**(covered or {}), "unevaluatedProperties": child}}


class UncoveredKinds(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop
    accepted = test_review_reachability.ReviewReachability.accepted

    def test_successful_restriction_prevents_a_descent_into_objects_or_arrays(self):
        for dialect, _ in DIALECTS[1:]:
            for condition in ({"additionalProperties": {"type": "string"}},
                              {"patternProperties": {".*": {"type": ["null", "string"]}}},
                              {"allOf": [{"additionalProperties": {"type": "string"}}]}):
                for array in (False, True):
                    with self.subTest(dialect=dialect, condition=condition, array=array):
                        doc = remaining(dialect, condition, array=array)
                        self.accepted(doc, [{}, {"x": "ok"}, {"x": {"y": 1}}, {"x": [1]}])

    def test_a_reachable_type_or_failure_of_the_condition_preserves_the_cycle(self):
        for dialect, _ in DIALECTS[1:]:
            for array, kind in ((False, "object"), (True, "array")):
                for arm, allowed in (("then", kind), ("then", ["string", kind]), ("else", "string")):
                    with self.subTest(dialect=dialect, array=array, arm=arm, allowed=allowed):
                        rule = {"additionalProperties": {"type": allowed}}
                        self.stop(remaining(dialect, rule, arm, array=array))

    def test_each_successful_annotation_set_has_its_own_remaining_selector(self):
        for dialect, _ in DIALECTS[1:]:
            for keys in ({"properties": {"x": True}}, {"patternProperties": {"^x": True}}):
                condition = {**keys, "additionalProperties": {"type": "string"}}
                with self.subTest(dialect=dialect, keys=keys):
                    cover = {"allOf": [keys]}
                    doc = remaining(dialect, condition, covered=cover)
                    self.accepted(doc, [{}, {"x": {"y": 1}, "z": "ok"}, {"z": {"y": 2}}])
                    self.stop(remaining(dialect, condition))

    def test_rules_for_remaining_properties_still_collect_all_errors(self):
        for dialect, _ in DIALECTS[1:]:
            doc = remaining(dialect, {"additionalProperties": {"type": "object"}})
            rule = doc["then"]["unevaluatedProperties"]
            doc["then"]["unevaluatedProperties"] = {"type": "string", **rule}
            with self.subTest(dialect=dialect):
                self.stop(doc)

    def test_inactive_keyword_cannot_introduce_a_cycle(self):
        doc = remaining(DIALECTS[0][0], {"additionalProperties": {"type": "object"}})
        self.assertTrue(generated.output_validator(doc).is_valid({"x": {"y": 1}}))
