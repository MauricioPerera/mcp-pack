"""A pointer preserves its destination's dialect and exact object or array keys."""
from copy import deepcopy
import unittest

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_schema_resources import compound, page


class SchemaPointers(unittest.TestCase):
    def test_cross_resource_pointer_inherits_declaration_dialect(self):
        modern = compound(DRAFT7, None)
        del modern["$defs"]["item"]["$id"]
        modern["$defs"]["source"]["properties"]["v"]["$ref"] = "urn:example:root#/$defs/item"
        legacy = {"$schema": CURRENT, "type": "object",
                  "$defs": {"n": {"$id": "urn:example:number", "type": "number"},
                            "old": {"$schema": DRAFT7, "$id": "urn:example:old",
                                    "definitions": {"item": {"$ref": "urn:example:number", "minimum": 2}}}},
                  "properties": {"v": {"$ref": "urn:example:old#/definitions/item"}}}
        for schema, permitted in ((modern, False), (legacy, True)):
            with self.subTest(permitted=permitted):
                original = deepcopy(schema)
                check = generated.validator(schema)
                self.assertTrue(check.is_valid({"v": 2}))
                self.assertFalse(check.is_valid({"v": "wrong"}))
                self.assertEqual(check.is_valid({"v": 1}), permitted)
                self.assertEqual(check.schema, original)
                self.assertEqual(schema, original)

    def test_indices_are_canonical_but_object_keys_are_arbitrary(self):
        options = {"oneOf": [False, True]}
        for key in ("-1", "01", "+1", "0001", "1.0", "1x", "-", "2"):
            with self.subTest(key=key):
                writer, _ = tools()
                requests = []
                writer["outputSchema"] = {"$defs": {"choice": options}, "$ref": "#/$defs/choice/oneOf/" + key}
                with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                    page(writer, requests)
                self.assertEqual(requests, ["first"])
                writer["outputSchema"] = {"$defs": {key: True}, "$ref": "#/$defs/" + key}
                generated.check_schemas([writer])

    def test_broken_fragment_in_an_embedded_resource(self):
        for suffix in ("oneOf/-1", "oneOf/01", "bad~2escape"):
            with self.subTest(suffix=suffix):
                writer, _ = tools()
                writer["outputSchema"] = {
                    "$id": "https://example.invalid/root", "$ref": "target#/" + suffix,
                    "$defs": {"t": {"$id": "target", "oneOf": [{}, {}], "bad~2escape": {}}}}
                with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                    generated.check_schemas([writer])

    def test_malformed_resource_identity_is_a_schema_error(self):
        for dialect in (DRAFT7, CURRENT):
            with self.subTest(dialect=dialect):
                writer, _ = tools()
                writer["outputSchema"] = {"$schema": dialect, "properties": {"v": {"$id": 7}}}
                with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                    generated.check_schemas([writer])
