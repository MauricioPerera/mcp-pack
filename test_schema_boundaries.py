"""Output constraints depend on the actual kind and scope of the value."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, X
import test_record_ownership
import test_reference_modes


class SchemaBoundaries(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop
    exercise = test_record_ownership.RecordOwnership.exercise

    def test_a_nested_value_can_be_a_non_object(self):
        ref = {"$ref": "#/properties/child"}
        for dialect, keyword in DIALECTS:
            loop = {keyword: {"x": ref}, "if": X, "else": ref}
            for shape in ({}, {"type": ["object", "string"]}):
                doc = {"$schema": dialect, "properties": {"child": {**shape, **loop}}}
                with self.subTest(dialect=dialect, shape=shape):
                    self.assertTrue(generated.output_validator(doc).is_valid({"child": "ok"}))
            self.stop({"$schema": dialect, "properties": {"child": {"type": "object", **loop}}})

    def test_a_payload_can_repeat_its_own_field_name(self):
        item = {"type": "object", "required": ["id", "data"],
                "properties": {"id": {"const": 47}, "data": {"type": "string"}}}
        for shape in (item, {"type": "array", "items": item}):
            for wrapper in (None, "data"):
                for ids in (False, True):
                    with self.subTest(shape=shape, wrapper=wrapper, ids=ids):
                        self.exercise(shape=shape, wrapper=wrapper, ids=ids, parent=True)

    def test_a_write_cannot_echo_a_partial_value_as_an_acknowledgement(self):
        for ids in (False, True):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(ids=ids, source="put", shape={"type": "string"},
                              alter=lambda row: dict(row, data=row["data"] + "-changed"))
        self.exercise(bare=True)
