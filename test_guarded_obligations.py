"""The true arm inherits the guard's requirements before branch intersection."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS, DRAFT7
from test_review_lookups import INTEGER, exercise, fixture


KEY = {"required": ["recordId"]}
FLAG = {"required": ["flag"]}


class GuardedObligations(unittest.TestCase):
    def check_bound(self, schema):
        catalog = fixture(schema)
        before = deepcopy(catalog)
        check = generated.validator(schema, exact=True)
        self.assertEqual([check.is_valid(v) for v in ({}, {"flag": 1}, {"recordId": 101},
                          {"flag": 1, "recordId": 101})], [False, False, True, True])
        self.assertEqual(generated.required_fields(catalog[0]), ("recordId",))
        self.assertIsNone(Records(catalog[:2]).plan)
        self.assertEqual(exercise(catalog, {"id": 101}), [
            ("put", {"data": "sample"}), ("list", {}), ("get", {"recordId": 101})])
        self.assertEqual(catalog, before)

    def test_dependencies_of_the_guard_count_even_without_then(self):
        for dialect, schemas in DIALECTS:
            names = "dependencies" if dialect == DRAFT7 else "dependentRequired"
            for dependency in ({names: {"flag": ["recordId"]}}, {schemas: {"flag": KEY}}):
                for then in ({}, {"then": {}}, {"then": FLAG}):
                    with self.subTest(dialect=dialect, dependency=dependency, then=then):
                        self.check_bound({"$schema": dialect, "type": "object", "if": FLAG, "else": KEY,
                                          "properties": {"flag": {"const": 1}, "recordId": INTEGER},
                                          **dependency, **then})

    def test_local_guard_and_inherited_dependency_in_either_order(self):
        for dialect, keyword in DIALECTS:
            inner = {"$id": "inner", "definitions": {"guard": FLAG},
                     "if": {"allOf": [True, {"$ref": "#/definitions/guard"}]}, "else": KEY}
            dep = {keyword: {"flag": KEY}}
            for parts in ([inner, dep], [dep, inner]):
                with self.subTest(dialect=dialect, parts=parts):
                    self.check_bound({"$schema": dialect, "type": "object", "allOf": parts,
                                      "definitions": {"guard": True}, "properties": {"recordId": INTEGER}})

    def test_optional_keys_and_inactive_keywords_do_not_prove_identity(self):
        for dialect, keyword in DIALECTS:
            wrong = "dependentSchemas" if dialect == DRAFT7 else "dependencies"
            for body, valid in (({"if": FLAG}, {"flag": 1}),
                                ({"if": FLAG, wrong: {"flag": KEY}}, {"flag": 1}),
                                ({"if": FLAG, keyword: {"other": KEY}}, {"flag": 1}),
                                ({"if": {"properties": {"flag": INTEGER}}, keyword: {"flag": KEY}}, {})):
                schema = {"$schema": dialect, "type": "object", "else": KEY, **body}
                with self.subTest(dialect=dialect, body=body):
                    self.assertTrue(generated.validator(schema, exact=True).is_valid(valid))
                    self.assertEqual(generated.required_fields(fixture(schema)[0]), ())
