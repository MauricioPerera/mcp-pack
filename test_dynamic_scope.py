"""A dynamic anchor must retain the URI of the chosen resource exactly once."""
import unittest

from automation import generated
from test_numeric_dialects import CURRENT


class DynamicScope(unittest.TestCase):
    def check(self, schema, good, bad):
        tool = {"name": "tree", "inputSchema": {}, "outputSchema": schema}
        generated.check_schemas([tool])
        generated.check_result(tool, {"content": [], "structuredContent": good})
        with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
            generated.check_result(tool, {"content": [], "structuredContent": bad})

    def test_relative_anchor_does_not_repeat_its_path(self):
        child = {"$id": "child/tree", "$dynamicAnchor": "node", "$ref": "#/$defs/rule",
                 "$defs": {"rule": {"required": ["n"]}}}
        for root in ({}, {"$id": "rel/root"}, {"$id": "https://example.invalid/v1/root"}):
            for ref in ("$ref", "$dynamicRef"):
                with self.subTest(root=root, ref=ref):
                    doc = {"$schema": CURRENT, **root, "$defs": {"child": child},
                           ref: "child/tree#node"}
                    self.check(doc, {"n": 1}, {})

    def test_rebound_child_uses_the_callers_own_pointers(self):
        tree = {"$id": "sub/tree", "$dynamicAnchor": "node",
                "properties": {"child": {"$dynamicRef": "#node"}},
                "$defs": {"rule": {}}}
        for root in ({}, {"$id": "rel/root"}, {"$id": "https://example.invalid/v1/root"}):
            with self.subTest(root=root):
                doc = {"$schema": CURRENT, **root, "$dynamicAnchor": "node", "$ref": "sub/tree",
                       "allOf": [{"$ref": "#/$defs/rule"}],
                       "$defs": {"tree": tree, "rule": {"required": ["n"]}}}
                self.check(doc, {"n": 1, "child": {"n": 2}}, {"n": 1, "child": {}})
