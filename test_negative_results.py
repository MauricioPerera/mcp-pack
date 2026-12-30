"""The deliberately missing tool must be rejected by a valid response."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest

from automation import verify_native
from test_mcp_results import PROTOCOL, TEXT
from test_persistence import tools


class NegativeResults(unittest.TestCase):
    def exchange(self, negative):
        frames = [{"result": {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}}},
                  {"result": {"tools": [tools()[0]]}}, {"result": {"content": [TEXT]}}, negative]
        stream = (json.dumps(dict(frame, jsonrpc="2.0", id=i)) for i, frame in enumerate(frames, 1))
        peer = SimpleNamespace(stdin=io.StringIO(), stdout=stream)
        with redirect_stdout(io.StringIO()) as log:
            verify_native.session(peer, PROTOCOL, "generated")
        self.assertIn("PASS unknown tool rejected", log.getvalue())

    def test_valid_mcp_and_protocol_errors(self):
        self.exchange({"result": {"isError": True, "content": [{"type": "text", "text": "missing"}]}})
        for code in (-32601, -32602):
            self.exchange({"error": {"code": code, "message": "Unknown tool"}})

    def test_error_flag_does_not_bypass_block_or_envelope_validation(self):
        for result in ({}, {"content": 42}, {"content": [None]}, {"content": [{"type": "other"}]},
                       {"content": [{"type": "text", "text": 5}]},
                       {"content": [{"type": "resource_link", "uri": "x"}]},
                       {"content": [TEXT], "structuredContent": []},
                       {"content": [TEXT], "isError": 1}, {"content": [TEXT], "isError": False}):
            with self.subTest(result=result), self.assertRaises(ValueError):
                self.exchange({"result": {"isError": True, **result}})

    def test_error_object_requires_expected_code_and_string_message(self):
        for error in ({"code": -32602}, {"code": -32601, "message": 42},
                      {"code": -32603, "message": "Internal error"}, {"message": "bad"}):
            with self.subTest(error=error), self.assertRaises(ValueError):
                self.exchange({"error": error})
        with self.assertRaises(ValueError):
            self.exchange({"error": {"code": -32602, "message": "absent"},
                           "result": {"isError": True, "content": [TEXT]}})
