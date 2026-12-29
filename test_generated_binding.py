"""ID readers wait for the writer. Integer spelling does not change a catalog."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
import sys
import unittest

from automation import generated, verify_native
from automation.tool_schemas import schema_json
from test_generated import tool
from test_publication_numbers import catalog
from test_review7 import sent


class GeneratedBinding(unittest.TestCase):
    def test_lookup_order_and_id_precision(self):
        write = tool({}, name="write", annotations={"readOnlyHint": False,
                     "destructiveHint": False, "openWorldHint": False})
        for field in ("id", "record_id", "recordId"):
            reader = tool({field: {"type": "integer"}})
            for source in (field, "id"):
                for order in ([write, reader], [reader, write]):
                    calls = []

                    def invoke(name, args):
                        calls.append((name, args))
                        return {"content": [], "structuredContent": {source: Decimal("9007199254740993.0")}}

                    with self.subTest(field=field, source=source, first=order[0]["name"]):
                        with redirect_stdout(io.StringIO()):
                            self.assertEqual(generated.exercise(order, invoke), (2, 2))
                        self.assertEqual(calls, [("write", {}), ("lookup", {field: 9007199254740993})])
                        self.assertIs(type(calls[1][1][field]), int)

    def test_do_not_reorder_unrelated_reads_or_reuse_invalid_ids(self):
        read = tool({"valid": {"type": "string"}})
        write = tool({}, name="save", annotations={"readOnlyHint": False,
                     "destructiveHint": False, "openWorldHint": False})
        lookup = tool({"recordId": {"type": "integer", "maximum": 2}}, name="load")
        calls = []

        def invoke(name, args):
            calls.append((name, args))
            return {"content": [], "structuredContent": {"id": 99}}

        with redirect_stdout(io.StringIO()):
            generated.exercise([lookup, read, write], invoke)
        self.assertEqual([name for name, _ in calls[:2]], ["lookup", "save"])
        self.assertTrue(any(name == "load" for name, _ in calls))
        for name, args in calls:
            if name == "load":
                self.assertIn(args["recordId"], (1, 2))

    def test_long_positive_and_negative_numbers_agree_in_literals(self):
        limit = getattr(sys, "get_int_max_str_digits", lambda: None)
        before = limit()
        for sign in ("", "-"):
            for length in (4096, 4300, 4301, 5001):
                number = sign + "1" + "0" * (length - 1)
                with self.subTest(sign=sign, length=length):
                    parsed = schema_json('{"values":[' + number + ',true,17]}')["values"]
                    self.assertEqual(parsed, [Decimal(sign + "1e" + str(length - 1)), True, 17])
                    self.assertIs(type(parsed[2]), int)
        self.assertEqual(limit(), before)

    def test_large_catalog_counts_round_trip_before_cursor(self):
        expected = None
        for spelling in ("1e5000", "1" + "0" * 5000):
            proc = catalog("maxItems", spelling)
            actual = verify_native.session(proc, "v", profile="generated")
            if expected is None:
                expected = actual
            self.assertEqual(actual, expected)
            self.assertEqual(actual["demo"][0]["properties"]["nested"]["maxItems"], Decimal("1e5000"))
            self.assertEqual(sent(proc, "tools/list"), [{}, {"cursor": "next"}])
        proc = catalog("maxItems", "-1" + "0" * 5000)
        with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
            verify_native.session(proc, "v", profile="generated")
        self.assertEqual(sent(proc, "tools/list"), [{}])
        self.assertEqual(sent(proc, "tools/call"), [])
