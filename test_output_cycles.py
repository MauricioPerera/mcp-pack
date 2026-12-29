"""Stop non-progressing output references before an eligible writer is called."""
from contextlib import redirect_stdout
import io
import unittest

from jsonschema import SchemaError

from automation import generated
from automation.persistence import Probe
from test_numeric_dialects import DRAFT7, CURRENT
from test_persistence import tools
from test_schema_resources import page


class OutputCycles(unittest.TestCase):
    def reject(self, output):
        writer, reader = tools()
        writer["outputSchema"] = output
        requests = []
        with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
            page(writer, requests)
        self.assertEqual(requests, ["first"])
        for mode in ("generated", "probe"):
            calls = []

            def invoke(name, args):
                calls.append(name)
                return {"content": [], "structuredContent": {}}

            with self.subTest(mode=mode), redirect_stdout(io.StringIO()):
                with self.assertRaises((ValueError, SchemaError)):
                    if mode == "probe":
                        Probe([writer, reader]).write(invoke)
                    else:
                        generated.exercise([writer], invoke)
                self.assertEqual(calls, [])

    def test_same_instance_cycles_across_applicators(self):
        ref = {"$ref": "#"}
        for dialect in (CURRENT, DRAFT7):
            for rule in ({"allOf": [ref]}, {"allOf": [{}, {"allOf": [ref]}]},
                         {"not": ref}, {"if": ref, "then": {}},
                         {"$ref": "#/definitions/t", "definitions": {"t": {"allOf": [ref]}}},
                         {"properties": {"optional": {"allOf": [{"$ref": "#/properties/optional"}]}}}):
                with self.subTest(dialect=dialect, rule=rule):
                    self.reject({"$schema": dialect, **rule})

    def test_dynamic_starting_point_is_checked_in_2020_only(self):
        for value in ("#absent", "#/$defs/missing", "urn:example:absent",
                      "#/title", "#", "#/$defs/a/oneOf/01"):
            with self.subTest(value=value):
                self.reject({"$schema": CURRENT, "$dynamicRef": value, "title": "literal",
                             "$defs": {"a": {"oneOf": [False, True]}}})
        for dialect in (DRAFT7, "https://json-schema.org/draft/2019-09/schema"):
            generated.check_schemas([{"name": "older", "inputSchema": {},
                                      "outputSchema": {"$schema": dialect, "$dynamicRef": "#absent"}}])

    def test_dynamic_anchor_can_rebind_in_the_callers_scope(self):
        tree = {"$id": "https://example.invalid/tree", "$dynamicAnchor": "node",
                "type": "object", "properties": {"child": {"$dynamicRef": "#node"}}}
        doc = {"$schema": CURRENT, "$id": "https://example.invalid/strict",
               "$dynamicAnchor": "node", "$ref": "tree", "required": ["n"], "$defs": {"tree": tree}}
        tool = {"name": "tree", "inputSchema": {}, "outputSchema": doc}
        generated.check_schemas([tool])
        generated.check_result(tool, {"content": [], "structuredContent": {"n": 1, "child": {"n": 2}}})
        with self.assertRaisesRegex(ValueError, "outputSchema"):
            generated.check_result(tool, {"content": [], "structuredContent": {"n": 1, "child": {}}})

    def test_data_descent_and_short_circuit_remain_legal(self):
        ref = {"$ref": "#"}
        rules = ({"allOf": [{"properties": {"next": ref}}]},
                 {"properties": {"nodes": {"type": "array", "items": ref}}},
                 {"anyOf": [True, ref]}, {"if": False, "then": ref},
                 {"default": {"allOf": [ref]}}, {"$defs": {"node": {}},
                                                  "allOf": [{"$ref": "#/$defs/node"}] * 2})
        for rule in rules:
            with self.subTest(rule=rule):
                tool = {"name": "valid", "inputSchema": {}, "outputSchema": rule}
                generated.check_schemas([tool])
                generated.check_result(tool, {"content": [], "structuredContent": {"next": {}, "nodes": [{}]}})
