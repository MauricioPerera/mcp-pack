"""Generate one jointly valid example while isolating unusable candidates."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS, DRAFT7
from test_persistence import tools
from test_review_candidates import reader
from test_schema_resources import page


def conjunction(*parts, **root):
    writer, read = tools()
    writer["inputSchema"] = {"type": "object", **root, "allOf": [
        {"properties": {"parent_id": {"type": "integer"}}}, writer["inputSchema"], *parts]}
    return [writer, read]


class ConjunctiveExamples(unittest.TestCase):
    def check_both_orders(self, first, second, expected, **root):
        for parts in ((first, second), (second, first)):
            catalog = conjunction(*parts, **root)
            original = deepcopy(catalog)
            with self.subTest(parts=parts, root=root):
                self.assertEqual(generated.cases(catalog[0])[0], [{"data": "sample", **expected}])
                self.assertTrue(Records(catalog).plan)
                self.assertEqual(catalog, original)

    def test_every_declaration_can_supply_a_compatible_value(self):
        for dialect, _ in DIALECTS:
            first = {"properties": {"kind": {}}}
            second = {"properties": {"kind": {"const": 42}}, "required": ["kind"]}
            self.check_both_orders(first, second, {"kind": 42}, **{"$schema": dialect})

    def test_each_field_uses_its_own_compatible_declaration_and_scope(self):
        first = {"required": ["kind", "code"], "properties": {"kind": {}, "code": {"const": 17}}}
        second = {"$id": "inner", "$defs": {"key": {"const": 42}},
                  "properties": {"kind": {"$ref": "#/$defs/key"}, "code": {}}}
        self.check_both_orders(first, second, {"kind": 42, "code": 17},
                               **{"$defs": {"key": {"const": 99}}})

    def test_multiple_candidates_still_obey_all_constraints_and_work_budget(self):
        first = {"required": ["kind"], "properties": {"kind": {"const": 42}}}
        for other in ([{"properties": {"kind": {"const": 17}}}], [{"not": {"required": ["kind"]}}],
                      [{"properties": {"kind": {}}}] * 128):
            catalog = conjunction(*other, first)
            with self.subTest(size=len(other), rule=other[0]):
                self.assertEqual(generated.cases(catalog[0])[0], [])
                self.assertIsNone(Records(catalog).plan)

    def test_draft7_invalid_optional_identifier_keeps_minimum_and_negative_control(self):
        tool = reader({"$ref": "#/extension"}, extension={"$id": 7})
        tool["inputSchema"]["$schema"] = DRAFT7
        calls = []
        page(tool, calls)
        self.assertEqual(calls, ["first", "more", "list", "mcp_pack_missing_tool"])
        self.assertEqual(generated.cases(tool)[0], [{}])
        tool["inputSchema"]["required"] = ["filter"]
        self.assertEqual(generated.cases(tool)[0], [])

    def test_invalid_identifier_in_a_schema_position_still_stops_the_catalog(self):
        tool = reader({"$id": 7})
        tool["inputSchema"]["$schema"] = DRAFT7
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
            page(tool, calls)
        self.assertEqual(calls, ["first"])
