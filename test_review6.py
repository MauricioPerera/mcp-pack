"""Check native catalog validation at the point each page is received."""
import io
import json
from types import SimpleNamespace
import unittest

from automation import verify_native

PROTOCOL = "2025-11-25"
HELLO = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}}
DEMO = {"name": "demo", "inputSchema": {}}


def server(*pages):
    lines = (json.dumps(dict(jsonrpc="2.0", id=i, result=result))
             for i, result in enumerate([HELLO, *pages], 1))
    return SimpleNamespace(stdin=io.StringIO(), stdout=lines)


def requests(proc):
    return [message["params"] for line in proc.stdin.getvalue().splitlines()
            if (message := json.loads(line))["method"] == "tools/list"]


class NativePageReview(unittest.TestCase):
    def test_null_without_another_reply(self):
        proc = server({"tools": [None], "nextCursor": "next"})
        with self.assertRaisesRegex(ValueError, "Invalid tool definition"):
            verify_native.session(proc, PROTOCOL)
        self.assertEqual(requests(proc), [{}])

    def test_malformed_tool_stops_pagination(self):
        for tool in (None, False, 3, "demo", [], {}, DEMO,
                     {"name": "bad", "inputSchema": []},
                     {"name": "bad", "inputSchema": {}, "outputSchema": None},
                     {"name": "bad", "inputSchema": {"type": "string"}}):
            with self.subTest(tool=tool):
                proc = server({"tools": [DEMO, tool], "nextCursor": "next"}, {"tools": []})
                with self.assertRaises(ValueError):
                    verify_native.session(proc, PROTOCOL)
                self.assertEqual(requests(proc), [{}])

    def test_duplicate_on_later_page_stops_before_following_cursor(self):
        proc = server({"tools": [DEMO], "nextCursor": "a"},
                      {"tools": [DEMO], "nextCursor": "b"}, {"tools": []})
        with self.assertRaisesRegex(ValueError, "duplicate tool name"):
            verify_native.session(proc, PROTOCOL)
        self.assertEqual(requests(proc), [{}, {"cursor": "a"}])

    def test_all_empty_pages_still_rejected(self):
        proc = server({"tools": [], "nextCursor": "a"}, {"tools": []})
        with self.assertRaisesRegex(ValueError, "nonempty tool catalog"):
            verify_native.session(proc, PROTOCOL)
        self.assertEqual(requests(proc), [{}, {"cursor": "a"}])

    def test_empty_middle_page_and_exact_signatures(self):
        final = {"name": "precise", "inputSchema": {"properties": {"x": {"const": 0.1}}}}
        proc = server({"tools": [DEMO], "nextCursor": "a"},
                      {"tools": [], "nextCursor": "b"}, {"tools": [final]})
        exact = "0.10000000000000000001"
        proc.stdout = (line.replace("0.1", exact) for line in proc.stdout)
        expected = verify_native.schemas(verify_native.schema_json(
            json.dumps([DEMO, final]).replace("0.1", exact)))
        seen = []
        actual = verify_native.session(proc, PROTOCOL, expected=expected,
                                       probe=lambda invoke, tools, resources: seen.extend(tools))
        self.assertEqual(actual, expected)
        self.assertEqual(requests(proc), [{}, {"cursor": "a"}, {"cursor": "b"}])
        self.assertEqual(seen, [DEMO, final])
        self.assertIsInstance(seen[1]["inputSchema"]["properties"]["x"]["const"], float)
