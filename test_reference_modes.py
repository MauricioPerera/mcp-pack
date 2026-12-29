"""Short-circuit checks and exhaustive error collection use different paths."""
from contextlib import redirect_stdout
import io
import unittest

from jsonschema import SchemaError

from automation import generated
from automation.persistence import Probe
from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_schema_resources import page


REF = {"$ref": "#"}
HAS_X = {"required": ["x"]}


class ReferenceModes(unittest.TestCase):
    def stop(self, doc):
        writer, reader = tools()
        writer["outputSchema"] = doc
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
            page(writer, calls)
        self.assertEqual(calls, ["first"])
        calls.clear()

        def invoke(name, args):
            calls.append(name)
            return {"content": [], "structuredContent": {}}

        with redirect_stdout(io.StringIO()):
            for mode in ("generated", "probe"):
                with self.assertRaises((SchemaError, ValueError)):
                    if mode == "generated":
                        generated.exercise([writer], invoke)
                    else:
                        Probe([writer, reader]).write(invoke)
                self.assertEqual(calls, [])

    def test_alternatives_can_exhaust_errors(self):
        for keyword in ("anyOf", "oneOf"):
            for branch in ({"allOf": [False, REF]}, {"not": {}, "$ref": "#"},
                           {"if": True, "then": {"allOf": [False, REF]}}):
                with self.subTest(keyword=keyword, branch=branch):
                    self.stop({keyword: [branch, True]})

    def test_exhaustion_and_first_error_use_separate_cache_entries(self):
        branch = {"allOf": [False, REF]}
        use = {"$ref": "#/$defs/branch"}
        doc = {"$defs": {"branch": branch}, "not": use, "anyOf": [use, True]}
        self.stop(doc)
        for rule in ({"not": branch}, {"oneOf": [True, branch]}, {"anyOf": [True, branch]}):
            self.assertTrue(generated.output_validator(rule).is_valid({}))

    def test_self_requirements_are_tautologies(self):
        for dialect, key, rule in ((CURRENT, "dependentRequired", ["x"]),
                                   (DRAFT7, "dependencies", ["x"]),
                                   (DRAFT7, "dependencies", HAS_X),
                                   (CURRENT, "dependentSchemas", HAS_X)):
            with self.subTest(key=key, rule=rule):
                condition = {key: {"x": rule}}
                self.stop({"$schema": dialect, "if": condition, "then": REF})
                check = generated.output_validator({"$schema": dialect, "if": condition, "else": REF})
                for data in ({}, {"x": 1}):
                    self.assertTrue(check.is_valid(data))

    def test_complementary_guards_short_circuit(self):
        for left, right in ((HAS_X, {"not": HAS_X}), ({"not": HAS_X}, HAS_X)):
            for rule in ({"if": {"allOf": [left, right, REF]}, "else": True},
                         {"anyOf": [left, right, REF]}):
                with self.subTest(rule=rule):
                    check = generated.output_validator(rule)
                    for data in ({}, {"x": 1}):
                        self.assertTrue(check.is_valid(data))

    def test_property_name_is_a_string_and_field_values_are_unknown(self):
        for guard in ({"propertyNames": {"type": "string"}},
                      {"properties": {"x": {"not": False}}},
                      {"dependentSchemas": {"x": {"type": "object"}}}):
            self.stop({"if": guard, "then": REF})
        rule = {"propertyNames": {"items": {"$ref": "#/propertyNames/items"}}}
        self.assertTrue(generated.output_validator(rule).is_valid({"x": 1}))
        self.assertTrue(generated.output_validator({"if": HAS_X, "then": REF}).is_valid({}))
