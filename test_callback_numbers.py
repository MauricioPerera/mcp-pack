"""An exact catalog and an exact result must reach every verified probe."""
from decimal import Decimal
import sys
import unittest

from automation.verify_native import session
from test_publication_frames import PROFILES
from test_review7 import sent, server


class CallbackNumbers(unittest.TestCase):
    def invoke(self, profile, value, rule="maximum"):
        tool = {"name": "test", "inputSchema": {"properties": {"n": {rule: "VALUE"}}},
                "outputSchema": {"properties": {"n": {"const": "VALUE"}}}}
        answer = {"content": [], "structuredContent": {"n": "VALUE"}}
        peer = server({"tools": [], "nextCursor": "next"}, {"tools": [tool]}, answer)
        peer.stdout = (line.replace('"VALUE"', value) for line in peer.stdout)
        seen = []

        def read(invoke, tools, resources):
            seen.append(tools[0]["inputSchema"]["properties"]["n"][rule])
            seen.append(invoke("test", {})["structuredContent"]["n"])

        session(peer, "v", profile, probe=read)
        self.assertEqual(sent(peer, "tools/list"), [{}, {"cursor": "next"}])
        self.assertEqual(sent(peer, "tools/call"), [{"name": "test", "arguments": {}}])
        return seen

    def test_each_verified_callback_preserves_counts_and_fractions(self):
        before = sys.get_int_max_str_digits()
        for profile in PROFILES:
            for rule, literal in (("maxItems", "1" + "0" * 5000), ("maxItems", "1e5000"),
                                  ("maximum", "0.10000000000000001"), ("maximum", "1e-500")):
                with self.subTest(profile=profile, rule=rule, length=len(literal)):
                    seen = self.invoke(profile, literal, rule)
                    self.assertEqual(seen, [Decimal(literal)] * 2)
                    self.assertTrue(all(isinstance(n, Decimal) for n in seen))
        self.assertEqual(sys.get_int_max_str_digits(), before)

    def test_generic_callbacks_still_receive_native_json(self):
        self.assertEqual([type(n) for n in self.invoke("generic", "0.1")], [float, float])
