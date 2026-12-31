"""A dialect-only boundary governs optional pointers on every lookup."""
import unittest

from jsonschema import SchemaError

from automation import generated
from test_condition_equivalence import DRAFT4
from test_dependency_guards import CURRENT, DRAFT7, DRAFT2019
from test_persistence import tools
from test_schema_resources import page


ROOT = "https://example.invalid/base/root"
CASES = ((DRAFT7, CURRENT, {"items": [{"type": "string"}]}),
         (DRAFT2019, CURRENT, {"items": [{"type": "string"}]}),
         (DRAFT7, DRAFT4, {"properties": {"x": True}}))


def doc(outer, inner, child, named=False):
    parent = {"$schema": inner, "extension": child}
    if named:
        parent["id" if inner == DRAFT4 else "$id"] = "inner"
    return {"$schema": outer, "$id": ROOT, "definitions": {"parent": parent}, "required": ["data"],
            "properties": {"data": {"$ref": "#/definitions/parent/extension"}}}


class PointerOwners(unittest.TestCase):
    def test_invalid_extension_never_becomes_callable_on_retry(self):
        for outer, inner, invalid in CASES:
            for named in (False, True):
                with self.subTest(outer=outer, inner=inner, named=named):
                    schema = doc(outer, inner, {"type": "string", **invalid}, named)
                    check = generated.validator(schema, exact=True)
                    target = check.schema["definitions"]["parent"]["extension"]
                    for _ in range(3):
                        self.assertIsNone(target.dialect)
                        with self.assertRaises(SchemaError):
                            check.is_valid({"data": "sample"})
                        self.assertIsNone(target.base)

    def test_invalid_inputs_are_skipped_and_invalid_outputs_stop_pagination(self):
        for outer, inner, invalid in CASES:
            for named in (False, True):
                with self.subTest(outer=outer, inner=inner, named=named):
                    schema = doc(outer, inner, {"type": "string", **invalid}, named)
                    calls = []
                    page({**tools()[0], "inputSchema": schema}, calls)
                    self.assertEqual(calls, ["first", "more", "mcp_pack_missing_tool"])
                    calls = []
                    with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                        page({**tools()[0], "outputSchema": schema}, calls)
                    self.assertEqual(calls, ["first"])

    def test_successful_lookups_keep_the_resource_base_and_the_nearest_dialect(self):
        for outer, inner, _ in CASES:
            for named in (False, True):
                with self.subTest(outer=outer, inner=inner, named=named):
                    schema = doc(outer, inner, {"type": "string"}, named)
                    calls = []
                    page({**tools()[0], "inputSchema": schema}, calls)
                    self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
                    check = generated.validator(schema, exact=True)
                    parent = check.schema["definitions"]["parent"]
                    for _ in range(2):
                        self.assertTrue(check.is_valid({"data": "sample"}))
                        self.assertFalse(check.is_valid({"data": 2}))
                        self.assertIs(parent["extension"].dialect, parent.dialect)
                        self.assertEqual(parent["extension"].base, ROOT[:-4] + "inner" if named else ROOT)

    def test_multiple_unnamed_ancestors_do_not_override_the_closest_dialect(self):
        schema = doc(DRAFT7, CURRENT, {"type": "string", "properties": {"x": True}})
        parent = schema["definitions"]["parent"]
        child = parent.pop("extension")
        parent["definitions"] = {"nested": {"$schema": DRAFT4, "payload": [child]}}
        schema["properties"]["data"]["$ref"] = "#/definitions/parent/definitions/nested/payload/0"
        check = generated.validator(schema, exact=True)
        for _ in range(2):
            with self.assertRaises(SchemaError):
                check.is_valid({"data": "sample"})
