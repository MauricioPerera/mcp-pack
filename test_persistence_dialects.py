"""Regression checks for mixed dialects, persistent values and label inference."""
from contextlib import redirect_stdout
import io
import json
import unittest

from automation import generated, records
from automation.tool_schemas import schema_json
from test_generated_schema import publish
from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_probe_schemas import simulate


class PersistenceDialects(unittest.TestCase):
    def test_legacy_tuple_in_modern_input(self):
        inner = {"$schema": DRAFT7, "$id": "urn:test:pair", "type": "array",
                 "items": [{"const": "a"}, {"const": 2}], "minItems": 2, "additionalItems": False}
        self.assertEqual(publish(inner, dialect=CURRENT), [["a", 2]])

    def test_modern_limit_in_legacy_output_checked_before_writing(self):
        writer, _ = tools()
        inner = {"$schema": CURRENT, "$id": "urn:test:counts", "type": "array",
                 "contains": {"type": "integer"}, "minContains": -1}
        writer["outputSchema"] = {"$schema": DRAFT7, "type": "object",
                                  "properties": {"counts": inner}}
        calls = []

        def invoke(name, args):
            calls.append(name)
            return {"content": [], "structuredContent": {"counts": [2]}}

        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
            generated.check_schemas([writer])
            generated.exercise([writer], invoke)
        self.assertEqual(calls, [])
        inner["minContains"] = 2
        generated.check_schemas([writer])
        with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
            generated.check_result(writer, {"content": [], "structuredContent": {"counts": [1]}})
        generated.check_result(writer, {"content": [], "structuredContent": {"counts": [1, 2]}})

    def test_equivalent_record_numbers_across_sessions(self):
        probe = records.Records(tools())
        stores = {"original": [], "empty": []}

        def invoke(name, args):
            if name == "put":
                store.append(args["data"])
            return {"content": [], "structuredContent": {"items": store, "totals": [number]}}

        expanded = "1" + "0" * 4096
        with redirect_stdout(io.StringIO()):
            for (step, folder), text in zip(probe.sessions(), ("1e4096", expanded, "0", "10e4095"), strict=True):
                store, number = stores[folder], schema_json(text)
                step(invoke)
            self.assertEqual(len(probe.snapshots), 3)
            number = schema_json(expanded) + 1
            with self.assertRaisesRegex(ValueError, "content or relationships changed"):
                probe.reopen(invoke)

    def test_digest_is_exact_typed_and_compact(self):
        def digest(text):
            return records.fingerprint(schema_json(text))

        for left, right in (("-1e4096", "-1" + "0" * 4096), ("1e50000000", "10e49999999"),
                            ("-0.0", "0"), ("0.10", "1e-1")):
            with self.subTest(left=left):
                self.assertEqual(digest(left), digest(right))
        for left, right in (("1", "true"), ("0", "false"), ("1e4096", '"1e4096"'),
                            ("1e4096", "-1e4096"), ("0.1", "0.100000000000000001")):
            with self.subTest(left=left):
                self.assertNotEqual(digest(left), digest(right))

    def test_grouping_requires_a_matching_string_array_branch(self):
        strings = {"type": "array", "items": {"type": "string"}}
        short = {**strings, "maxItems": 1}
        pair = {**strings, "minItems": 2}
        for rule, grouped in (({"anyOf": [True, short]}, False),
                              ({"anyOf": [short, {}]}, False),
                              ({"oneOf": [short, pair]}, False),
                              ({"anyOf": [short, strings]}, True),
                              ({"oneOf": [False, strings]}, True),
                              ({"oneOf": [True, strings]}, False),
                              ({"anyOf": [strings, True]}, True)):
            with self.subTest(rule=rule):
                writer, reader = tools()
                writer["inputSchema"]["properties"]["tags"] = rule
                calls = []
                probe = simulate(json.dumps([writer, reader]), calls=calls)
                self.assertEqual(probe.mode, "shared-labels" if grouped else "unavailable")
                sent = [args.get("tags") for name, args in calls if name == "put"]
                self.assertEqual(sent, [probe.labels_for(i) for i in range(3)] if grouped else [None] * 3)
                self.assertEqual(len(probe.snapshots), 3)
