"""Validate the result envelope before counting any generated tool coverage."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest

from automation import generated, verify_native
from test_persistence import tools


PROTOCOL = "2025-11-25"
TEXT = {"type": "text", "text": "stored"}


def exchange(result, *, hello_id=1, messages=(), calls=None):
    tool = tools()[0]
    lines = [{"id": hello_id, "result": {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}}},
             *messages, {"id": 2, "result": {"tools": [tool]}}, {"id": 3, "result": result},
             {"id": 4, "error": {"code": -32602, "message": "unknown tool"}}]
    server = SimpleNamespace(stdin=io.StringIO(),
                             stdout=iter(json.dumps(dict(v, jsonrpc="2.0")) for v in lines))
    try:
        with redirect_stdout(io.StringIO()):
            verify_native.session(server, PROTOCOL, "generated")
    finally:
        if calls is not None:
            calls.extend(json.loads(line) for line in server.stdin.getvalue().splitlines())


class MCPResults(unittest.TestCase):
    def test_non_object_structured_content_with_or_without_schema(self):
        for value in (None, [], 17, True, False, "wrong"):
            reply = {"content": [TEXT], "structuredContent": value}
            for tool in ({}, {"outputSchema": {"type": "object"}}):
                with self.subTest(value=value, tool=tool), self.assertRaises(ValueError):
                    generated.check_result(tool, reply)
            with self.subTest(value=value), self.assertRaises(ValueError):
                exchange(reply)

    def test_non_object_replies_and_unrecognized_or_incomplete_blocks(self):
        for result in (None, [], 1, "ok"):
            with self.subTest(result=result), self.assertRaises(ValueError):
                generated.check_result({}, result)
        for block in (None, [], {}, {"type": "unknown"}, {"type": "text", "text": 7},
                      {"type": "image"}, {"type": "audio", "data": "AQ=="},
                      {"type": "image", "data": True, "mimeType": "image/png"},
                      {"type": "audio", "data": "%%", "mimeType": "audio/wav"},
                      {"type": "resource_link", "name": "x"},
                      {"type": "resource_link", "uri": "item:1"},
                      {"type": "resource_link", "name": "x", "uri": []},
                      {"type": "resource", "resource": {"text": "missing URI"}},
                      {"type": "resource", "resource": {"uri": "item:1", "blob": 42}},
                      {"type": "resource", "resource": {"uri": "item:1"}}):
            result = {"content": [TEXT, block], "structuredContent": {"ok": True}}
            with self.subTest(block=block), self.assertRaises(ValueError):
                exchange(result)

    def test_all_five_kinds_and_embedded_blobs(self):
        blocks = [TEXT, {"type": "image", "data": "AQ==", "mimeType": "image/png"},
                  {"type": "audio", "data": "Ag==", "mimeType": "audio/wav"},
                  {"type": "resource_link", "name": "saved", "uri": "item:1"},
                  {"type": "resource", "resource": {"uri": "item:2", "text": ""}},
                  {"type": "resource", "resource": {"uri": "item:3", "blob": "Aw=="}}]
        exchange({"content": blocks})
        exchange({"content": [], "structuredContent": {}})
        generated.check_result({"outputSchema": {"type": "object"}},
                               {"content": blocks, "structuredContent": {"ok": True}})
