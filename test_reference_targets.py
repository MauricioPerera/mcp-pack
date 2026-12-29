"""Output references must lead to evaluable schemas before a writer runs."""
from contextlib import redirect_stdout
import io
import unittest

from automation import generated
from test_numeric_dialects import DRAFT7
from test_persistence import tools
from test_schema_resources import page


class ReferenceTargets(unittest.TestCase):
    def test_reference_only_cycles_do_not_reach_the_writer(self):
        for output in ({"$ref": "#"},
                       {"$ref": "#/$defs/a", "$defs": {"a": {"$ref": "#/$defs/b"},
                                                       "b": {"$ref": "#/$defs/a"}}},
                       {"$id": "https://example.invalid/root", "$ref": "a",
                        "$defs": {"a": {"$id": "a", "$ref": "b"}, "b": {"$id": "b", "$ref": "a"}}}):
            with self.subTest(output=output):
                writer, _ = tools()
                writer["outputSchema"] = output
                requests = []
                with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                    page(writer, requests)
                self.assertEqual(requests, ["first"])

    def test_recursion_through_data_and_shared_targets_are_valid(self):
        writer, _ = tools()
        writer["outputSchema"] = {"$defs": {"n": {"type": "integer"}},
                                  "properties": {"left": {"$ref": "#"}, "right": {"$ref": "#"},
                                                 "x": {"$ref": "#/$defs/n"}, "y": {"$ref": "#/$defs/n"}}}
        generated.check_schemas([writer])
        data = {"left": {"right": {"x": 1, "y": 2}}}
        generated.check_result(writer, {"content": [], "structuredContent": data})
        data["left"]["right"]["x"] = "bad"
        with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
            generated.check_result(writer, {"content": [], "structuredContent": data})

    def test_explicit_pointer_to_an_extension_validates_that_target_only(self):
        for target in ({"type": "missing"}, {"items": {"multipleOf": 0}}):
            with self.subTest(target=target):
                writer, _ = tools()
                output = {"$ref": "#/custom/target", "custom": {"target": target, "data": target}}
                writer["outputSchema"] = output
                calls = []

                def invoke(name, args):
                    calls.append(name)
                    return {"content": [], "structuredContent": {}}

                with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
                    generated.check_schemas([writer])
                    generated.exercise([writer], invoke)
                self.assertEqual(calls, [])
                output["custom"]["target"] = {"type": "object"}
                generated.check_schemas([writer])

    def test_schema_and_property_dependencies_share_a_local_resource(self):
        for reverse in (False, True):
            deps = {"left": {"$ref": "urn:example:rule"}, "right": ["x"]}
            if reverse:
                deps = dict(reversed(list(deps.items())))
            with self.subTest(reverse=reverse):
                writer, _ = tools()
                writer["outputSchema"] = {
                    "$schema": DRAFT7, "dependencies": deps,
                    "definitions": {"target": {"$id": "urn:example:rule", "required": ["x"]}}}
                generated.check_schemas([writer])
                for key in deps:
                    generated.check_result(writer, {"content": [], "structuredContent": {key: 1, "x": 2}})
                    with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
                        generated.check_result(writer, {"content": [], "structuredContent": {key: 1}})
