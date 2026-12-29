"""Keep invalid declarations and large Python integers local to the affected branch."""
from decimal import Decimal
import sys
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_generated import tool
from test_schema_resources import page


class NestedSchemaInputs(unittest.TestCase):
    def test_reachable_uri_behind_invalid_declaration(self):
        for dialect, _ in DIALECTS:
            for declaration in ({"properties": 3}, {"properties": {"p": {"$id": 4}}},
                                {"properties": {"p": {"$anchor": []}}}):
                schema = {
                    "$schema": dialect, "type": "object", "$ref": "#/x",
                    "x": {"$ref": "#/y", **declaration},
                    "y": {"$ref": "#/%GG"},
                }
                calls = []
                with self.subTest(dialect=dialect, declaration=declaration):
                    with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                        page({"name": "excluded", "inputSchema": schema}, calls)
                    self.assertEqual(calls, ["first"])

    def test_unreachable_malformed_uri_keeps_pagination(self):
        for dialect, _ in DIALECTS:
            schema = {
                "$schema": dialect, "type": "object", "$ref": "#/x",
                "x": {"$ref": "#/y", "properties": {"p": {"$id": 4}}},
                "y": {"type": "object"}, "unused": {"$ref": "#/%GG"},
            }
            calls = []
            with self.subTest(dialect=dialect):
                page({"name": "excluded", "inputSchema": schema}, calls)
                self.assertEqual(calls, ["first", "more", "mcp_pack_missing_tool"])

    def test_native_const_keeps_the_small_alternative(self):
        limit = getattr(sys, "get_int_max_str_digits", lambda: 0)
        before = limit()
        for sign in (-1, 1):
            n = sign * (10**5000 + 13)
            rule = {"anyOf": [{"const": n}, {"const": 1}]}
            for make in (generated.validator, generated.output_validator):
                with self.subTest(validator=make.__name__, sign=sign):
                    check = make(rule)
                    self.assertTrue(check.is_valid(1))
                    self.assertTrue(check.is_valid(Decimal(n)))
                    self.assertFalse(check.is_valid(Decimal(n + 1)))
                    self.assertFalse(check.is_valid(True))
                    self.assertIs(rule["anyOf"][0]["const"], n)
            self.assertEqual(generated.cases(tool({"n": rule}))[0], [{"n": 1}])
        self.assertEqual(limit(), before)

    def test_nested_native_values_survive_first_branch_rejection(self):
        limit = getattr(sys, "get_int_max_str_digits", lambda: 0)
        before = limit()
        for dialect, _ in DIALECTS:
            for make in (generated.validator, generated.output_validator):
                for sign in (-1, 1):
                    n = sign * (10**5000 + 13)
                    bound = {"maximum": 1} if sign > 0 else {"minimum": 1}
                    branch = {"anyOf": [bound, {"type": "integer"}]}
                    schema = {"$schema": dialect, "type": "object",
                              "properties": {"rows": {"items": {"properties": {"n": branch}}}}}
                    payload = {"rows": [{"n": n}]}
                    with self.subTest(dialect=dialect, validator=make.__name__, sign=sign):
                        check = make(schema)
                        self.assertTrue(check.is_valid(payload))
                        check.validate(payload)
                        self.assertEqual(list(check.iter_errors(payload)), [])
                        self.assertIs(payload["rows"][0]["n"], n)
                        self.assertFalse(make({"const": 1}).is_valid(n))
        self.assertEqual(limit(), before)


if __name__ == "__main__":
    unittest.main()
