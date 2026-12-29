"""A guard can defer an unavoidable cycle or rule it out entirely."""
import unittest

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7
import test_reference_modes


REF = {"$ref": "#"}
X = {"required": ["x"]}
N = {"not": X}
DIALECTS = (DRAFT7, "https://json-schema.org/draft/2019-09/schema", CURRENT)


class Reachability(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_complementary_conditions_leave_no_nonrecursive_path(self):
        for dialect in DIALECTS:
            for first, second in ((X, N), (N, X)):
                with self.subTest(dialect=dialect, first=first):
                    self.stop({"$schema": dialect, "allOf": [
                        {"if": first, "then": REF}, {"if": second, "then": REF}]})
                    self.stop({"$schema": dialect, "allOf": [
                        {"if": first, "then": REF}, {"if": first, "else": REF}]})

    def test_a_failed_outer_guard_stops_a_nested_conjunction(self):
        for dialect in DIALECTS:
            for first, second in ((X, N), (N, X), ({"required": ["x", "y"]}, N)):
                for rest in ({"allOf": [second, REF]}, {"if": second, "then": REF, "else": False}):
                    with self.subTest(dialect=dialect, first=first, rest=rest):
                        rule = {"$schema": dialect, "not": {"allOf": [first, rest]}}
                        check = generated.output_validator(rule)
                        for item in ({}, {"x": 1}, {"y": 1}, {"x": 1, "y": 2}):
                            self.assertTrue(check.is_valid(item))

    def test_branch_reachability_survives_local_references(self):
        for dialect in DIALECTS:
            doc = {"$schema": dialect, "definitions": {"branch": {"if": N, "then": REF}}}
            use = {"$ref": "#/definitions/branch"}
            with self.subTest(dialect=dialect):
                self.stop({**doc, "allOf": [use, {"if": X, "then": REF}]})
                check = generated.output_validator({**doc, "if": X, "then": use})
                self.assertTrue(check.is_valid({}))
                self.assertTrue(check.is_valid({"x": 1}))

    def test_unconditional_error_collection_still_reaches_the_cycle(self):
        for dialect in DIALECTS:
            inner = {"allOf": [X, {"allOf": [N, REF]}]}
            with self.subTest(dialect=dialect):
                self.stop({"$schema": dialect, "anyOf": [inner, True]})
                check = generated.output_validator({"$schema": dialect, "oneOf": [True, inner]})
                self.assertTrue(check.is_valid({}))
                self.assertTrue(check.is_valid({"x": 1}))
