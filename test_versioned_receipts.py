"""A typed receipt can have the name of the submitted value and include a version."""
from copy import deepcopy
import unittest

from automation.record_ids import returned_ids
from test_review_lookups import INTEGER, exercise, fixture, obj


class VersionedReceipts(unittest.TestCase):
    def test_declared_metadata_does_not_hide_a_distinct_id(self):
        for wrapper in ("data", "record"):
            for key in ("id", "recordId"):
                row = {key: 101, "version": 2}
                shape = obj(**{key: INTEGER, "version": INTEGER})
                for value, schema in ((row, shape), ([row], {"type": "array", "items": shape}),
                                      (row, {"allOf": [obj(**{key: INTEGER}), obj(version=INTEGER)]})):
                    catalog = fixture(obj(recordId=INTEGER))
                    catalog[1]["outputSchema"] = obj(**{wrapper: schema})
                    reply = {wrapper: value}
                    original = deepcopy((catalog, reply))
                    with self.subTest(wrapper=wrapper, key=key, schema=schema):
                        self.assertEqual(exercise(catalog, reply), [
                            ("put", {"data": "sample"}), ("list", {}), ("get", {"recordId": 101})])
                        self.assertEqual((catalog, reply), original)

    def test_unproven_metadata_projection_and_ambiguity_cannot_bind(self):
        receipt = obj(id=INTEGER, version=INTEGER)
        row = {"id": 101, "version": 2}
        for schema, value, original in (
                (None, row, "sample"),
                (obj(data=obj(id={}, version=INTEGER)), row, "sample"),
                (obj(data=receipt), row, {"id": 101, "text": "sample"}),
                (obj(data=receipt), dict(row, text="sample"), {"id": 101, "text": "sample"}),
                (obj(data=receipt), dict(row, data="changed"), "sample"),
                (obj(data={"type": "array", "items": receipt}), [row, dict(row, id=102)], "sample")):
            with self.subTest(schema=schema, value=value, original=original):
                self.assertEqual(returned_ids({"data": value}, {"data": original}, schema), {})

    def test_typed_receipt_does_not_repair_other_changed_data(self):
        schema = obj(data=obj(id=INTEGER, version=INTEGER))
        reply = {"data": {"id": 101, "version": 2}, "title": "changed"}
        self.assertEqual(returned_ids(reply, {"data": "sample", "title": "old"}, schema), {})
