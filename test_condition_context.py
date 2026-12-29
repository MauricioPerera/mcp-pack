"""Crossing an alias or a keyword boundary must preserve the current path."""
import unittest

from automation import generated
from test_condition_paths import ABSENT, TEXT
from test_dependency_guards import DIALECTS, REF, X
import test_reference_modes


class ConditionContext(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_a_reference_and_its_inline_condition_cover_the_same_values(self):
        for dialect, _ in DIALECTS:
            alias = {"$ref": "#/definitions/text"}
            for before, after in ((alias, TEXT), (TEXT, alias), ({"not": TEXT}, {"not": alias})):
                with self.subTest(dialect=dialect, before=before):
                    self.stop({"$schema": dialect, "definitions": {"text": TEXT},
                               "allOf": [{"if": before, "then": REF}, {"if": after, "else": REF}]})

    def test_named_fields_imply_a_minimum_object_size(self):
        for dialect, _ in DIALECTS:
            for required in (["x"], ["x", "y"]):
                doc = {"$schema": dialect, "allOf": [{"if": {"required": required}, "else": REF},
                                                     {"if": {"minProperties": len(required)}, "then": REF}]}
                with self.subTest(dialect=dialect, required=required):
                    self.stop(doc)
                    doc["allOf"][1]["if"]["minProperties"] += 1
                    self.assertTrue(generated.output_validator(doc).is_valid(dict.fromkeys(required)))

    def test_empty_object_and_first_error_only_exclude_later_fields(self):
        node = {"properties": {"x": {"$ref": "#/definitions/part/properties/x"}}}
        use = {"$ref": "#/definitions/part"}
        for dialect, _ in DIALECTS:
            base = {"$schema": dialect, "definitions": {"part": node}}
            with self.subTest(dialect=dialect):
                for condition in ({"if": {"maxProperties": 0}, "then": use},
                                  {"if": {"minProperties": 1}, "else": use},
                                  {"anyOf": [X, use]}):
                    check = generated.output_validator({**base, **condition})
                    for value in ({}, {"x": "ok"}, {"y": 1}):
                        self.assertTrue(check.is_valid(value))
                check = generated.output_validator({**base, **ABSENT, "allOf": [use]})
                self.assertTrue(check.is_valid({}))
                self.assertFalse(check.is_valid({"x": 1}))
                self.stop({**base, "allOf": [use], **ABSENT})
                self.stop({**base, "anyOf": [{**ABSENT, "allOf": [use]}, True]})
