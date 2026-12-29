"""Check unevaluated items to the first error, including inside alternatives."""
import unittest

from jsonschema import Draft201909Validator, Draft202012Validator

from automation import generated
from test_dependency_guards import DIALECTS
import test_reference_modes


def document(dialect, *, keyword="unevaluatedItems", first=False, fallback=True):
    ref = {"$ref": "#/anyOf/0/properties/a/" + keyword}
    part = {keyword: {"allOf": [first, ref]}}
    return {"$schema": dialect, "type": "object",
            "anyOf": [{"properties": {"a": part}}, fallback]}


class UnevaluatedItems(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_validation_and_preflight_match_the_dialect(self):
        for (dialect, _), cls in zip(DIALECTS[1:], (Draft201909Validator, Draft202012Validator)):
            for fallback in (True, False):
                doc = document(dialect, fallback=fallback)
                for factory in (generated.validator, generated.output_validator):
                    with self.subTest(dialect=dialect, factory=factory, fallback=fallback):
                        check = factory(doc, exact=True)
                        for value in ({}, {"a": []}, {"a": [1]}, {"a": [1, 2]}):
                            self.assertEqual(check.is_valid(value), cls(doc).is_valid(value))

    def test_reachable_item_cycles_and_exhaustive_properties_still_stop(self):
        for dialect, _ in DIALECTS[1:]:
            with self.subTest(dialect=dialect):
                self.stop(document(dialect, first=True))
                self.stop(document(dialect, keyword="unevaluatedProperties"))

    def test_each_uncovered_item_must_validate(self):
        for dialect, _ in DIALECTS[1:]:
            doc = {"$schema": dialect, "properties": {"a": {"unevaluatedItems": {"type": "integer"}}}}
            with self.subTest(dialect=dialect):
                check = generated.output_validator(doc)
                self.assertTrue(check.is_valid({"a": [1, 2]}))
                self.assertFalse(check.is_valid({"a": [1, "bad"]}))
