"""Publication must validate the numbers on the wire, before float rounding."""
import unittest

from automation import verify_native
from test_review7 import sent, server


def catalog(key, literal):
    tool = {"name": "demo", "inputSchema": {"properties": {"nested": {key: "NUMBER"}}}}
    proc = server({"tools": [tool], "nextCursor": "next"}, {"tools": []})
    proc.stdout = (line.replace('"NUMBER"', literal) for line in proc.stdout)
    return proc


class PublicationNumbers(unittest.TestCase):
    def test_fraction_rounded_to_an_integer_is_invalid(self):
        for literal in ("1.000000000000000000000001", "-1e-500", "9007199254740992.1"):
            with self.subTest(literal=literal):
                proc = catalog("minProperties", literal)
                with self.assertRaisesRegex(ValueError, "inputSchema"):
                    verify_native.session(proc, "v", profile="generated")
                self.assertEqual(sent(proc, "tools/list"), [{}])
                self.assertEqual(sent(proc, "tools/call"), [])

    def test_valid_decimal_constraints(self):
        for key, value in (("minProperties", "1.0"), ("maxItems", "1e2"),
                           ("minLength", "9007199254740993.0"), ("multipleOf", "1e-500")):
            with self.subTest(key=key, value=value):
                proc = catalog(key, value)
                signature = verify_native.session(proc, "v", profile="generated")
                self.assertEqual(signature["demo"][0]["properties"]["nested"][key],
                                 verify_native.schema_json(value))
                self.assertEqual(sent(proc, "tools/list"), [{}, {"cursor": "next"}])
                self.assertEqual(sent(proc, "tools/call"),
                                 [{"name": "mcp_pack_missing_tool", "arguments": {}}])
