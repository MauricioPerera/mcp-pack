"""Preflight follows the active dialect and respects short-circuit evaluation."""
import unittest

from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_schema_resources import page


class ReferenceGuards(unittest.TestCase):
    def check(self, schema, *, valid=False, entry="outputSchema"):
        writer, _ = tools()
        writer[entry] = {**writer.get(entry, {}), **schema}
        calls = []
        if valid:
            page(writer, calls)
            self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
        else:
            with self.assertRaisesRegex(ValueError, "Invalid " + entry):
                page(writer, calls)
            self.assertEqual(calls, ["first"])

    def test_later_branches_evaluated_on_the_same_instance(self):
        ref = {"$ref": "#"}
        for doc in ({"oneOf": [True, ref]}, {"oneOf": [{}, ref]},
                    {"anyOf": [False, False, ref]}, {"if": True, "then": ref},
                    {"if": False, "else": ref}, {"not": {"oneOf": [False, ref]}}):
            with self.subTest(doc=doc):
                self.check(doc)

    def test_short_circuit_and_literal_data(self):
        ref = {"$ref": "#"}
        for doc in ({"anyOf": [False, True, ref]}, {"anyOf": [{}, ref]},
                    {"if": True, "else": ref}, {"if": False, "then": ref},
                    {"default": {"$dynamicRef": "%incomplete"}}):
            with self.subTest(doc=doc):
                self.check(doc, valid=True)

    def test_active_input_uri_escapes(self):
        for key in ("$ref", "$dynamicRef"):
            for ref in ("urn:example:bad%", "#/$defs/%GG"):
                with self.subTest(key=key, ref=ref):
                    self.check({"$schema": CURRENT, key: ref}, entry="inputSchema")
        self.check({"$schema": DRAFT7, "$dynamicRef": "bad%"}, entry="inputSchema", valid=True)
