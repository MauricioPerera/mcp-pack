"""A stored payload may gain metadata without changing its record's identity."""
from copy import deepcopy
from decimal import Decimal
import unittest

from automation.record_ids import returned_ids
import test_nested_lookups


class EnrichedLookups(unittest.TestCase):
    exercise = test_nested_lookups.NestedLookups.exercise

    def test_same_name_wrapper_keeps_the_inner_record_identity(self):
        for key in ("recordId", "record_id", "id"):
            for array in (True, False):
                def response(args):
                    stored = dict(args["data"], version=2)
                    row = {key: 101, "data": stored}
                    return {"id": 47, "data": [row] if array else row}

                with self.subTest(key=key, array=array):
                    self.assertEqual(self.exercise(key, response, compound=True), [101])

    def test_matching_is_recursive_and_preserves_numeric_identity(self):
        sent = {"data": {"items": [{"text": "sample", "amount": 1}]}}
        value = deepcopy(sent["data"])
        value["items"][0].update(version=2, amount=Decimal("1.0"))
        for wrapper in ("data", "record"):
            with self.subTest(wrapper=wrapper):
                reply = {"id": 47, wrapper: {"data": value, "recordId": 101}}
                self.assertEqual(returned_ids(reply, sent), {"recordId": 101})

    def test_missing_or_competing_owner_keys_do_not_authorize_the_envelope(self):
        def response(args):
            value = dict(args["data"], version=2)
            return {"id": 47, "data": [{"recordId": i, "data": value} for i in ids] or {"data": value}}

        for ids in ([], [101, 102]):
            with self.subTest(ids=ids):
                values = self.exercise("recordId", response, compound=True)
                self.assertTrue(set(values) <= {1, 2})

    def test_internal_ids_and_extra_metadata_do_not_supply_a_binding(self):
        sent = {"data": {"id": 47, "text": "sample"}}
        stored = dict(sent["data"], audit={"recordId": 999})
        self.assertEqual(returned_ids({"data": stored}, sent), {})
        self.assertEqual(returned_ids({"id": 101, "data": stored}, sent), {"id": 101})
