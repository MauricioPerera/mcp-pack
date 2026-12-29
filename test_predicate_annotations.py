"""Equivalent child checks constrain one field, independently of annotations."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, REF
import test_reference_modes


TEXT = {"type": "string", "minLength": 1}
CHECK = {"properties": {"x": TEXT}}


def schema(dialect, other, arm="else", first=CHECK):
    return {"$schema": dialect, "type": "object",
            "allOf": [{"if": first, "then": REF}, {"if": other, arm: REF}]}


class PredicateAnnotations(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_annotation_only_differences_stop_before_pagination(self):
        for dialect, _ in DIALECTS:
            for second in (dict(CHECK, title="copy"),
                           {"properties": {"x": dict(TEXT, description="text")}},
                           {"properties": {"x": dict(TEXT, examples=["abc"], default="")}}):
                with self.subTest(dialect=dialect, second=second):
                    self.stop(schema(dialect, second))

    def test_negation_inside_a_property_covers_every_value(self):
        for dialect, _ in DIALECTS:
            for sub in ({"not": TEXT}, {"not": dict(TEXT, title="same"), "description": "inverse"}):
                with self.subTest(dialect=dialect, sub=sub):
                    self.stop(schema(dialect, {"properties": {"x": sub}}, "then"))

    def test_an_alias_can_name_the_same_property_test(self):
        for dialect, _ in DIALECTS:
            alias = {"$ref": "#/definitions/value"}
            for other, arm in ((alias, "else"), ({"not": alias}, "then")):
                doc = schema(dialect, {"properties": {"x": other}}, arm)
                doc["definitions"] = {"value": dict(TEXT, title="value")}
                with self.subTest(dialect=dialect, arm=arm):
                    self.stop(doc)

    def test_literal_keys_and_field_names_are_significant(self):
        for dialect, _ in DIALECTS:
            for first, second, sample in (
                    ({"properties": {"title": TEXT}}, {"properties": {"description": TEXT}},
                     {"title": 1, "description": "valid"}),
                    ({"properties": {"x": {"const": {"title": "one"}}}},
                     {"properties": {"x": {"const": {"title": "two"}}}}, {"x": {"title": "two"}}),
                    (CHECK, {"properties": {"x": {"type": "integer"}}}, {"x": 1})):
                with self.subTest(dialect=dialect, sample=sample):
                    check = generated.output_validator(schema(dialect, second, first=first))
                    self.assertTrue(check.is_valid(sample))

    def test_negated_field_with_an_extra_assertion_can_have_an_exit(self):
        other = {"properties": {"x": {"not": TEXT, "type": "number"}}}
        for dialect, _ in DIALECTS:
            with self.subTest(dialect=dialect):
                check = generated.output_validator(schema(dialect, other, "then"))
                self.assertTrue(check.is_valid({"x": []}))
