"""Follow the dialect's actual evaluation, including annotation collection."""
import unittest

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_schema_resources import page


DRAFT2019 = "https://json-schema.org/draft/2019-09/schema"
REF = {"$ref": "#"}


class ReferenceEvaluation(unittest.TestCase):
    def stop(self, output):
        writer, _ = tools()
        writer["outputSchema"] = output
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
            page(writer, calls)
        self.assertEqual(calls, ["first"])

    def test_recursive_ref_on_the_same_instance_in_2019_only(self):
        for anchored in (True, False):
            for expr in ({"$recursiveRef": "#"}, {"allOf": [{"$recursiveRef": "#"}]}):
                with self.subTest(anchored=anchored, expr=expr):
                    self.stop({"$schema": DRAFT2019, "$recursiveAnchor": anchored, **expr})
        self.stop({"$schema": CURRENT, "$recursiveAnchor": True, "$recursiveRef": "#"})
        for dialect, anchor in ((DRAFT7, True), (CURRENT, "node")):
            rule = {"$schema": dialect, "$recursiveAnchor": anchor, "$recursiveRef": "#"}
            self.assertTrue(generated.output_validator(rule).is_valid({}))

    def test_recursive_2019_child_retains_the_callers_constraints(self):
        tree = {"$id": "https://example.invalid/tree", "$recursiveAnchor": True,
                "properties": {"next": {"$recursiveRef": "#"}}}
        doc = {"$schema": DRAFT2019, "$id": "https://example.invalid/strict",
               "$recursiveAnchor": True, "$ref": "tree", "required": ["n"],
               "$defs": {"tree": tree}}
        check = generated.output_validator(doc)
        self.assertTrue(check.is_valid({"n": 1, "next": {"n": 2}}))
        self.assertFalse(check.is_valid({"n": 1, "next": {}}))

    def test_universal_and_empty_guards(self):
        for guard in ({"required": []}, {"properties": {}}, {"patternProperties": {}},
                      {"minProperties": 0}, {"dependentSchemas": {}}, {"type": "object"},
                      {"properties": {"x": True}}, {"minItems": 2}):
            for rule in ({"if": guard, "then": REF}, {"anyOf": [{"not": guard}, REF]}):
                with self.subTest(rule=rule):
                    self.stop(rule)
            self.assertTrue(generated.output_validator({"if": guard, "else": REF}).is_valid({}))

    def test_annotation_collection_reaches_alternatives_after_a_match(self):
        for dialect in (DRAFT2019, CURRENT):
            branch = {"anyOf": [True, REF]}
            for doc in (branch, {"allOf": [branch]}, {"$defs": {"b": branch}, "$ref": "#/$defs/b"}):
                with self.subTest(dialect=dialect, doc=doc):
                    self.stop({"$schema": dialect, **doc, "unevaluatedProperties": False})
                    self.assertTrue(generated.output_validator({"$schema": dialect, **doc}).is_valid({}))
            self.stop({"$schema": dialect, "properties": {"a": {
                "type": "array", "anyOf": [True, {"$ref": "#/properties/a"}],
                "unevaluatedItems": False}}})
        self.assertTrue(generated.output_validator({"$schema": DRAFT7,
                        "anyOf": [True, REF], "unevaluatedProperties": False}).is_valid({}))
        self.assertTrue(generated.output_validator({"anyOf": [True, REF],
                                                     "unevaluatedItems": False}).is_valid({}))
