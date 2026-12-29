"""A catalog error stops pagination. A bad optional example stays local."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


def reader(field, **extensions):
    tool = tools()[1]
    tool["inputSchema"] = {"type": "object", "properties": {"filter": field}, **extensions}
    return tool


class CandidateIsolation(unittest.TestCase):
    def assert_minimum(self, tool):
        generated.check_schemas([tool])
        self.assertEqual(generated.cases(tool)[0], [{}])
        calls = []
        page(tool, calls)
        self.assertEqual(calls, ["first", "more", "list", "mcp_pack_missing_tool"])

    def test_optional_unusable_extension_never_discards_the_minimum(self):
        for target in ({"type": "number", "multipleOf": 0}, {"properties": 3}):
            with self.subTest(target=target):
                self.assert_minimum(reader({"$ref": "#/extension"}, extension=target))

    def test_optional_reference_failure_during_validation(self):
        for ref in ("#/properties/filter", "#/missing"):
            with self.subTest(ref=ref):
                self.assert_minimum(reader({"allOf": [{"$ref": ref}, True]}))

    def test_cyclic_optional_branch_keeps_the_call_and_negative_control(self):
        tool = reader({"anyOf": [{"$ref": "#/$defs/loop"}, {"type": "string"}]},
                      **{"$defs": {"loop": {"$ref": "#/$defs/loop"}}})
        self.assert_minimum(tool)

    def test_valid_optional_field_still_gets_exercised(self):
        self.assertEqual(generated.cases(reader({"type": "string"}))[0], [{}, {"filter": "sample"}])

    def test_invalid_active_uri_cannot_be_hidden_by_an_unusable_nested_resource(self):
        for dialect, _ in DIALECTS:
            for identifier in ("https://[", "https://example.org/ok"):
                writer = tools()[0]
                schema = writer["inputSchema"]
                schema.update({"$schema": dialect, "outer": {
                    "$ref": "#/next", "properties": {"z": {"$id": identifier}}},
                    "next": {"$ref": "#/%GG"}})
                schema["properties"]["optional"] = {"$ref": "#/outer"}
                calls = []
                with self.subTest(dialect=dialect, identifier=identifier):
                    with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                        page(writer, calls)
                    self.assertEqual(calls, ["first"])

    def test_invalid_input_id_in_active_extension_stops_an_eligible_write(self):
        writer = tools()[0]
        schema = writer["inputSchema"]
        schema["properties"]["optional"] = {"$ref": "#/outer"}
        schema["outer"] = {"properties": {"z": {"$id": "https://["}}}
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
            page(writer, calls)
        self.assertEqual(calls, ["first"])

    def test_unreferenced_extension_and_literal_remain_data(self):
        opaque = {"properties": {"z": {"$id": "https://["}}, "$ref": "#/%GG"}
        tool = reader({"const": opaque}, unused=opaque)
        self.assertEqual(generated.cases(tool)[0], [{}, {"filter": opaque}])

    def test_invalid_catalog_and_actual_reply_still_stop_the_session(self):
        for tool, pattern, seen in (
                (reader({"type": "number", "multipleOf": 0}), "inputSchema", ["first"]),
                (dict(reader({"type": "string"}), outputSchema={"required": ["field"]}),
                 "outputSchema", ["first", "more", "list"])):
            with self.subTest(pattern=pattern):
                calls = []
                with self.assertRaisesRegex(ValueError, pattern):
                    page(tool, calls)
                self.assertEqual(calls, seen)
