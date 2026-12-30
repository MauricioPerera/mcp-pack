"""Alternative order affects evaluation, while oneOf also counts matches."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, REF
from test_review_predicates import paired
import test_reference_modes


LENGTH = {"minLength": 2}
PREFIX = {"pattern": "^x"}


class PredicateSets(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_permutations_of_any_and_exactly_one_cover_the_same_cases(self):
        for dialect, _ in DIALECTS:
            for op in ("anyOf", "oneOf"):
                for rules in ([LENGTH, PREFIX], [LENGTH, LENGTH, PREFIX]):
                    with self.subTest(dialect=dialect, op=op, rules=rules):
                        self.stop(paired(dialect, {op: rules}, {op: rules[::-1]}))

    def test_repeating_an_alternative_changes_only_an_exclusive_choice(self):
        left, right = [LENGTH, PREFIX, LENGTH], [PREFIX, LENGTH]
        for dialect, _ in DIALECTS:
            with self.subTest(dialect=dialect):
                check = generated.output_validator(paired(dialect, {"oneOf": left}, {"oneOf": right}))
                self.assertTrue(check.is_valid({"x": "ab"}))
                self.stop(paired(dialect, {"anyOf": left}, {"anyOf": right}))

    def test_evaluation_order_still_controls_which_branch_can_recurse(self):
        for dialect, _ in DIALECTS:
            for op, branch in (("anyOf", REF), ("oneOf", {"allOf": [False, REF]})):
                with self.subTest(dialect=dialect, op=op):
                    safe = {"$schema": dialect, op: [True, branch]}
                    self.assertTrue(generated.output_validator(safe).is_valid({}))
                    self.stop({"$schema": dialect, op: [branch, True]})
