"""Deduplicate bounded inputs by JSON value, including nested booleans."""
from contextlib import redirect_stdout
import io
import json
import unittest

from automation import generated
from test_generated import tool


class ExampleLiterals(unittest.TestCase):
    def test_booleans_and_numbers_both_reach_the_wire(self):
        for values in ([True, 1], [0, False], [[False], [0]], [{"v": 1}, {"v": True}]):
            calls = []

            def invoke(name, arguments):
                calls.append(json.dumps(arguments))
                return {"content": [{"type": "text", "text": "ok"}]}

            with self.subTest(values=values), redirect_stdout(io.StringIO()):
                spec = tool({"value": {"enum": values}})
                generated.check_schemas([spec])
                self.assertEqual(generated.exercise([spec], invoke), (1, 2))
                self.assertEqual(calls, [json.dumps({"value": v}) for v in values])

    def test_equivalent_examples_still_collapse_to_one_call(self):
        for values in ([1, 1.0], [{"a": 1, "b": False}, {"b": False, "a": 1}]):
            with self.subTest(values=values):
                self.assertEqual(len(generated.cases(tool({"v": {"examples": values}}))[0]), 1)
