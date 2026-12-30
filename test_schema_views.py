"""A catalog must compare active local schemas without erasing their literal values."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pack
from automation import generated, verify_native
from automation.tool_schemas import schemas, signature
from test_review7 import sent, server


def tool(schema):
    return {"name": "ask", "annotations": {"readOnlyHint": True},
            "inputSchema": {"type": "object"}, "outputSchema": schema}


class SchemaViews(unittest.TestCase):
    def compare(self, stable, live, value, equal):
        original = deepcopy([stable, live])
        a, b = [tool(stable)], [tool(live)]
        reply = {"content": [], "structuredContent": value}
        generated.check_result(b[0], reply)
        if equal:
            generated.check_result(a[0], reply)
        else:
            with self.assertRaises(ValueError):
                generated.check_result(a[0], reply)
        peer = server({"tools": b}, reply)
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            root = Path(folder)
            pack.save(root / "catalog.json", a)
            pack.save(root / "manifest.json", {})
            pack.write(root / "SHA256SUMS", "\n".join(
                f"{digest}  {name}" for name, digest in pack.checksums(root).items()))
            with patch.object(pack, "probe", side_effect=[json.dumps(b), "ok"]) as probe:
                if equal:
                    pack.verify_bundle(root, None)
                    verify_native.session(peer, "v", "generated", expected=schemas(a))
                else:
                    with self.assertRaisesRegex(ValueError, "schemas differ"):
                        pack.verify_bundle(root, None)
                    with self.assertRaisesRegex(ValueError, "schemas differ"):
                        verify_native.session(peer, "v", "generated", expected=schemas(a))
                self.assertEqual(probe.call_count, 2 if equal else 1)
        self.assertEqual([q["name"] for q in sent(peer, "tools/call")],
                         ["ask", "mcp_pack_missing_tool"] if equal else [])
        self.assertEqual(original, [stable, live])

    def test_a_schema_map_can_itself_constrain_a_literal(self):
        for group in ("$defs", "properties", "definitions"):
            def doc(literal):
                return {"type": "object", "$ref": "#/" + group, group: {"const": literal}}
            for left, right in (({"description": "A"}, {"description": "B"}),
                                ({"required": ["a", "b"]}, {"required": ["b", "a"]})):
                with self.subTest(group=group, key=list(left)):
                    self.compare(doc(left), doc(right), right, False)

    def test_schema_map_remains_a_map_when_only_its_child_is_referenced(self):
        def doc(text):
            return {"$ref": "#/$defs/const", "$defs": {"const": {"description": text}}}
        self.compare(doc("A"), doc("B"), {}, True)

    def test_explicit_extension_has_schema_semantics_in_both_verifiers(self):
        def doc(text, fields):
            return {"type": "object", "$ref": "#/x-rules",
                    "x-rules": {"type": "object", "description": text, "required": fields}}
        original = doc("before", ["x", "y"])
        self.compare(original, doc("after", ["x", "y"]), {"x": 1, "y": 2}, True)
        self.compare(original, doc("before", ["y", "x"]), {"x": 1, "y": 2}, True)
        self.compare(original, doc("after", ["x", "z"]), {"x": 1, "z": 2}, False)

    def test_only_the_selected_position_in_an_extension_is_normalized(self):
        def doc(text, other):
            return {"$ref": "#/x~1v/0/a~0b", "x/v": [
                {"a~b": {"$ref": "#/nested"}}, {"description": other}],
                "nested": {"description": text, "properties": {"n": {"description": text}}}}
        self.compare(doc("A", "same"), doc("B", "same"), {"n": 2}, True)
        self.assertNotEqual(signature(doc("A", "l")), signature(doc("A", "r")))

    def test_nested_resources_select_their_own_extension(self):
        def doc(text, value):
            return {"$id": "https://example.invalid/a/", "$ref": "branch#/extension",
                    "extension": {"description": value}, "$defs": {"child": {
                        "$id": "branch", "extension": {"description": text, "required": ["x"]}}}}
        self.compare(doc("A", "same"), doc("B", "same"), {"x": 1}, True)
        self.assertNotEqual(signature(doc("A", "l")), signature(doc("A", "r")))

    def test_alias_cycles_and_literals_preserve_their_distinct_roles(self):
        def literal(text):
            return {"$ref": "#/const", "const": {"description": text}}
        self.assertNotEqual(signature(literal("A")), signature(literal("B")))
        base = {"$ref": "#/x", "x": {"$ref": "#/y"}, "y": {"$ref": "#/x", "description": "a"}}
        other = deepcopy(base)
        other["y"]["description"] = "b"
        self.assertEqual(signature(base), signature(other))
        self.assertNotEqual(signature({"x": base["y"]}), signature({"x": other["y"]}))
        self.assertNotEqual(signature({"const": base}), signature({"const": other}))
