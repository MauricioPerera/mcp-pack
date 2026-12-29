"""A meta-schema alternative must count exact integral decimals like integers."""
import unittest

from jsonschema import SchemaError

from automation import generated
from automation.tool_schemas import schema_json
from test_numeric_dialects import CURRENT, DRAFT7
from test_schema_resources import page

DIALECTS = ("http://json-schema.org/draft-04/schema#", "http://json-schema.org/draft-06/schema#",
            DRAFT7, "https://json-schema.org/draft/2019-09/schema", CURRENT)


def catalog(dialect):
    rule = {"type": "array", "items": {"type": "string", "maxLength": "NUMBER"}}
    return {"name": "excluded", "inputSchema": {"$schema": dialect, "type": "object",
                                                "properties": {"values": rule}}}


class SchemaCounts(unittest.TestCase):
    def test_nested_count_matches_expanded_integer_on_every_page(self):
        for dialect in DIALECTS:
            for text in ("1" + "0" * 4096, "1e4096", "1.00e50000000"):
                with self.subTest(dialect=dialect, text=text[:12]):
                    requests = []
                    page(catalog(dialect), requests, number=text)
                    self.assertEqual(requests, ["first", "more", "mcp_pack_missing_tool"])

    def test_invalid_counts_still_fail_before_page_two(self):
        for dialect in DIALECTS:
            for text in ("-1e4096", "1e-4096", "0.5", "true"):
                with self.subTest(dialect=dialect, text=text):
                    requests = []
                    with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                        page(catalog(dialect), requests, number=text)
                    self.assertEqual(requests, ["first"])

    def test_sibling_constraints_and_instance_minimum_are_not_suppressed(self):
        for dialect in DIALECTS:
            rule = {"$schema": dialect, "items": {"minLength": schema_json("1e4096")}}
            with self.subTest(dialect=dialect):
                self.assertFalse(generated.validator(rule).is_valid(["short"]))
                rule["items"]["multipleOf"] = 0
                with self.assertRaises(SchemaError):
                    generated.validator(rule)
