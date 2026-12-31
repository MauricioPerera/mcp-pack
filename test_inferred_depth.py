"""A required key without properties inherits the depth where it was declared."""
from copy import deepcopy
import unittest

from automation import generated
from test_review_lookups import INTEGER, exercise, fixture, obj


class InferredDepth(unittest.TestCase):
    def check(self, schema, level):
        catalog = fixture(schema)
        before = deepcopy(catalog)
        wanted = {"recordId": 137, "cursor": "sample"}
        self.assertTrue(generated.validator(schema, exact=True).is_valid(wanted))
        calls = [args for name, args in exercise(catalog, {"id": 137}) if name == "get"]
        self.assertEqual(calls, [wanted] if level <= 7 else [])
        self.assertEqual(catalog, before)

    def test_declared_and_implicit_children_obey_the_same_depth(self):
        self.assertEqual(generated.SAMPLE_DEPTH, 7)
        for level in (6, 7, 8, 9):
            for explicit in (False, True):
                for op in ("allOf", "anyOf", "then"):
                    part = {"required": ["cursor"]}
                    if explicit:
                        part["properties"] = {"cursor": {}}
                    for _ in range(level - 1):
                        part = {"if": True, "then": part} if op == "then" else {op: [part]}
                    with self.subTest(level=level, explicit=explicit, op=op):
                        self.check({**obj(recordId=INTEGER), **part}, level)

    def test_following_a_reference_also_counts(self):
        for level in (7, 8):
            branch = {"$ref": "#/definitions/leaf"}
            for _ in range(level - 2):
                branch = {"allOf": [branch]}
            schema = {**obj(recordId=INTEGER), "definitions": {"leaf": {"required": ["cursor"]}}, **branch}
            with self.subTest(level=level):
                self.check(schema, level)
