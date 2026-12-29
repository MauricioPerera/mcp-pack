"""The preflight must follow the effective path, independent of declaration order."""
from contextlib import redirect_stdout
import io
import unittest

from jsonschema import SchemaError

from automation import generated
from automation.persistence import Probe
from test_persistence import tools
from test_schema_resources import page


REF = {"$ref": "#"}
BASE = "https://example.invalid/root"


class ReferencePaths(unittest.TestCase):
    def stop(self, schema):
        writer, reader = tools()
        writer["outputSchema"] = schema
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
            page(writer, calls)
        self.assertEqual(calls, ["first"])
        calls.clear()

        def invoke(name, args):
            calls.append(name)
            return {"content": [], "structuredContent": {}}

        with redirect_stdout(io.StringIO()), self.assertRaises((ValueError, SchemaError)):
            Probe([writer, reader]).write(invoke)
        self.assertEqual(calls, [])

    def test_constant_guards_and_two_recursive_outcomes(self):
        for schema in ({"if": {}, "then": REF}, {"if": {"not": {}}, "else": REF},
                       {"anyOf": [{"not": {}}, REF]}, {"anyOf": [{"allOf": [False]}, REF]},
                       {"if": {"required": ["x"]}, "then": REF, "else": {"allOf": [REF]}}):
            with self.subTest(schema=schema):
                self.stop(schema)

    def test_inactive_outcomes_are_allowed(self):
        for schema in ({"if": {}, "else": REF}, {"if": {"not": {}}, "then": REF},
                       {"anyOf": [{"not": False}, REF]},
                       {"anyOf": [{"required": ["n"]}, REF]}):
            with self.subTest(schema=schema):
                self.assertTrue(generated.output_validator(schema).is_valid({"n": 1}))

    def test_dynamic_target_can_introduce_a_loop(self):
        leaf = {"$id": "leaf", "$dynamicRef": "#x", "$defs": {"rule": {"$dynamicAnchor": "x"}}}
        for base in ({}, {"$id": BASE}):
            with self.subTest(base=base):
                self.stop({**base, "$dynamicAnchor": "x", "$ref": "leaf", "$defs": {"leaf": leaf}})

    def test_dynamic_target_can_break_a_loop(self):
        leaf = {"$id": "leaf", "$dynamicAnchor": "x", "$dynamicRef": "#x"}
        caller = {"$dynamicAnchor": "x", "required": ["n"]}
        for base in ({}, {"$id": BASE}):
            doc = {**base, "$ref": "leaf", "$defs": {"leaf": leaf, "caller": caller}}
            with self.subTest(base=base):
                check = generated.output_validator(doc)
                self.assertTrue(check.is_valid({"n": 1}))
                self.assertFalse(check.is_valid({}))

    def test_explicit_overlapping_pointers_cannot_leak_anchors(self):
        inner = {"$id": "inner", "$defs": {"t": {"$anchor": "t", "required": ["n"]}}}
        parent = {"$ref": "#/custom/a"}
        nested = {"$ref": "#/custom/a/$defs/t"}
        for refs in ([parent, nested], [nested, parent]):
            doc = {"$id": BASE, "custom": {"a": inner}, "allOf": refs}
            with self.subTest(refs=refs):
                self.stop({**doc, "$ref": "#t"})
                check = generated.output_validator({**doc, "$ref": "inner#t"})
                self.assertTrue(check.is_valid({"n": 1}))
                self.assertFalse(check.is_valid({}))
