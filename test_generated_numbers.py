"""Check numeric fidelity on both sides of real generated JSON-RPC messages."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest

from automation import verify_native
from automation.tool_schemas import schema_json, schemas


def exercise(prop, output="{}", reply="0", *, hints=True):
    schema = '{"type":"object","required":["n"],"properties":{"n":%s}}'
    catalog = ('[{"name":"read","inputSchema":%s,"outputSchema":%s,"annotations":%s}]'
               % (schema % prop, schema % output, json.dumps({"readOnlyHint": True} if hints else {})))
    stream = io.StringIO()
    args = []

    def responses():
        yield '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}'
        yield '{"jsonrpc":"2.0","id":2,"result":{"tools":' + catalog + '}}'
        for seq in range(3, 6):
            msg = schema_json(stream.getvalue().splitlines()[-1])
            if msg["method"] != "tools/call" or msg["id"] != seq:
                raise AssertionError(msg)
            if msg["params"]["name"] == "mcp_pack_missing_tool":
                yield json.dumps({"jsonrpc": "2.0", "id": seq, "error": {"code": -32602, "message": "Unknown tool"}})
                return
            args.append(msg["params"]["arguments"]["n"])
            yield ('{"jsonrpc":"2.0","id":%d,"result":{"content":[],"structuredContent":{"n":%s}}}'
                   % (seq, reply))

    peer = SimpleNamespace(stdin=stream, stdout=responses())
    log = io.StringIO()
    expected = schemas(schema_json(catalog.replace("9007199254740993.0", "9007199254740993")))
    with redirect_stdout(log):
        verify_native.session(peer, "v", "generated", expected=expected)
    return args, log.getvalue()


class ExactCalls(unittest.TestCase):
    def test_const_preserved_both_ways(self):
        prop = '{"const":9007199254740993.0}'
        args, log = exercise(prop, prop, "9007199254740993")
        self.assertEqual(args, [9007199254740993])
        self.assertIn("1/1 tools", log)
        with self.assertRaisesRegex(ValueError, "outputSchema"):
            exercise(prop, prop, "9007199254740992")

    def test_wire_rounding_cannot_turn_a_mismatch_into_a_match(self):
        for rule, value in [('{"const":0.1}', '0.10000000000000000001'),
                            ('{"minimum":0.10000000000000000001}', '0.1'),
                            ('{"multipleOf":0.1}', '0.30000000000000000001')]:
            with self.subTest(rule=rule), self.assertRaisesRegex(ValueError, "outputSchema"):
                exercise('{"const":1}', rule, value)
        self.assertEqual(exercise('{"const":0.1}', '{"multipleOf":0.1}', "0.3")[0],
                         [schema_json("0.1")])

    def test_nested_constant_never_rounded(self):
        args, _ = exercise('{"const":[{"value":9007199254740993.0}]}')
        self.assertEqual(args, [[{"value": 9007199254740993}]])

    def test_inexact_candidate_not_sent(self):
        args, log = exercise('{"const":1.000000000000000000001}')
        self.assertEqual(args, [])
        self.assertIn("SKIP", log)
        self.assertIn("0/1 tools", log)


class NumericSampling(unittest.TestCase):
    def test_counts_do_not_depend_on_spelling(self):
        for prop in ('{"type":"array","minItems":2.0,"items":{"const":1}}',
                     '{"type":"string","minLength":2.0,"maxLength":2.0}'):
            with self.subTest(prop=prop):
                values, _ = exercise(prop)
                self.assertTrue(values)
                self.assertEqual(values, exercise(prop.replace("2.0", "2"))[0])
                self.assertEqual(len(values[0]), 2)

    def test_large_integral_count(self):
        for literal in ("1e309", "1" + "0" * 309):
            with self.subTest(literal=literal):
                args, _ = exercise('{"type":"object","maxProperties":' + literal + '}')
                self.assertEqual(args, [{}])

    def test_small_multiple_and_valid_exact_output(self):
        rule = '{"type":"number","multipleOf":1e-500}'
        args, log = exercise('{"type":"number","multipleOf":1e-500,"exclusiveMinimum":0,"maximum":2e-500}')
        self.assertEqual(args, [])
        self.assertIn("0/1 tools", log)
        self.assertIn("unknown tool rejected", log)
        self.assertEqual(exercise('{"const":1}', rule, "1")[0], [1])
        with self.assertRaisesRegex(ValueError, "outputSchema"):
            exercise('{"const":1}', rule, "1e-501")

    def test_no_unsafe_calls_for_exact_schema(self):
        self.assertEqual(exercise('{"const":9007199254740993.0}', hints=False)[0], [])
        with self.assertRaisesRegex(ValueError, "inputSchema"):
            exercise('{"minLength":2.000000000000000001}', hints=False)
