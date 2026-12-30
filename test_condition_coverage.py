"""Object guards use the successful annotations and selectors on this path."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_predicate_annotations import schema
from test_review_reachability import covered
import test_review_reachability


TEXT = {"type": "string"}
EMPTY = {"maxProperties": 0}


def conditional(dialect, clause, arm="then"):
    loop = {"$ref": "#/" + arm + "/properties/x/properties/y"}
    return {"$schema": dialect, "type": "object", "if": clause,
            arm: {"properties": {"x": {"properties": {"y": loop}}}}}


class ConditionCoverage(unittest.TestCase):
    stop = test_review_reachability.ReviewReachability.stop
    accepted = test_review_reachability.ReviewReachability.accepted

    def test_a_closed_conjunction_with_no_possible_name_allows_only_empty_objects(self):
        for dialect, _ in DIALECTS[1:]:
            for clauses in ([{"properties": {"x": False}}],
                            [{"properties": {"x": False}}, {"properties": {"y": False}}]):
                closed = {"allOf": clauses, "unevaluatedProperties": False}
                for before, after in ((closed, EMPTY), (EMPTY, closed)):
                    with self.subTest(dialect=dialect, first=before):
                        self.stop(schema(dialect, after, first=before))

    def test_a_successful_conjunct_may_still_allow_a_real_field(self):
        for dialect, _ in DIALECTS[1:]:
            for extra in ({"properties": {"y": True}}, {"patternProperties": {"^y": TEXT}}):
                closed = {"allOf": [{"properties": {"x": False}}, extra], "unevaluatedProperties": False}
                with self.subTest(dialect=dialect, extra=extra):
                    check = generated.output_validator(schema(dialect, closed, first=EMPTY))
                    self.assertTrue(check.is_valid({"y": "ok"}))

    def test_required_keys_are_covered_together_even_across_conjuncts(self):
        x, y = {"properties": {"x": True}}, {"properties": {"y": True}}
        for dialect, _ in DIALECTS[1:]:
            for parts in ({"allOf": [x, y]}, {"allOf": [y, x]}, {**x, "allOf": [y]},
                          {"allOf": [x, {"patternProperties": {"^y$": True}}]}):
                body = {"maxProperties": 2, "required": ["x", "y"], **parts}
                with self.subTest(dialect=dialect, parts=parts):
                    self.accepted(covered(dialect, "unevaluatedProperties", body),
                                  [{}, {"a": {"x": 1, "y": 2}}])

    def test_a_free_slot_or_an_inactive_conjunct_does_not_hide_a_cycle(self):
        x, y = {"properties": {"x": True}}, {"properties": {"y": True}}
        for dialect, _ in DIALECTS[1:]:
            for size, extra in ((3, y), (2, x), (2, {"if": False, "then": y})):
                body = {"maxProperties": size, "required": ["x", "y"], "allOf": [x, extra]}
                with self.subTest(dialect=dialect, size=size, extra=extra):
                    self.stop(covered(dialect, "unevaluatedProperties", body))

    def test_successful_selectors_exclude_object_descent_on_x(self):
        for dialect, _ in DIALECTS:
            for clause in ({"additionalProperties": TEXT}, {"patternProperties": {".*": TEXT}},
                           {"patternProperties": {"^x$": {"type": ["string", "null"]}}},
                           {"properties": {"z": True}, "additionalProperties": TEXT},
                           {"patternProperties": {"^x": {"type": ["string", "object"]}, "x$": TEXT}}):
                with self.subTest(dialect=dialect, clause=clause):
                    self.accepted(conditional(dialect, clause), [{}, {"x": "ok"}, {"x": {"y": 1}}])

    def test_excluded_names_possible_types_and_failed_selectors_remain_reachable(self):
        for dialect, _ in DIALECTS:
            for clause in ({"patternProperties": {"^y": TEXT}},
                           {"properties": {"x": True}, "additionalProperties": TEXT},
                           {"patternProperties": {"x": True}, "additionalProperties": TEXT},
                           {"additionalProperties": {"type": ["string", "object"]}}):
                with self.subTest(dialect=dialect, clause=clause):
                    self.stop(conditional(dialect, clause))
            # The condition can fail on a different key even while x is an object.
            self.stop(conditional(dialect, {"additionalProperties": {"type": "object"}}, "else"))
