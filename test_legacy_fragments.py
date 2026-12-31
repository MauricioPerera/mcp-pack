"""Legacy identifiers can spell the same local anchor in several ways."""
import unittest

from jsonschema import SchemaError

from automation import generated
from test_condition_equivalence import DRAFT4
from test_dependency_guards import DRAFT7
from test_persistence import tools
from test_reference_dialects import DRAFT6
from test_schema_resources import page


BASE = "https://example.invalid/v1/root"
DRAFTS = ((DRAFT4, "id"), (DRAFT6, "$id"), (DRAFT7, "$id"))


def document(draft, key, names, ref="#tag"):
    return {"$schema": draft, key: BASE, "definitions": names, "allOf": [{"$ref": ref}]}


class LegacyFragments(unittest.TestCase):
    def test_distinct_targets_at_the_same_uri_stop_both_catalog_paths(self):
        for draft, key in DRAFTS:
            for alias in ("root#tag", BASE + "#tag", "folder/../root#tag", "#t%61g"):
                names = {"open": {key: "#tag"}, "strict": {key: alias, "required": ["n"]}}
                for order in (names, dict(reversed(names.items()))):
                    for side in ("inputSchema", "outputSchema"):
                        with self.subTest(draft=draft, alias=alias, order=list(order), side=side):
                            calls = []
                            doc = document(draft, key, order)
                            with self.assertRaisesRegex(ValueError, "Ambiguous schema identifier"):
                                page({**tools()[0], side: doc}, calls)
                            self.assertEqual(calls, ["first"])

    def test_one_destination_has_identical_constraints_through_each_alias(self):
        for draft, key in DRAFTS:
            for name in ("root#tag", BASE + "#tag", "#tag", "other#tag"):
                path = "other" if name == "other#tag" else ""
                for ref in (path + "#tag", (path or "root") + "#t%61g"):
                    with self.subTest(draft=draft, name=name, ref=ref):
                        doc = document(draft, key, {"strict": {key: name, "required": ["n"]}}, ref)
                        for factory in (generated.validator, generated.output_validator):
                            check = factory(doc, exact=True)
                            self.assertFalse(check.is_valid({}))
                            self.assertTrue(check.is_valid({"n": 1}))

    def test_equal_names_on_different_resources_are_independent(self):
        for draft, key in DRAFTS:
            names = {"open": {key: "root#tag"}, "child": {key: "other", "definitions": {
                "strict": {key: "#tag", "required": ["n"]}}}}
            for ref, empty in (("#tag", True), ("other#tag", False)):
                with self.subTest(draft=draft, ref=ref):
                    check = generated.output_validator(document(draft, key, names, ref))
                    self.assertEqual(check.is_valid({}), empty)
                    self.assertTrue(check.is_valid({"n": 1}))
            with self.assertRaises(SchemaError):
                generated.output_validator(document(draft, key, names, "#missing"))

    def test_legacy_reference_siblings_do_not_declare_an_extra_anchor(self):
        for draft, key in DRAFTS:
            definitions = {"open": {key: "#tag"}, "alias": {key: "#tag", "$ref": "#/definitions/open"}}
            with self.subTest(draft=draft):
                self.assertTrue(generated.output_validator(document(draft, key, definitions)).is_valid({}))

    def test_an_anchor_without_a_resource_root_can_supply_a_sample(self):
        for draft, key in DRAFTS:
            names = {"value": {key: "other#tag", "type": "string"}}
            doc = {"$schema": draft, key: BASE, "definitions": names, "required": ["data"],
                   "properties": {"data": {"$ref": "other#tag"}}}
            with self.subTest(draft=draft):
                check = generated.validator(doc, exact=True)
                self.assertEqual(generated.sample(check.schema, check._resolver), {"data": "sample"})
                self.assertFalse(check.is_valid({"data": 42}))
                with self.assertRaises(SchemaError):
                    generated.output_validator(document(draft, key, names, "other"))
