"""A shared field can describe a payload or a separate record holding it."""
import unittest

from automation.record_ids import returned_ids
from test_owner_identity import INTEGER, TEXT, obj
from test_parent_payloads import VALUE
import test_owner_identity


class EchoBoundaries(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def test_empty_object_cannot_hide_a_same_named_wrapper(self):
        for field in ("data", "body"):
            for stored in ({}, {"version": 2}):
                with self.subTest(field=field, stored=stored):
                    row = {"recordId": 101, field: stored}
                    sent = {field: {}}
                    self.assertEqual(returned_ids({"id": 47, field: row}, sent), {"recordId": 101})
                    self.assertEqual(returned_ids({"id": 47, field: {field: stored}}, sent), {})
                    self.assertEqual(returned_ids({"id": 101, field: stored}, sent), {"id": 101})

    def test_enrichment_must_preserve_the_original_values_and_positions(self):
        sent = {"data": {"items": [{"amount": 1}, {"amount": 2}]}}
        for values in ([True, 2], [2, 1], [1], [1, 2, 3]):
            stored = {"items": [{"amount": n, "version": 2} for n in values]}
            reply = {"id": 47, "data": {"recordId": 101, "data": stored}}
            with self.subTest(values=values):
                self.assertEqual(returned_ids(reply, sent), {})

    def test_required_metadata_does_not_turn_a_returned_value_into_a_parent(self):
        def receipt(row):
            return {"data": dict(row["data"], version=2)}

        for key in (INTEGER, {"const": 47}):
            spec = obj(id=key, text=TEXT, data={"type": "object"}, version=INTEGER)
            for rule in (spec, {"allOf": [spec]}):
                with self.subTest(rule=rule):
                    result = self.sessions(query=False, data=VALUE, parent="parent_id",
                                           output=obj(data=rule), ack=receipt, key=None)
                    self.assertEqual(result, ("unavailable", [None] * 3))

    def test_required_metadata_also_permits_a_real_wrapper(self):
        def receipt(row):
            return {"data": dict(row, version=2)}

        spec = obj(id=INTEGER, data={"type": "object"}, version=INTEGER)
        result = self.sessions(data=VALUE, parent="parent_id", output=obj(data=spec), ack=receipt)
        self.assertEqual(result, ("parent", [None, 1, 2]))
