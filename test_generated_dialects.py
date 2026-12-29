"""Sampling must use the same dialect and local resource as validation."""
import unittest

from test_generated_schema import publish
from test_numeric_dialects import CURRENT, DRAFT7


class GeneratedDialects(unittest.TestCase):
    def test_tuple_keywords_inherit_the_enclosing_resource_dialect(self):
        for outer, inner, tail, value in ((DRAFT7, CURRENT, False, 4),
                                          (CURRENT, DRAFT7, {"const": "legacy"}, "legacy")):
            with self.subTest(inner=inner):
                array = {"type": "array", "prefixItems": [{"const": 4}], "items": tail, "minItems": 1}
                resource = {"$id": "urn:example:nested", "$schema": inner, "type": "object",
                            "properties": {"a": array}, "required": ["a"]}
                self.assertEqual(publish(resource, dialect=outer), [{"a": [value]}])

    def test_tuple_entries_use_their_own_definitions(self):
        for outer, inner, key in ((DRAFT7, CURRENT, "$defs"), (CURRENT, DRAFT7, "definitions")):
            with self.subTest(inner=inner):
                item = {"$ref": "#/" + key + "/name"}
                resource = {"$id": "urn:example:array", "$schema": inner, "type": "array",
                            key: {"name": {"const": "inside"}}, "minItems": 1,
                            "items": [item] if inner == DRAFT7 else item}
                self.assertEqual(publish(resource, dialect=outer), [["inside"]])

    def test_pointer_enters_an_embedded_resource_before_a_second_lookup(self):
        resource = {"$id": "https://example.invalid/inner", "$schema": DRAFT7,
                    "definitions": {"n": {"const": 42}},
                    "properties": {"v": {"$ref": "#/definitions/n"}}}
        ref = {"$ref": "#/$defs/inner/properties/v"}
        self.assertEqual(publish(ref, dialect=CURRENT, definitions={"inner": resource}), [42])

    def test_dialect_declaration_alone_does_not_reset_the_document(self):
        inner = {"$schema": DRAFT7, "type": "array", "items": [{"$ref": "#/$defs/n"}]}
        self.assertEqual(publish(inner, dialect=CURRENT, definitions={"n": {"const": 7}}), [[7]])
