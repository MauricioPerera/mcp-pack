"""Apply HTTP host checks after resolving active local URI references."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


class RelativeAuthorities(unittest.TestCase):
    def test_relative_http_authority_is_checked_before_the_second_page(self):
        for scheme in ("http", "HTTPS"):
            for uri in ("//:80/x", "///x", "//user@/x", "//"):
                for dialect, _ in DIALECTS:
                    doc = {"$schema": dialect, "$id": scheme + "://example.invalid/root",
                           "definitions": {"d": {"$id": uri}}, "properties": {"x": {"$ref": uri}}}
                    requests = []
                    with self.subTest(scheme=scheme, uri=uri, dialect=dialect):
                        with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                            page(dict(tools()[0], outputSchema=doc), requests)
                        self.assertEqual(requests, ["first"])

    def test_independent_identifier_and_optional_reference_use_the_effective_base(self):
        for keyword in ("$id", "$ref"):
            for indirect in (False, True):
                parent = {"$id": "https://example.invalid/root", "properties": {"x": {keyword: "//:80/x"}}}
                doc = {"$id": "file:///tmp/root", "properties": {"parent": parent}}
                if indirect:
                    doc["extension"] = doc["properties"].pop("parent")
                    doc["properties"]["parent"] = {"$ref": "#/extension"}
                calls = []
                with self.subTest(keyword=keyword, indirect=indirect):
                    with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                        page(dict(tools()[0], inputSchema=doc), calls)
                    self.assertEqual(calls, ["first"])

    def test_authorities_with_hosts_and_non_http_bases_keep_their_local_targets(self):
        for base, ref in (("https://example.invalid/root", "//ok.invalid:80/x"),
                          ("http://example.invalid/root", "//user@[::1]:90/x"),
                          ("file:///tmp/root", "///x"), ("custom://host/root", "//:80/x")):
            doc = {"$id": base, "$defs": {"d": {"$id": ref, "type": "string"}},
                   "properties": {"x": {"$ref": ref}}, "examples": [{"$id": "//:80/inert"}]}
            with self.subTest(base=base, ref=ref):
                check = generated.output_validator(doc)
                self.assertTrue(check.is_valid({"x": "ok"}))
                self.assertFalse(check.is_valid({"x": 3}))
                calls = []
                page(dict(tools()[0], outputSchema=doc), calls)
                self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
