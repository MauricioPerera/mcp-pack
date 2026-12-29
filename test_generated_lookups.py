"""A generated read uses the writer's ID regardless of catalogue order."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
import unittest

from automation import generated
from test_record_identity import lookup_tools


class GeneratedLookups(unittest.TestCase):
    def calls(self, returned, keys=("recordId",), *, first=True):
        writer, reader, lookup = lookup_tools()
        lookup["inputSchema"] = {"type": "object", "required": list(keys),
                                 "properties": {k: {"type": "integer"} for k in keys}}
        tools = [lookup, reader, writer] if first else [reader, writer, lookup]
        calls = []

        def invoke(name, args):
            calls.append((name, args))
            return {"content": [], "structuredContent": returned if name == "put" else {}}

        with redirect_stdout(io.StringIO()):
            covered, count = generated.exercise(tools, invoke)
        self.assertEqual((covered, count), (3, len(calls)))
        self.assertEqual([name for name, _ in calls[:2]], ["list", "put"])
        self.assertTrue(all(name == "get" for name, _ in calls[2:]))
        return [args for _, args in calls[2:]]

    def test_exact_key_and_generic_id_are_bound_after_writing(self):
        for key in ("id", "record_id", "recordId"):
            for first in (True, False):
                for result in ({"id": 37}, {key: 37}, {"id": 42, key: 37}):
                    with self.subTest(key=key, first=first, result=result):
                        self.assertEqual(self.calls(result, (key,), first=first), [{key: 37}])

    def test_integer_spelling_does_not_lose_precision(self):
        calls = self.calls({"id": Decimal("9007199254740993.0")})
        self.assertEqual(calls, [{"recordId": 9007199254740993}])
        self.assertIs(type(calls[0]["recordId"]), int)

    def test_ambiguous_or_invalid_ids_are_not_invented_bindings(self):
        for value in (True, "37", Decimal("37.1")):
            with self.subTest(value=value):
                for args in self.calls({"id": value}):
                    self.assertIs(type(args["recordId"]), int)
                    self.assertIn(args["recordId"], (1, 2))
        for args in self.calls({"id": 37}, ("sourceId", "targetId")):
            self.assertNotIn(37, args.values())
