"""The catalog keeps dormant vocabulary literal except at reference destinations."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation import generated, verify_native
from automation.tool_schemas import schemas, signature
from test_dependency_guards import CURRENT, DRAFT7, DRAFT2019
import test_review
from test_review7 import sent, server
from test_schema_views import tool


DRAFT4 = "http://json-schema.org/draft-04/schema#"
DRAFT6 = "http://json-schema.org/draft-06/schema#"


class InactiveVocabulary(unittest.TestCase):
    setUp = test_review.SchemaChecks.setUp
    verify = test_review.SchemaChecks.verify

    def compare(self, left, right, same):
        original = deepcopy((left, right))
        for key in ("inputSchema", "outputSchema"):
            saved, live = ([{**tool({}), key: doc}] for doc in (left, right))
            peer = server({"tools": live})
            with self.subTest(key=key), redirect_stdout(io.StringIO()):
                if same:
                    self.verify(saved, live)
                    verify_native.session(peer, "v", expected=schemas(saved))
                else:
                    with self.assertRaisesRegex(ValueError, "schemas differ"):
                        self.verify(saved, live)
                    with self.assertRaisesRegex(ValueError, "schemas differ"):
                        verify_native.session(peer, "v", expected=schemas(saved))
                self.assertEqual(sent(peer, "tools/call"), [])
        self.assertEqual((left, right), original)

    def test_only_the_referenced_array_member_has_schema_semantics(self):
        def doc(label, other, use):
            extension = [{"description": label}, {"description": other}]
            ref = {"$ref": "#/prefixItems/0"} if use else {}
            return {"$schema": DRAFT7, "prefixItems": extension, **ref}
        for use in (False, True):
            with self.subTest(use=use):
                self.compare(doc("a", "c", use), doc("b", "c", use), use)
                self.compare(doc("a", "c", use), doc("a", "d", use), False)

    def test_whole_extension_can_be_a_target_instead_of_a_schema_list(self):
        def doc(key, text, keys):
            return {"$schema": DRAFT7, "$ref": "#/" + key,
                    key: {"description": text, "required": keys}}
        for key in ("prefixItems", "other"):
            stable = doc(key, "a", ["x", "y"])
            with self.subTest(key=key):
                check = generated.output_validator(stable)
                self.assertTrue(check.is_valid({"x": 1, "y": 2}))
                self.assertFalse(check.is_valid({}))
                self.compare(stable, doc(key, "b", ["y", "x"]), True)
                self.compare(stable, doc(key, "b", ["z", "x"]), False)

    def test_inactive_keywords_do_not_change_shapes_or_sort_literal_lists(self):
        for dialect, keys in (
                (DRAFT4, ("contains", "propertyNames", "if", "then", "else")),
                (DRAFT6, ("if", "then", "else", "prefixItems")),
                (DRAFT7, ("$defs", "dependentSchemas", "dependentRequired", "contentSchema",
                          "unevaluatedProperties", "unevaluatedItems", "prefixItems")),
                (DRAFT2019, ("dependencies", "prefixItems")),
                (CURRENT, ("dependencies", "additionalItems"))):
            for key in keys:
                def doc(v):
                    return {"$schema": dialect, key: v}
                with self.subTest(dialect=dialect, keyword=key):
                    self.assertEqual(signature(doc("literal")), doc("literal"))
                    self.assertNotEqual(signature(doc({"description": "a"})),
                                        signature(doc({"description": "b"})))
                    self.assertNotEqual(signature(doc({"x": ["a", "b"]})),
                                        signature(doc({"x": ["b", "a"]})))

    def test_embedded_resource_overrides_the_outer_dialect(self):
        def doc(outer, inner, label):
            child = {"$schema": inner, "prefixItems": [{"description": label}]}
            return {"$schema": outer, "properties": {"x": child}}
        for outer, inner, same in ((DRAFT7, CURRENT, True), (CURRENT, DRAFT7, False)):
            with self.subTest(outer=outer):
                self.compare(doc(outer, inner, "a"), doc(outer, inner, "b"), same)

    def test_active_vocabulary_and_literal_uses_retain_their_rules(self):
        for dialect, value in ((CURRENT, {"prefixItems": {"description": "bad"}}),
                               (DRAFT7, {"dependencies": []}), (CURRENT, {"dependentRequired": {"a": [1]}})):
            with self.subTest(dialect=dialect, value=value), self.assertRaises(ValueError):
                signature({"$schema": dialect, **value})
        for key in ("const", "default", "examples", "enum"):
            def literal(label):
                return {"$schema": CURRENT, "$ref": "#/" + key + "/0", key: [{"description": label}]}
            with self.subTest(key=key):
                self.assertNotEqual(signature(literal("a")), signature(literal("b")))
