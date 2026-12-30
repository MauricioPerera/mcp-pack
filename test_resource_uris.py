"""Check active URI syntax before fetching another page or running a writer."""
import unittest

from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


class ResourceURIs(unittest.TestCase):
    def test_bad_authority_or_unescaped_character_stops_the_first_page(self):
        for dialect, _ in DIALECTS:
            for name in ("$ref", "$id"):
                for uri in ("https://host.invalid:abc/key", "//[::1]:xyz/key", "https://host:80:90",
                            "https://host/key|bad", "https://host/extra#one#two", "bad\\path",
                            "http://bad@user@host/", "https://user:pwd@host:+80/", "1bad:scheme"):
                    writer = tools()[0]
                    writer["inputSchema"]["$schema"] = dialect
                    writer["inputSchema"]["properties"]["optional"] = {name: uri}
                    calls = []
                    with self.subTest(dialect=dialect, name=name, uri=uri):
                        with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                            page(writer, calls)
                        self.assertEqual(calls, ["first"])

    def test_valid_identifiers_and_inert_data_stay_usable(self):
        for uri in ("https://host.invalid:8443/key", "http://[::1]:8080/x", "urn:example:a",
                    "folder/part:two?next=a:b", "//user:pw@host.invalid:81/path%7Ckey"):
            writer = tools()[0]
            field = {"$id": uri, "const": {"$ref": "https://host.invalid:abc/key"}}
            writer["inputSchema"]["properties"]["optional"] = field
            calls = []
            with self.subTest(uri=uri):
                page(writer, calls)
                self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
