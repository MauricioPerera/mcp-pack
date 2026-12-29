"""Nested schemas must retain their dialect and their exact number checks."""
import json
import unittest

from jsonschema import Draft7Validator, Draft202012Validator

from automation import generated
from automation.tool_schemas import schema_json
from test_generated_numbers import exercise


DRAFT7 = "http://json-schema.org/draft-07/schema#"
CURRENT = "https://json-schema.org/draft/2020-12/schema"


class NumericDialects(unittest.TestCase):
    def test_nested_dialect_keeps_exact_multiples(self):
        for dialect in (DRAFT7, CURRENT):
            with self.subTest(dialect=dialect):
                rule = '{"$schema":"%s","multipleOf":1e-4097}' % dialect
                self.assertEqual(exercise('{"const":1}', rule, "1")[0], [1])
                with self.assertRaisesRegex(ValueError, "outputSchema"):
                    exercise('{"const":1}', rule, "1e-4098")

    def test_referenced_resource_keeps_large_integers_and_local_references(self):
        for dialect in (DRAFT7, CURRENT):
            resource = {"$schema": dialect, "$id": "urn:example:output", "type": "object",
                        "definitions": {"count": {"type": "integer"}},
                        "properties": {"value": {"$ref": "#/definitions/count"}}}
            tool = {"outputSchema": {"$defs": {"inner": resource}, "$ref": "#/$defs/inner"}}
            with self.subTest(dialect=dialect):
                data = {"content": [], "structuredContent": {"value": schema_json("1e5000")}}
                generated.check_result(tool, data)
                data["structuredContent"]["value"] = schema_json("1e-5000")
                with self.assertRaisesRegex(ValueError, "outputSchema"):
                    generated.check_result(tool, data)

    def test_explicit_legacy_dialect_and_global_validators_are_preserved(self):
        before = [dict(cls.VALIDATORS) for cls in (Draft7Validator, Draft202012Validator)]
        rule = json.dumps({"$schema": DRAFT7, "type": "object", "dependencies": {"x": ["y"]}})
        self.assertEqual(exercise('{"const":1}', rule, '{"x":1,"y":2}')[0], [1])
        with self.assertRaisesRegex(ValueError, "outputSchema"):
            exercise('{"const":1}', rule, '{"x":1}')
        self.assertEqual(before, [dict(cls.VALIDATORS) for cls in (Draft7Validator, Draft202012Validator)])
