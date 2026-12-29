"""Static output references must resolve locally before a tool can run."""
from contextlib import redirect_stdout
import io
import unittest

from jsonschema import SchemaError

from automation import generated, records
from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_schema_resources import page


class OutputReferences(unittest.TestCase):
    def test_missing_reference_stops_page_one_including_excluded_tools(self):
        for output in ({"$ref": "#/$defs/missing"},
                       {"$ref": "#unknown"},
                       {"$ref": "#/title", "title": "text"},
                       {"properties": {"optional": {"$ref": "urn:example:absent"}}},
                       {"$ref": "#/$defs/a", "$defs": {"a": {"allOf": [{"$ref": "#/missing"}]}}},
                       {"$id": "https://example.invalid/root", "$ref": "missing.json"}):
            for eligible in (True, False):
                with self.subTest(output=output, eligible=eligible):
                    writer, _ = tools()
                    if not eligible:
                        del writer["annotations"]
                    requests = []
                    writer["outputSchema"] = output
                    with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                        page(writer, requests)
                    self.assertEqual(requests, ["first"])

    def test_no_generated_or_persistence_write_before_resolution(self):
        for probe in (False, True):
            writer, reader = tools()
            writer["outputSchema"] = {"$ref": "#/$defs/missing"}
            calls = []

            def invoke(name, args):
                calls.append(name)
                return {"content": [], "structuredContent": {}}

            with self.subTest(probe=probe), redirect_stdout(io.StringIO()):
                with self.assertRaises((SchemaError, ValueError)):
                    if probe:
                        records.Records([writer, reader]).write(invoke)
                    else:
                        generated.exercise([writer], invoke)
                self.assertEqual(calls, [])

    def test_local_references_anchors_recursion_and_relative_resources(self):
        obj = {"type": "object"}
        for output in ({"$ref": "#/$defs/a~1b~0c/oneOf/0", "$defs": {"a/b~c": {"oneOf": [obj]}}},
                       {"$ref": "#/$defs/ok", "$defs": {"ok": True}},
                       {"$ref": "#here", "$defs": {"node": {"$anchor": "here", **obj}}},
                       {"properties": {"child": {"$ref": "#"}}},
                       {"$schema": CURRENT, "$id": "https://example.invalid/root", "$ref": "sub/a",
                        "$defs": {"a": {"$id": "sub/a", "$ref": "b"},
                                  "b": {"$id": "sub/b", **obj}}},
                       {"$schema": DRAFT7, "$ref": "#/definitions/ok", "definitions": {"ok": obj},
                        "properties": {"ignored": {"$ref": "#/missing"}}}):
            with self.subTest(output=output):
                writer, _ = tools()
                writer["outputSchema"] = output
                requests = []
                page(writer, requests)
                self.assertEqual(requests, ["first", "more", "put", "mcp_pack_missing_tool"])

    def test_literals_are_opaque_and_resolved_constraints_still_apply(self):
        data = {"$ref": "#/missing"}
        schema = {"$defs": {"ok": {"type": "object", "const": data}}, "$ref": "#/$defs/ok",
                  "default": data, "examples": [data], "x-note": data}
        tool = {"name": "put", "inputSchema": {}, "outputSchema": schema}
        generated.check_schemas([tool])
        generated.check_result(tool, {"content": [], "structuredContent": data})
        with self.assertRaisesRegex(ValueError, "outputSchema"):
            generated.check_result(tool, {"content": [], "structuredContent": {}})
