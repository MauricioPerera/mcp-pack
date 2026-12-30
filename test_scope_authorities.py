"""Check network-path references under the final local resource base."""
from copy import deepcopy
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


HTTPS = "https://example.invalid/root"
FILE = "file:///local/root"


def document(dialect, root, parent, *, indirect=True, ref="///ok"):
    item = {"$ref": ref}
    sibling = {"$id": "///ok", "properties": {"v": {"type": "string"}}}
    return {"$schema": dialect, "$id": root,
            "parent": {"$id": parent, "item": item, "definitions": {"ok": sibling}},
            "hop": {"$ref": "#/parent"},
            "allOf": [{"$ref": "#/parent/item"}, {"$ref": "#/hop" if indirect else "#/parent"}]}


class ScopeAuthorities(unittest.TestCase):
    def test_file_parent_can_be_discovered_after_the_relative_reference(self):
        for dialect, _ in DIALECTS:
            for indirect in (True, False):
                doc = document(dialect, HTTPS, FILE, indirect=indirect)
                for reverse in (False, True):
                    if reverse:
                        doc["allOf"].reverse()
                    original = deepcopy(doc)
                    for key, factory in (("inputSchema", generated.validator),
                                         ("outputSchema", generated.output_validator)):
                        with self.subTest(key=key, dialect=dialect, indirect=indirect, reverse=reverse):
                            requests = []
                            writer = tools()[0] if key == "outputSchema" else {"name": "excluded"}
                            page({**writer, key: doc}, requests)
                            writes = ["put"] if key == "outputSchema" else []
                            self.assertEqual(requests, ["first", "more", *writes, "mcp_pack_missing_tool"])
                            check = factory(doc, exact=True)
                            self.assertTrue(check.is_valid({"v": "ok"}))
                            self.assertFalse(check.is_valid({"v": 1}))
                            self.assertEqual(doc, original)

    def test_final_http_host_and_unconditional_syntax_errors_stop_page_one(self):
        for dialect, _ in DIALECTS:
            for root, parent, ref in ((FILE, HTTPS, "///ok"), (HTTPS, HTTPS + "/v1", "//:80/x"),
                                      (HTTPS, FILE, "https:///bad"), (HTTPS, FILE, "%ZZ")):
                doc = document(dialect, root, parent, ref=ref)
                # Check the reference itself, without an invalid sibling identifier.
                del doc["parent"]["definitions"]
                for key in ("inputSchema", "outputSchema"):
                    with self.subTest(dialect=dialect, key=key, ref=ref):
                        calls = []
                        with self.assertRaisesRegex(ValueError, "Invalid " + key):
                            page({**tools()[0], key: doc}, calls)
                        self.assertEqual(calls, ["first"])

    def test_invalid_relative_identifier_is_still_rejected_after_promotion(self):
        for dialect, _ in DIALECTS:
            doc = document(dialect, FILE, HTTPS, ref="#")
            for key in ("inputSchema", "outputSchema"):
                with self.subTest(dialect=dialect, key=key):
                    calls = []
                    with self.assertRaisesRegex(ValueError, "Invalid " + key):
                        page({**tools()[0], key: doc}, calls)
                    self.assertEqual(calls, ["first"])
