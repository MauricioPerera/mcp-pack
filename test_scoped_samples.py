"""Use the validated local resolver for every sample, including dynamic callers."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_conjunctive_examples import conjunction
from test_dependency_guards import DRAFT7
from test_effective_labels import STRINGS
from test_persistence import tools
from test_review_lookups import obj


class ScopedSamples(unittest.TestCase):
    def check(self, catalog, **extra):
        original = deepcopy(catalog)
        self.assertEqual(generated.cases(catalog[0])[0], [{"data": "sample", **extra}])
        plan = Records(catalog)
        self.assertIsNotNone(plan.plan)
        self.assertEqual(original, catalog)
        return plan

    def test_root_pointer_resource_and_anchor_are_equivalent(self):
        for op, ref, declaration in (("$ref", "#/$defs/body", {}),
                                     ("$ref", "body", {"$id": "body"}),
                                     ("$ref", "#body", {"$anchor": "body"}),
                                     ("$dynamicRef", "#/$defs/body", {}),
                                     ("$dynamicRef", "#body", {"$dynamicAnchor": "body"}),
                                     ("$ref", "#body", {"$dynamicAnchor": "body"})):
            writer, read = tools()
            body = writer["inputSchema"]
            body["properties"]["tags"] = STRINGS
            writer["inputSchema"] = {"type": "object", op: ref, "$defs": {"body": {**body, **declaration}}}
            with self.subTest(op=op, ref=ref, declaration=declaration):
                self.assertEqual(self.check([writer, read]).mode, "shared-labels")

    def test_field_resolves_from_its_own_resource_even_inside_a_conjunction(self):
        for op, ref in (("$ref", "key"), ("$ref", "key#value"), ("$dynamicRef", "key#value")):
            part = {"$id": "inner/schema", "$defs": {"value": {
                "$id": "key", "$dynamicAnchor": "value", "const": 42}},
                "properties": {"kind": {op: ref}}}
            root = {"$defs": {"other": {"$id": "key", "$dynamicAnchor": "value", "const": 99}}}
            with self.subTest(op=op, ref=ref):
                self.check(conjunction({"required": ["kind"]}, part, **root), kind=42)

    def test_dynamic_override_survives_a_nested_reference(self):
        for dynamic, expected in ((True, 42), (False, 99)):
            writer, read = tools()
            basic = obj(data={"type": "string"}, kind={"$dynamicRef" if dynamic else "$ref": "#kind"})
            basic.update({"$id": "base", "$defs": {"key": {"$dynamicAnchor": "kind", "const": 99}}})
            writer["inputSchema"] = {"$ref": "base", "$defs": {
                "base": basic, "override": {"$dynamicAnchor": "kind", "const": 42}}}
            with self.subTest(dynamic=dynamic):
                self.check([writer, read], kind=expected)

    def test_foreign_missing_and_recursive_references_are_not_fetched_or_guessed(self):
        for ref in ("https://example.invalid/unknown", "#absent", "#"):
            writer, read = tools()
            writer["inputSchema"] = {"type": "object", "$ref": ref}
            with self.subTest(ref=ref):
                self.assertEqual(generated.cases(writer)[0], [])
                self.assertIsNone(Records([writer, read]).plan)
        writer, read = tools()
        writer["inputSchema"].update({"$schema": DRAFT7, "$dynamicRef": "#missing"})
        self.check([writer, read])
