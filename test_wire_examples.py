"""Generated lookups bind exact IDs and clocks consume the complete JSON string."""
from contextlib import redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jsonschema import Draft7Validator, Draft201909Validator, Draft202012Validator

from automation import generated, verify_native
from test_generated import tool
from test_persistence import tools


def lookups(number):
    writer, _ = tools()
    lookup = tool({"record_id": {"type": "integer"}})
    stream = io.StringIO()
    observed = []

    def messages():
        yield '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}'
        yield json.dumps({"jsonrpc": "2.0", "id": 2, "result": {"tools": [lookup, writer]}})
        for seq in range(3, 8):
            request = json.loads(stream.getvalue().splitlines()[-1])
            params = request["params"]
            if params["name"] == "put":
                data = {"id": "NUMBER"}
            elif params["name"] == "lookup":
                observed.append(params["arguments"]["record_id"])
                data = {}
            else:
                yield json.dumps({"jsonrpc": "2.0", "id": seq, "error": {"code": -32602, "message": "Unknown tool"}})
                return
            answer = {"result": {"content": [], "structuredContent": data}, "id": seq, "jsonrpc": "2.0"}
            yield json.dumps(answer).replace('"NUMBER"', number)

    with redirect_stdout(io.StringIO()):
        verify_native.session(SimpleNamespace(stdin=stream, stdout=messages()), "v", "generated")
    return observed


class WireExamples(unittest.TestCase):
    def test_integral_ids_are_bound_without_rounding(self):
        for value, expected in (("9007199254740993.0", 9007199254740993), ("100", 100),
                                ("1e2", 100), ("-0.00", 0), ("-7.00", -7)):
            with self.subTest(value=value):
                bound = lookups(value)
                self.assertEqual(bound, [expected])
                self.assertIs(type(bound[0]), int)

    def test_non_integer_or_huge_ids_never_round_into_a_lookup(self):
        for number in ("9007199254740993.01", "1e50000", "true"):
            with self.subTest(number=number):
                for value in lookups(number):
                    self.assertIs(type(value), int)
                    self.assertIn(value, (1, 2))

    def test_no_trailing_newline_in_input_or_output(self):
        for cls in (Draft7Validator, Draft201909Validator, Draft202012Validator):
            checker = cls.FORMAT_CHECKER.checkers
            before = checker.copy()
            for extra in (False, True):
                with self.subTest(dialect=cls.__name__, extra=extra), patch.dict(checker):
                    if extra:
                        # Model an optional checker which accepts a trailing newline.
                        checker["time"] = (lambda v: not isinstance(v, str) or v.rstrip("\n").endswith("Z"), ())
                    else:
                        checker.pop("time", None)
                    t = tool({"at": {"type": "string", "format": "time", "default": "01:02:03Z\n"}})
                    t["inputSchema"]["$schema"] = cls.META_SCHEMA["$schema"]
                    t["outputSchema"] = t["inputSchema"]
                    self.assertEqual(generated.cases(t)[0], [])
                    with self.assertRaisesRegex(ValueError, "outputSchema"):
                        generated.check_result(t, {"content": [], "structuredContent": {"at": "01:02:03Z\n"}})
                    generated.check_result(t, {"content": [], "structuredContent": {"at": "01:02:03Z"}})
            self.assertEqual(before, checker)
