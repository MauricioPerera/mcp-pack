"""A receipt cannot borrow an identifier from inside a submitted object or sequence."""
from copy import deepcopy
from decimal import Decimal
import unittest

from automation.record_ids import returned_ids
from automation.record_layout import output_fields
from test_review_lookups import INTEGER, exercise, fixture, obj


class NestedProjections(unittest.TestCase):
    def lookup(self, value, key, receipt_id, *, many=False):
        catalog = fixture(obj(recordId=INTEGER))
        writer = catalog[1]
        writer["inputSchema"] = obj(data={"const": value})
        row = {key: receipt_id, "version": 2}
        shape = obj(**{key: INTEGER, "version": INTEGER})
        writer["outputSchema"] = obj(data={"type": "array", "items": shape} if many else shape)
        reply = {"data": [row] if many else row}
        initial = deepcopy((catalog, reply))
        calls = exercise(catalog, reply)
        self.assertEqual((catalog, reply), initial)
        self.assertEqual([name for name, _ in calls[:2]], ["put", "list"])
        return [args["recordId"] for name, args in calls if name == "get"]

    def test_nested_internal_ids_are_not_returned_record_keys(self):
        for key in ("id", "recordId"):
            child = {key: 47, "text": "sample"}
            for data in ({"item": child}, {"items": [child]}, [{"other": 8}, {"rows": [[child]]}]):
                for many in (False, True):
                    with self.subTest(key=key, data=data, many=many):
                        self.assertEqual(self.lookup(data, key, 47, many=many), [1, 2])

    def test_receipt_metadata_is_not_needed_to_detect_a_projection(self):
        sent = {"data": {"rows": [{"record_id": 47}]}}
        for value in (47, Decimal("47.0")):
            self.assertEqual(returned_ids({"data": {"record_id": value}}, sent), {})

    def test_same_named_receipt_needs_a_distinct_identity_for_parent_selection(self):
        sent = {"data": {"item": {"id": 47}}}
        shape = obj(data=obj(id=INTEGER, version=INTEGER))
        for value in (47, 101):
            reply = {"data": {"id": value, "version": 2}}
            with self.subTest(value=value):
                fields = set(output_fields(shape, sent, reply))
                self.assertEqual("id" in fields, value == 101)

    def test_distinct_receipts_and_different_json_types_still_bind(self):
        for item in ({"id": 47}, {"id": "101"}, {"recordId": 101}, {"label": 101}):
            with self.subTest(item=item):
                self.assertEqual(self.lookup({"items": [item]}, "id", 101), [101])
        self.assertEqual(self.lookup({"child": {"id": True}}, "id", 1), [1])

    def test_an_external_row_can_wrap_the_whole_original_value(self):
        sent = {"data": {"items": [{"id": 47, "text": "sample"}]}}
        original = deepcopy(sent)
        reply = {"data": {"id": 101, "data": deepcopy(sent["data"])}}
        self.assertEqual(returned_ids(reply, sent), {"id": 101})
        self.assertEqual(sent, original)
