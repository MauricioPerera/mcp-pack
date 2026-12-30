"""Only verified responses from eligible tools may reach the reference callbacks."""
from contextlib import redirect_stdout
import io
import unittest
from unittest.mock import patch

from automation import verify_native as native
from test_publication_frames import HISTORY, PROFILES, TOOL
from test_review7 import sent, server


RESULT = {"content": [HISTORY]}
CHECK = {"type": "object", "required": ["ok"], "properties": {"ok": {"const": True}}}


class VerifiedCalls(unittest.TestCase):
    def run_case(self, profile, tool, reply, *, callback=False, direct=False, mutate=False):
        other = {"name": "ignored", "inputSchema": {}, "outputSchema": {"required": ["other"]}}
        peer = server({"tools": [other], "nextCursor": "more"}, {"tools": [tool]}, reply)
        self.calls, self.results = [], []

        def capture(invoke, found, resources):
            if mutate:
                found[-1].clear()
            self.results.append(invoke(tool["name"], {}))

        def time_case(call, legacy):
            self.results.append(call(tool["name"]))

        try:
            with patch.object(native.dot_cases, "time_cases", time_case), redirect_stdout(io.StringIO()):
                native.session(peer, "v", profile, restart=True,
                               expected=None if direct else native.schemas([other, tool]),
                               probe=capture if callback else None)
        finally:
            self.calls = sent(peer, "tools/call")

    def test_forbidden_or_malformed_effects_are_checked_before_sending(self):
        invalid = [{"openWorldHint": True}, {"destructiveHint": True}, None, []]
        for key in ("readOnlyHint", "openWorldHint", "destructiveHint", "idempotentHint"):
            invalid.extend({key: value} for value in (1, "false", None))
        for profile in ("node", "time", "legacy"):
            for effects in invalid:
                with self.subTest(profile=profile, effects=effects):
                    with self.assertRaises(ValueError):
                        self.run_case(profile, dict(TOOL, annotations=effects), RESULT)
                    self.assertEqual(self.calls, [])

    def test_historical_and_non_destructive_references_still_run(self):
        for overrides in ({}, {"annotations": {}}, {"annotations": {"readOnlyHint": True}},
                          {"annotations": {"destructiveHint": False, "openWorldHint": False}}):
            self.run_case("node", dict(TOOL, **overrides), RESULT)
            self.assertEqual(len(self.calls), 1)

    def test_declared_output_is_required_in_each_reference_profile(self):
        tool = dict(TOOL, outputSchema=CHECK)
        for profile in ("node", "time", "legacy"):
            for fields in ({}, {"structuredContent": {}}, {"structuredContent": {"ok": 1}}):
                with self.subTest(profile=profile, fields=fields):
                    with self.assertRaises(ValueError):
                        self.run_case(profile, tool, dict(RESULT, **fields))
                    self.assertEqual(self.results, [])
                    self.assertEqual(len(self.calls), 1)
            self.run_case(profile, tool, dict(RESULT, structuredContent={"ok": True}))
            self.assertEqual(len(self.calls), 1)

    def test_custom_callbacks_do_not_bypass_declared_outputs_or_explicit_effects(self):
        declared = dict(TOOL, outputSchema=CHECK)
        blocked = dict(TOOL, annotations={"readOnlyHint": True, "destructiveHint": 1})
        good = dict(RESULT, structuredContent={"ok": True})
        for profile in PROFILES:
            for t, reply, count in ((blocked, good, 0), (declared, RESULT, 1),
                                    (declared, dict(RESULT, structuredContent={"ok": False}), 1)):
                with self.subTest(profile=profile, count=count, reply=reply):
                    with self.assertRaises(ValueError):
                        self.run_case(profile, t, reply, callback=True)
                    self.assertEqual(len(self.calls), count)
                    self.assertEqual(self.results, [])
            self.run_case(profile, declared, good, callback=True)
            self.assertEqual(self.results, [good])

    def test_mutable_probe_catalog_does_not_rewrite_the_validated_tool(self):
        with self.assertRaises(ValueError):
            self.run_case("generated", dict(TOOL, outputSchema=CHECK), RESULT, callback=True, mutate=True)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.results, [])

    def test_uncatalogued_text_compatibility_still_checks_the_output(self):
        tool = dict(TOOL, outputSchema=CHECK)
        reply = {"content": [{"text": HISTORY["text"]}], "structuredContent": {"ok": True}}
        self.run_case("node", tool, reply, direct=True)
        with self.assertRaises(ValueError):
            self.run_case("node", tool, dict(reply, structuredContent={}), direct=True)
        with self.assertRaises(ValueError):
            self.run_case("node", tool, reply)
