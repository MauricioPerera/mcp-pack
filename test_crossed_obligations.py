"""Prove a lookup key across sibling choices, including their conditional dependencies."""
from copy import deepcopy
from itertools import permutations, product
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS, DRAFT7
from test_review_lookups import INTEGER, exercise, fixture


A, B, ID = ({"required": [name]} for name in ("a", "b", "recordId"))


def reader(dialect, parts):
    return {"$schema": dialect, "type": "object", "allOf": list(parts),
            "properties": {"a": INTEGER, "b": INTEGER, "recordId": INTEGER}}


class CrossedObligations(unittest.TestCase):
    def check_lookup(self, schema, op):
        catalog = fixture(schema)
        before = deepcopy(catalog)
        check = generated.validator(schema, exact=True)
        for a, b, key in product((False, True), repeat=3):
            args = {k: 1 for k, on in zip(("a", "b", "recordId"), (a, b, key)) if on}
            self.assertEqual(check.is_valid(args), key and ((a or b) if op == "anyOf" else a != b))
        self.assertEqual(generated.required_fields(catalog[0]), ("recordId",))
        self.assertIsNone(Records(catalog[:2]).plan)
        calls = exercise(catalog, {"id": 101})
        self.assertEqual([name for name, _ in calls], ["put", "list", "get"])
        self.assertEqual(calls[-1][1]["recordId"], 101)
        self.assertTrue(check.is_valid(calls[-1][1]))
        self.assertEqual(catalog, before)

    def test_condition_and_choice_meet_in_both_orders(self):
        for dialect, dep in DIALECTS:
            gate = {"if": A, "then": ID, "else": {dep: {"b": ID}}}
            for op in ("anyOf", "oneOf"):
                for parts in permutations([{op: [A, B]}, gate]):
                    with self.subTest(dialect=dialect, op=op, parts=parts):
                        self.check_lookup(reader(dialect, parts), op)

    def test_each_sibling_alternative_keeps_its_local_resource(self):
        for dialect, dep in DIALECTS:
            names = "dependencies" if dialect == DRAFT7 else "dependentRequired"
            ref = {"$ref": "#/definitions/key"}
            local = {"$id": "inner", "definitions": {"key": ID},
                     "anyOf": [{dep: {"a": ref, "b": ref}}, {names: {"a": ["recordId"], "b": ["recordId"]}}]}
            for parts in permutations([{"oneOf": [B, A]}, local]):
                with self.subTest(dialect=dialect, parts=parts):
                    self.check_lookup({**reader(dialect, parts), "definitions": {"key": {}}}, "oneOf")

    def test_optional_or_inactive_dependencies_do_not_prove_an_id(self):
        for dialect, dep in DIALECTS:
            inactive = "dependentSchemas" if dialect == DRAFT7 else "dependencies"
            for other in ({}, {dep: {"a": ID}}, {inactive: {"b": ID}}):
                gate = {"if": A, "then": ID, "else": other}
                for parts in permutations([{"anyOf": [A, B]}, gate]):
                    schema = reader(dialect, parts)
                    with self.subTest(dialect=dialect, parts=parts):
                        self.assertTrue(generated.validator(schema, exact=True).is_valid({"b": 1}))
                        self.assertEqual(generated.required_fields(fixture(schema)[0]), ())

    def test_a_partial_product_never_proves_an_optional_key(self):
        choices = [{"anyOf": [ID, {"required": [str(i)]}]} for i in range(16)]
        schema = {**reader(DIALECTS[-1][0], choices), "required": ["page"]}
        valid = {"page": 4, **{str(i): 1 for i in range(16)}}
        self.assertTrue(generated.validator(schema, exact=True).is_valid(valid))
        self.assertEqual(generated.required_fields(fixture(schema)[0]), ("page",))
