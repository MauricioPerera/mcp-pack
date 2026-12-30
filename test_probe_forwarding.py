"""A verified callback can safely reuse exact numbers from its catalog or a previous result."""
from decimal import Decimal
import unittest

from automation.tool_schemas import schema_json
from automation.verify_native import session
from test_publication_frames import PROFILES
from test_review7 import sent, server


class ProbeForwarding(unittest.TestCase):
    def run_probe(self, profile, token, *, from_reply=False, blocked=False, padding=0):
        tool = {"name": "demo", "inputSchema": {"properties": {"n": {"const": "VALUE"}}}}
        if blocked:
            tool["annotations"] = {"destructiveHint": True}
        result = {"content": [], "structuredContent": {"n": "VALUE"}}
        peer = server({"tools": [tool]}, result, result)
        peer.stdout = (line.replace('"VALUE"', token) for line in peer.stdout)

        def forward(invoke, catalog, resources):
            if from_reply:
                value = invoke("demo", {})["structuredContent"]["n"]
            else:
                value = catalog[0]["inputSchema"]["properties"]["n"]["const"]
            self.value = value
            args = {"group": [{"n": value}]} if from_reply else {"n": value}
            if padding:
                args["note"] = "x" * padding
            invoke("demo", args)
            self.assertIs(args["group"][0]["n"] if from_reply else args["n"], value)

        try:
            session(peer, "v", profile, probe=forward)
        finally:
            self.calls = sent(peer, "tools/call")
            self.frames = [schema_json(line) for line in peer.stdin.getvalue().splitlines()
                           if '"tools/call"' in line]

    def test_catalog_decimals_round_trip_in_all_verified_profiles(self):
        for profile in PROFILES:
            for token in ("0.125", "9007199254740993.0", "1e2", "-0.25"):
                with self.subTest(profile=profile, token=token):
                    self.run_probe(profile, token)
                    self.assertIsInstance(self.value, Decimal)
                    self.assertEqual(len(self.calls), 1)
                    self.assertEqual(self.frames[0]["params"]["arguments"], {"n": Decimal(token)})

    def test_an_exact_result_can_be_forwarded_inside_a_list(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                self.run_probe(profile, "0.125", from_reply=True)
                self.assertEqual([c["arguments"] for c in self.calls], [{}, {"group": [{"n": 0.125}]}])
                self.assertEqual([c["id"] for c in self.frames], [3, 4])

    def test_no_message_on_rounding_overflow_or_oversize(self):
        for token, pad in (("0.10000000000000001", 0), ("1e-500", 0), ("1e5000", 0), ("1", 4096)):
            with self.subTest(token=token, padding=pad):
                with self.assertRaises(ValueError):
                    self.run_probe("persistence", token, padding=pad)
                self.assertEqual(self.calls, [])

    def test_prohibited_effects_are_rejected_before_number_conversion(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                with self.assertRaisesRegex(ValueError, "effects"):
                    self.run_probe(profile, "1e-500", blocked=True)
                self.assertEqual(self.calls, [])

    def test_generic_and_integer_callback_types_are_unchanged(self):
        self.run_probe("generic", "0.125")
        self.assertIsInstance(self.value, float)
        self.assertEqual(self.calls, [{"name": "demo", "arguments": {"n": 0.125}}])
        self.run_probe("generated", "42")
        self.assertIs(type(self.value), int)
        self.assertEqual(self.calls, [{"name": "demo", "arguments": {"n": 42}}])
