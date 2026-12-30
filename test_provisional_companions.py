"""Presence conditions see required keys even before their values can be sampled."""
from copy import deepcopy
from itertools import permutations
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, exercise, fixture, obj


FLAG = {"required": ["flag"]}
ONE = obj(flag={"const": 1})
PAGE = obj(page={"const": 4})


class ProvisionalCompanions(unittest.TestCase):
    def check_call(self, schema, identifier, **extra):
        catalog = fixture(schema)
        before = deepcopy(catalog)
        expected = {"recordId": identifier, **extra}
        self.assertTrue(generated.validator(schema, exact=True).is_valid(expected))
        self.assertEqual(exercise(catalog, {"id": identifier}), [
            ("put", {"data": "sample"}), ("list", {}), ("get", expected)])
        self.assertEqual(catalog, before)

    def test_a_failed_provisional_value_does_not_erase_presence(self):
        for dialect, _ in DIALECTS:
            for conflict in (False, {"const": 0}):
                other = obj(page={"const": 9})
                other["properties"]["flag"] = conflict
                gate = {"if": FLAG, "then": PAGE, "else": other}
                for value, arm in ((101, "then"), (102, "else")):
                    bound = {"if": {"properties": {"recordId": {"const": value}}}, arm: ONE}
                    for parts in permutations([bound, gate]):
                        schema = {"$schema": dialect, **obj(recordId=INTEGER), "allOf": list(parts)}
                        with self.subTest(dialect=dialect, parts=parts):
                            self.check_call(schema, 101, flag=1, page=4)
                            self.check_call(schema, 102, page=9)

    def test_a_proven_key_selects_the_only_possible_arm_from_the_start(self):
        for dialect, _ in DIALECTS:
            for guard in (FLAG, {"allOf": [True, {"$ref": "#/definitions/present"}]}):
                condition = {"if": guard, "then": ONE, "else": False}
                schema = {"$schema": dialect, **obj(recordId=INTEGER), "definitions": {"present": FLAG},
                          "allOf": [condition, {"if": FLAG, "then": PAGE}]}
                with self.subTest(dialect=dialect, guard=guard):
                    self.assertCountEqual(generated.required_fields(fixture(schema)[0]), ["recordId", "flag", "page"])
                    self.check_call(schema, 101, flag=1, page=4)

    def test_an_impossible_provisional_branch_can_disappear(self):
        bound = {"if": {"properties": {"recordId": {"const": 101}}}, "then": ONE}
        gate = {"if": FLAG, "then": PAGE, "else": {"allOf": [False]}}
        for parts in permutations([gate, bound]):
            schema = {**obj(recordId=INTEGER), "allOf": list(parts)}
            with self.subTest(parts=parts):
                self.check_call(schema, 101, flag=1, page=4)

    def test_a_genuine_conflict_still_prevents_the_call(self):
        for contradiction in (False, {"const": 0}):
            schema = {**obj(recordId=INTEGER, flag=contradiction),
                      "allOf": [{"if": FLAG, "then": ONE, "else": False}]}
            with self.subTest(contradiction=contradiction):
                self.assertEqual(exercise(fixture(schema), {"id": 101}), [("put", {"data": "sample"}), ("list", {})])
