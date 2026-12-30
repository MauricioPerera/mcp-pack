"""Authority validation applies to active URI references, without network access."""
import unittest

from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


class UriAuthorities(unittest.TestCase):
    def check(self, uri, valid):
        for dialect, _ in DIALECTS:
            for keyword in ("$id", "$ref"):
                writer = tools()[0]
                rule = {keyword: uri, "examples": [{"$ref": "https:///inert"}]}
                writer["inputSchema"]["$schema"] = dialect
                writer["inputSchema"]["properties"]["optional"] = rule
                calls = []
                with self.subTest(dialect=dialect, keyword=keyword, uri=uri):
                    if valid:
                        page(writer, calls)
                        self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
                    else:
                        with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                            page(writer, calls)
                        self.assertEqual(calls, ["first"])

    def test_http_schemes_need_a_host(self):
        for uri in ("https:///path", "http:/path", "https://:80/x", "HTTP://user@/a", "hTtPs:relative"):
            self.check(uri, False)

    def test_ipvfuture_address_is_not_a_registered_name(self):
        for uri in ("//[v1.a%20b]/", "//[v1.]/", "https://[vX.host]/a", "//[::1]other:80/x"):
            self.check(uri, False)

    def test_relative_paths_and_legal_hosts(self):
        for uri in ("//[V1.ab]/a", "https://[vA.f:1!]/a", "https://[::1]:443/a", "file:///tmp/a",
                    "urn:example:opaque", "folder/a:b", "//host.invalid:443/a%20b"):
            self.check(uri, True)
