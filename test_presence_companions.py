"""Equivalent presence tests see required keys even in a temporary conflict."""
from copy import deepcopy
from itertools import permutations
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, exercise, fixture, obj


PRESENT = {"required": ["flag"]}
BIND = {"if": {"properties": {"recordId": {"const": 137}}}, "then": obj(flag={"const": 1})}


class PresenceCompanions(unittest.TestCase):
    def check(self, schema, key, **extra):
        catalog = fixture(schema)
        before = deepcopy(catalog)
        wanted = {"recordId": key, **extra}
        self.assertTrue(generated.validator(schema, exact=True).is_valid(wanted))
        self.assertEqual(exercise(catalog, {"id": key}), [
            ("put", {"data": "sample"}), ("list", {}), ("get", wanted)])
        self.assertEqual(catalog, before)

    def test_neutral_properties_single_choices_and_local_references(self):
        for dialect, _ in DIALECTS:
            for guard in ({**PRESENT, "properties": {"flag": True}},
                          {**PRESENT, "properties": {"flag": {}}},
                          {"anyOf": [PRESENT]}, {"oneOf": [PRESENT]},
                          {"oneOf": [False, {"$ref": "#/definitions/present"}]}):
                other = obj(page={"const": 9})
                other["properties"]["flag"] = False
                gate = {"$id": "child", "definitions": {"present": PRESENT},
                        "if": guard, "then": obj(page={"const": 4}), "else": other}
                for parts in permutations([gate, BIND]):
                    schema = {"$schema": dialect, **obj(recordId=INTEGER),
                              "definitions": {"present": False}, "allOf": list(parts)}
                    with self.subTest(dialect=dialect, parts=parts):
                        self.check(schema, 137, flag=1, page=4)
                        self.check(schema, 138, page=9)

    def test_value_constraints_and_overlapping_choices_are_not_presence(self):
        for guard in ({**PRESENT, "properties": {"flag": {"const": 2}}},
                      {"oneOf": [PRESENT, True]}):
            gate = {"if": guard, "then": obj(page={"const": 4}), "else": obj(page={"const": 9})}
            with self.subTest(guard=guard):
                self.check({**obj(recordId=INTEGER, flag={"const": 1}), **gate}, 137, flag=1, page=9)
