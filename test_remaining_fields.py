"""Constrain only unannotated keys still reachable on a successful path."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
import test_review_reachability
from test_uncovered_kinds import remaining


TEXT = {"type": "string"}
NAMES = {"properties": {"x": TEXT}}


class RemainingFields(unittest.TestCase):
    stop = test_review_reachability.ReviewReachability.stop
    accepted = test_review_reachability.ReviewReachability.accepted

    def test_closed_or_saturated_names_exclude_unreachable_types(self):
        closed = {**NAMES, "additionalProperties": False}
        fixed = {**NAMES, "required": ["x"], "maxProperties": 1}
        patterned = {"patternProperties": {"^x": TEXT}, "additionalProperties": False}
        bounded = {"allOf": [NAMES, {"required": ["x"]}, {"maxProperties": 1}]}
        for dialect, _ in DIALECTS[1:]:
            for condition in (closed, fixed, patterned, bounded):
                for array in (False, True):
                    with self.subTest(dialect=dialect, condition=condition, array=array):
                        doc = remaining(dialect, condition, array=array)
                        self.accepted(doc, [{}, {"x": "ok"}, {"x": {"y": 1}}, {"z": {"y": 1}}, {"x": [1]}])

    def test_covered_and_forbidden_names_are_excluded_on_their_own_paths(self):
        for dialect, _ in DIALECTS[1:]:
            for limit in ({"additionalProperties": False}, {"required": ["x", "z"], "maxProperties": 2}):
                condition = {"properties": {"x": TEXT, "z": True}, **limit}
                for cover in ({"properties": {"z": True}}, {"patternProperties": {"^z": True}}):
                    with self.subTest(dialect=dialect, condition=condition, cover=cover):
                        doc = remaining(dialect, condition, covered={"allOf": [cover]})
                        self.accepted(doc, [{}, {"x": "ok", "z": {"y": 1}}])
                        self.stop(remaining(dialect, condition))
            conditional = {"properties": {"x": TEXT, "z": True}, "additionalProperties": False,
                           "not": {"required": ["z"]}}
            self.accepted(remaining(dialect, conditional), [{}, {"z": {"y": 1}}, {"x": "ok"}])

    def test_unrestricted_slots_and_failed_conditions_still_reach_the_cycle(self):
        for dialect, _ in DIALECTS[1:]:
            for condition in (NAMES, {**NAMES, "required": ["x"], "maxProperties": 2},
                              {"properties": {"x": {"type": ["object", "string"]}},
                               "additionalProperties": False},
                              {"patternProperties": {"^x": TEXT, "^y": True},
                               "additionalProperties": False}):
                with self.subTest(dialect=dialect, condition=condition):
                    self.stop(remaining(dialect, condition))
            self.stop(remaining(dialect, {**NAMES, "additionalProperties": False}, arm="else"))

    def test_draft_seven_does_not_evaluate_the_extension(self):
        doc = remaining(DIALECTS[0][0], {**NAMES, "additionalProperties": False}, arm="else")
        self.assertTrue(generated.output_validator(doc).is_valid({"x": {"y": 1}}))
