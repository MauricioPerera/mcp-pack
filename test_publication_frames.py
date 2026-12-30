"""Publication must validate each frame before taking any further action."""
from contextlib import redirect_stdout
import io
import unittest

from automation import verify_native
from test_mcp_results import TEXT, exchange
from test_review7 import sent, server


TOOL = {"name": "sequentialthinking", "inputSchema": {"type": "object"}}
HISTORY = {"type": "text", "text": '{"thoughtHistoryLength":1}'}
PROFILES = ("generated", "persistence", "node", "time", "legacy")


class PublicationFrames(unittest.TestCase):
    def node(self, result):
        peer = server({"tools": [TOOL]}, result)
        with redirect_stdout(io.StringIO()):
            verify_native.session(peer, "v", "node", restart=True, expected=verify_native.schemas([TOOL]))
        return sent(peer, "tools/call")

    def test_reference_checks_whole_envelope_before_decoding_history(self):
        invalid = [
            {"content": [HISTORY], "structuredContent": []},
            {"content": [HISTORY, {"type": "resource_link", "uri": "item:1"}]},
            {"content": [HISTORY, {"type": "image", "mimeType": "image/png", "data": "!"}]},
            {"content": [HISTORY], "isError": 0},
        ]
        for result in invalid:
            with self.subTest(result=result), self.assertRaises(ValueError):
                self.node(result)

    def test_published_reference_needs_leading_text(self):
        image = dict(HISTORY, type="image", mimeType="image/png", data="YQ==")
        for blocks in ([], [image], [{"text": HISTORY["text"]}], [{"type": "text", "text": 0}]):
            with self.subTest(blocks=blocks), self.assertRaises(ValueError):
                self.node({"content": blocks, "structuredContent": {}})

    def test_valid_mixed_content_and_restart(self):
        link = {"type": "resource_link", "uri": "item:1", "name": "item"}
        calls = self.node({"content": [HISTORY, link], "structuredContent": {}})
        self.assertEqual([v["arguments"]["thought"] for v in calls], ["Registro F"])

    def test_schema_failure_stops_on_its_page_in_every_verified_profile(self):
        invalid = [{"inputSchema": {"multipleOf": 0}}, {"outputSchema": {"minProperties": -1}}]
        for profile in PROFILES:
            for i, fields in enumerate(invalid):
                first = [{"tools": [TOOL], "nextCursor": "b"}] if i else []
                bad = dict(TOOL, name="skipped", **fields)
                peer = server(*first, {"tools": [bad], "nextCursor": "end"}, {"tools": []})
                seen = []
                with self.subTest(profile=profile, fields=fields):
                    with self.assertRaises(ValueError):
                        verify_native.session(peer, "v", profile, probe=lambda *args: seen.append(args))
                    self.assertEqual(sent(peer, "tools/list"), [{}, {"cursor": "b"}][:i+1])
                    self.assertEqual(sent(peer, "tools/call"), [])
                    self.assertFalse(seen)

    def test_valid_pagination_reaches_the_probe_once(self):
        for profile in PROFILES:
            peer = server({"tools": [], "nextCursor": "b"}, {"tools": [TOOL]})
            seen = []
            with self.subTest(profile=profile):
                verify_native.session(peer, "v", profile, probe=lambda invoke, tools, res: seen.append(tools))
                self.assertEqual(seen, [[TOOL]])
                self.assertEqual(sent(peer, "tools/list"), [{}, {"cursor": "b"}])

    def test_verified_callbacks_cannot_bypass_content_checks(self):
        for profile in PROFILES:
            bad = {"content": [HISTORY], "structuredContent": "bad"}
            peer = server({"tools": [TOOL]}, bad)
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                verify_native.session(peer, "v", profile,
                                      probe=lambda invoke, tools, res: invoke(TOOL["name"], {}))

    def test_reject_method_response_mixtures_before_replying(self):
        error = {"code": -32602, "message": "bad"}
        for method in ({"method": "ping", "id": 2}, {"method": "notifications/progress"}):
            for fields in ({"result": {}}, {"error": error}, {"error": error, "result": None}):
                self.reject(dict(method, **fields))

    def test_method_must_be_a_string_even_for_notifications(self):
        for value in (None, 123, True, [], {}):
            self.reject({"method": value})

    def reject(self, frame):
        calls = []
        with self.subTest(frame=frame):
            with self.assertRaises(ValueError):
                exchange({"content": [TEXT]}, messages=[frame], calls=calls)
            self.assertEqual([msg.get("method") for msg in calls],
                             ["initialize", "notifications/initialized", "tools/list"])

    def test_valid_method_frames_are_not_interpreted_as_responses(self):
        messages = [{"method": "notifications/progress", "params": {"result": "progress"}},
                    {"id": "p", "method": "ping", "params": {}}]
        calls = []
        exchange({"content": [TEXT]}, messages=messages, calls=calls)
        self.assertEqual([v for v in calls if "result" in v], [{"jsonrpc": "2.0", "id": "p", "result": {}}])
