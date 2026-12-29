"""Dynamic annotations and URI syntax at the offline publication boundary."""
from copy import deepcopy
import unittest

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7
from test_schema_resources import page
from test_persistence import tools


def dynamic(keyword, arrays=False):
    outer = {"$schema": CURRENT, "$id": "https://example.invalid/root", "$dynamicAnchor": "n",
             "properties": {"child": {"$ref": "inner"}}}
    fallback = {"$dynamicAnchor": "n"}
    inner = {"$id": "inner", keyword: "#n", "$defs": {"fallback": fallback}}
    outer["$defs"] = {"inner": inner}
    if arrays:
        outer["prefixItems"] = [True]
        fallback["prefixItems"] = [True, True]
        inner["unevaluatedItems"] = False
    else:
        outer["properties"]["x"] = True
        fallback["properties"] = {"y": True}
        inner["unevaluatedProperties"] = False
    return outer


class ReferenceSemantics(unittest.TestCase):
    def check(self, schema, good, bad):
        tool = {"name": "read", "inputSchema": {}, "outputSchema": schema}
        generated.check_schemas([tool])
        generated.check_result(tool, {"content": [], "structuredContent": good})
        with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
            generated.check_result(tool, {"content": [], "structuredContent": bad})

    def test_static_and_dynamic_evaluated_properties_are_distinct(self):
        x, y = {"child": {"x": 1}}, {"child": {"y": 1}}
        for keyword, good, bad in (("$ref", y, x), ("$dynamicRef", x, y)):
            with self.subTest(keyword=keyword):
                self.check(dynamic(keyword), good, bad)

    def test_static_and_dynamic_evaluated_items_are_distinct(self):
        for keyword, count in (("$ref", 2), ("$dynamicRef", 1)):
            with self.subTest(keyword=keyword):
                self.check(dynamic(keyword, arrays=True), {"child": list(range(count))},
                           {"child": list(range(count + 1))})

    def test_dynamic_scope_through_an_external_resource(self):
        def anchor(k):
            return {"$dynamicAnchor": "n", "properties": {k: True}}
        doc = {"$id": "https://example.invalid/root", "$ref": "a", "unevaluatedProperties": False,
               "$defs": {"a": {"$id": "a", "$dynamicRef": "#n", "$defs": {"b": anchor("y")}},
                         "c": anchor("x")}}
        self.check(doc, {"x": 1}, {"y": 1})

    def test_invalid_resource_names_fail_before_the_next_page(self):
        for uri in ("has space", "has\nspace", "control\x00", "tab\there", "bad\x7f", "a%G0"):
            for field in ("inputSchema", "outputSchema"):
                writer, _ = tools()
                writer[field] = {"$id": uri, "type": "object"}
                calls = []
                with self.subTest(uri=uri, field=field):
                    with self.assertRaisesRegex(ValueError, "Invalid " + field):
                        page(writer, calls)
                    self.assertEqual(calls, ["first"])

    def test_validate_references_before_urljoin(self):
        for ref, target, valid in (("has space", "has space", False), ("has\nspace", "hasspace", False),
                                   ("has%20space", "has%20space", True)):
            writer, _ = tools()
            writer["outputSchema"] = {"$defs": {"t": {"$id": target, "type": "object"}}, "$ref": ref}
            calls = []
            with self.subTest(ref=ref):
                if valid:
                    page(writer, calls)
                    self.assertIn("put", calls)
                else:
                    with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                        page(writer, calls)
                    self.assertEqual(calls, ["first"])

    def test_input_extension_chain_is_checked_even_when_not_callable(self):
        for eligible in (True, False):
            for ref in ("#/%GG", "#/%", "#/bad name"):
                writer, _ = tools()
                if not eligible:
                    writer.pop("annotations")
                schema = writer["inputSchema"]
                schema.update({"x": {"$ref": "#/y"}, "y": {"type": "string", "$ref": ref}})
                schema["properties"]["data"] = {"$ref": "#/x"}
                calls = []
                with self.subTest(eligible=eligible, ref=ref):
                    with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                        page(writer, calls)
                    self.assertEqual(calls, ["first"])

    def test_input_literals_and_inactive_keywords_stay_opaque(self):
        writer, _ = tools()
        opaque = {"$ref": "#/%GG"}
        schema = writer["inputSchema"]
        schema.update({"$schema": DRAFT7, "x": {"type": "string", "$dynamicRef": "#/%GG"},
                       "y": deepcopy(opaque), "examples": [{"data": "ok", "literal": opaque}]})
        schema["properties"]["data"] = {"$ref": "#/x"}
        calls = []
        page(writer, calls)
        self.assertIn("put", calls)
