"""Generated reads bind the returned record, never a surrounding request ID."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
import unittest

from automation import generated
from test_record_identity import lookup_tools


class NestedLookups(unittest.TestCase):
    def exercise(self, key, response, *, compound=False):
        writer, _, get = lookup_tools()
        if compound:
            writer["inputSchema"]["properties"]["data"] = {
                "type": "object", "required": ["id", "text"],
                "properties": {"id": {"const": 47}, "text": {"type": "string"}}}
        writer["outputSchema"] = {"type": "object"}
        get["inputSchema"] = {"type": "object", "required": [key],
                              "properties": {key: {"type": "integer"}}}
        names, queries = [], []

        def invoke(name, args):
            names.append(name)
            if name == "put":
                data = response(args)
            else:
                self.assertEqual(name, "get")
                queries.append(args[key])
                data = {}
            return {"content": [], "structuredContent": data}

        with redirect_stdout(io.StringIO()):
            generated.exercise([get, writer], invoke)
        self.assertEqual(names[0], "put")
        self.assertTrue(queries)
        return queries

    def test_exact_nested_key_beats_a_generic_envelope_id(self):
        for key in ("record_id", "recordId"):
            for outer in ({}, {"id": 47}):
                for array in (False, True):
                    def reply(args):
                        row = {**args, key: 101}
                        return {**outer, "record": [row] if array else row}

                    with self.subTest(key=key, outer=outer, array=array):
                        self.assertEqual(self.exercise(key, reply), [101])

    def test_id_only_receipt_and_nested_integer_preserve_wire_values(self):
        self.assertEqual(self.exercise("recordId", lambda a: {"record": {"recordId": 101}}), [101])
        reply = lambda a: {"rows": [{**a, "id": Decimal("9007199254740993.0")}]}
        actual = self.exercise("recordId", reply)
        self.assertEqual(actual, [9007199254740993])
        self.assertIs(type(actual[0]), int)

    def test_submitted_id_or_competing_rows_do_not_supply_a_binding(self):
        for reply in (lambda a: {"record": a},
                      lambda a: {"rows": [{**a, "recordId": 101}, {**a, "recordId": 102}]}):
            with self.subTest(reply=reply):
                for key in self.exercise("recordId", reply, compound=True):
                    self.assertIn(key, (1, 2))
