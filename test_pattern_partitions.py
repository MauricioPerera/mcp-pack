"""Match a pattern and its complement on the same successful object path."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, DRAFT7
from test_pattern_slots import EMPTY, NUMBER, TEXT
from test_predicate_annotations import schema
import test_review_reachability
from test_uncovered_kinds import remaining


def split(inside, outside, *, other=None, names=None):
    return {"patternProperties": {"^x": inside, **(other or {})},
            "properties": names or {}, "additionalProperties": outside}


class PatternPartitions(unittest.TestCase):
    stop = test_review_reachability.ReviewReachability.stop
    accepted = test_review_reachability.ReviewReachability.accepted

    def test_incompatible_values_inside_and_outside_leave_only_empty_objects(self):
        for dialect, _ in DIALECTS:
            for extra in (None, {"z$": TEXT}):
                rules = [split(TEXT, NUMBER, other=extra),
                         split(NUMBER, TEXT, other={"z$": NUMBER} if extra else None)]
                for order in (rules, rules[::-1]):
                    with self.subTest(dialect=dialect, order=order):
                        guard = {"allOf": order}
                        check = generated.validator({"$schema": dialect, **guard})
                        self.assertTrue(check.is_valid({}))
                        for name in ("x", "xz", "z", "", "other"):
                            for value in (None, True, {}, [], 42, "yes"):
                                self.assertFalse(check.is_valid({name: value}))
                        self.stop(schema(dialect, guard, first=EMPTY))

    def test_a_named_exception_can_fill_exactly_one_place(self):
        for dialect, _ in DIALECTS:
            for key in ("k", ""):
                guard = {"allOf": [split(TEXT, NUMBER, names={key: True, "x": True}),
                                   split(NUMBER, TEXT)]}
                with self.subTest(dialect=dialect, key=key):
                    self.stop(schema(dialect, guard, first={"maxProperties": 1}))
                    check = generated.output_validator(schema(dialect, guard, first=EMPTY))
                    self.assertTrue(check.is_valid({key: "ok"}))

    def test_each_compatible_region_still_allows_a_nonempty_exit(self):
        for dialect, _ in DIALECTS:
            for rule, witness in ((split(NUMBER, NUMBER), {"z": 2}), (split(TEXT, TEXT), {"x": "yes"}),
                                  (split(NUMBER, TEXT, other={"z$": NUMBER}), {"z": 3})):
                guard = {"allOf": [split(TEXT, NUMBER), rule]}
                with self.subTest(dialect=dialect, rule=rule):
                    check = generated.output_validator(schema(dialect, guard, first=EMPTY))
                    self.assertTrue(check.is_valid(witness))

    def test_child_recursion_is_impossible_in_all_remaining_regions(self):
        samples = [{}, {"x": "ok"}, {"x": 1}, {"z": "ok"}, {"x": {"y": 1}}, {"z": [1]}]
        for dialect, _ in DIALECTS[1:]:
            for array in (False, True):
                for inside in (TEXT, NUMBER, False):
                    with self.subTest(dialect=dialect, inside=inside, array=array):
                        self.accepted(remaining(dialect, split(inside, TEXT), array=array), samples)
                rule = split(TEXT, NUMBER, other={"z$": True}, names={"k": True})
                cover = {"patternProperties": {"z$": True}, "properties": {"k": True}}
                self.accepted(remaining(dialect, rule, array=array, covered=cover), samples)

    def test_a_free_region_or_name_keeps_the_cycle_and_draft_seven_ignores_it(self):
        for dialect, _ in DIALECTS:
            for rule in (split(True, TEXT), split(TEXT, True), split(TEXT, TEXT, names={"k": True})):
                with self.subTest(dialect=dialect, rule=rule):
                    doc = remaining(dialect, rule)
                    if dialect == DRAFT7:
                        self.assertTrue(generated.output_validator(doc).is_valid({"x": {"y": 1}}))
                    else:
                        self.stop(doc)
