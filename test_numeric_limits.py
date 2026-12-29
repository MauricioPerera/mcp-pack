"""Extreme decimal exponents must not turn a valid catalog into a late failure."""
from contextlib import redirect_stdout
import io
import unittest

from jsonschema import SchemaError

from automation import generated
from automation.tool_schemas import schema_json
from test_generated_numbers import exercise


class NumericLimits(unittest.TestCase):
    def test_equivalent_large_counts(self):
        for count in ("1e4096", "1" + "0" * 4096, "1e5000"):
            for kind, keyword, expected in (("object", "maxProperties", {}),
                                            ("string", "maxLength", "sample"),
                                            ("array", "maxItems", ["sample"])):
                with self.subTest(count=count[:10], keyword=keyword):
                    rule = '{"type":"%s","%s":%s}' % (kind, keyword, count)
                    self.assertEqual(exercise(rule)[0], [expected])

    def test_minimums_are_not_weakened_and_samples_are_bounded(self):
        for rule in ('{"type":"array","minItems":1e5000}',
                     '{"type":"object","minProperties":1e4096}',
                     '{"const":1e50000000}', '{"const":1e-50000000}'):
            with self.subTest(rule=rule):
                args, log = exercise(rule)
                self.assertEqual(args, [])
                self.assertIn("SKIP", log)
                self.assertIn("unknown tool rejected", log)

    def test_invalid_constraints_still_fail_even_without_calls(self):
        for rule in ('{"minItems":-1e5000}', '{"maxProperties":1e-4097}',
                     '{"multipleOf":-1e-5000}', '{"multipleOf":0}'):
            with self.subTest(rule=rule), self.assertRaisesRegex(ValueError, "inputSchema"):
                exercise(rule, hints=False)

    def test_exact_outputs_beyond_sampling_budget(self):
        for rule, good, bad in (
                ('{"maximum":1e5000}', "1", "2e5000"),
                ('{"minimum":-1e5000}', "-1", "-2e5000"),
                ('{"multipleOf":1e-4097}', "1", "1e-4098"),
                ('{"multipleOf":3e-5000}', "6", "1"),
                ('{"multipleOf":2.5e5000}', "5e5000", "1e5000"),
                ('{"type":"integer","const":1e5000}', "10e4999", "1e4999"),
                ('{"const":1e-5000}', "10e-5001", "0")):
            with self.subTest(rule=rule):
                args, log = exercise('{"const":1}', rule, good)
                self.assertEqual(args, [1])
                self.assertIn("unknown tool rejected", log)
                with self.assertRaisesRegex(ValueError, "outputSchema"):
                    exercise('{"const":1}', rule, bad)

    def test_output_schema_is_checked_before_invoking(self):
        tool = {"name": "store", "annotations": {"destructiveHint": False, "openWorldHint": False},
                "inputSchema": {"type": "object"}, "outputSchema": schema_json('{"multipleOf":0}')}
        called = []

        def invoke(name, args):
            called.append(name)
            return {"content": [], "structuredContent": {}}

        with redirect_stdout(io.StringIO()), self.assertRaises((SchemaError, ValueError)):
            generated.exercise([tool], invoke)
        self.assertEqual(called, [])
