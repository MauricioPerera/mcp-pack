"""Account for named exceptions separately from other matching object keys."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_pattern_slots import EMPTY, NUMBER, TEXT, closed
from test_predicate_annotations import schema
import test_review_reachability
from test_uncovered_kinds import remaining


def joined(exceptions, reverse=False, **extra):
    parts = [closed({"^x": TEXT}), {"properties": exceptions, "additionalProperties": NUMBER, **extra}]
    return {"allOf": parts[::-1] if reverse else parts}


class FieldExceptions(unittest.TestCase):
    stop = test_review_reachability.ReviewReachability.stop
    accepted = test_review_reachability.ReviewReachability.accepted

    def test_no_matching_key_can_use_a_forbidden_or_conflicting_exception(self):
        for dialect, _ in DIALECTS:
            for reverse in (False, True):
                for exception in (NUMBER, False):
                    with self.subTest(dialect=dialect, reverse=reverse, exception=exception):
                        rule = joined({"x": exception}, reverse)
                        check = generated.validator({"$schema": dialect, **rule})
                        self.assertTrue(check.is_valid({}))
                        for key in ("x", "x2", "z"):
                            for value in (1, True, "ok", [], {}, None):
                                self.assertFalse(check.is_valid({key: value}))
                        self.stop(schema(dialect, rule, first=EMPTY))

    def test_one_compatible_name_leaves_exactly_one_slot(self):
        for dialect, _ in DIALECTS:
            for reverse in (False, True):
                with self.subTest(dialect=dialect, reverse=reverse):
                    rule = joined({"x": True, "x1": NUMBER, "x2": False, "z": TEXT}, reverse)
                    check = generated.output_validator(schema(dialect, rule, first=EMPTY))
                    self.assertTrue(check.is_valid({"x": "ok"}))
                    self.stop(schema(dialect, rule, first={"maxProperties": 1}))

    def test_a_pattern_exception_can_still_match_other_keys(self):
        for dialect, _ in DIALECTS:
            rule = joined({"x": False}, patternProperties={"^xy": True})
            with self.subTest(dialect=dialect):
                check = generated.output_validator(schema(dialect, rule, first=EMPTY))
                self.assertTrue(check.is_valid({"xy2": "ok"}))

    def test_open_members_inherit_only_types_possible_on_the_success_path(self):
        samples = [{}, {"x": "ok", "z": "ok"}, {"z": "ok"}, {"x": {"y": 1}}, {"x": [1]},
                   {"z": [1]}, {"z": {"y": 1}}]
        for dialect, _ in DIALECTS[1:]:
            for array in (False, True):
                for names in ({"x": TEXT}, {"x": False}, {"x": False, "z": NUMBER}):
                    with self.subTest(dialect=dialect, array=array, names=names):
                        rule = {"properties": names, "additionalProperties": TEXT}
                        self.accepted(remaining(dialect, rule, array=array), samples)

    def test_compatible_or_uncovered_keys_still_reach_a_child_cycle(self):
        for dialect, _ in DIALECTS[1:]:
            for array, kind in ((False, "object"), (True, "array")):
                for rule in ({"properties": {"x": True}, "additionalProperties": TEXT},
                             {"properties": {"x": {"type": kind}}, "additionalProperties": TEXT},
                             {"properties": {"x": False}, "patternProperties": {"^y": True},
                              "additionalProperties": TEXT}):
                    with self.subTest(dialect=dialect, rule=rule, kind=kind):
                        self.stop(remaining(dialect, rule, array=array))
                rule = {"properties": {"x": False}, "additionalProperties": TEXT}
                self.stop(remaining(dialect, rule, arm="else", array=array))
