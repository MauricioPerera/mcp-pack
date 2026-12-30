"""A generated read binds the identity of the active declared receipt."""
from copy import deepcopy
import unittest

from test_review_lookups import INTEGER, exercise, fixture, obj


class DeclaredReceipts(unittest.TestCase):
    def lookup(self, output, reply):
        tools = fixture(obj(recordId=INTEGER))
        if output is not None:
            tools[1]["outputSchema"] = output
        before = deepcopy((tools, reply))
        calls = exercise(tools, reply)
        self.assertEqual((tools, reply), before)
        self.assertEqual([name for name, _ in calls[:2]], ["put", "list"])
        return [args["recordId"] for name, args in calls if name == "get"]

    def test_declared_root_identity_wins_over_incidental_audit(self):
        receipt = obj(id=INTEGER)
        for schema in (receipt, {"allOf": [receipt]},
                       {"definitions": {"ack": receipt}, "$ref": "#/definitions/ack"},
                       {"if": {"required": ["id"]}, "then": receipt}):
            for audit in ({"recordId": 999}, {"record_id": 999}, {"id": 999}):
                with self.subTest(schema=schema, audit=audit):
                    self.assertEqual(self.lookup(schema, {"id": 101, "audit": audit}), [101])

    def test_declared_nested_receipt_uses_its_own_path(self):
        for key in ("recordId", "id"):
            receipt = obj(**{key: INTEGER})
            for nested, rule in (({key: 101}, receipt),
                                 ([{key: 101}], {"type": "array", "items": receipt})):
                reply = {"id": 47, "audit": {key: 999}, "record": nested}
                with self.subTest(key=key, nested=nested):
                    self.assertEqual(self.lookup(obj(record=rule), reply), [101])

    def test_inactive_declaration_cannot_select_an_audit_row(self):
        schema = {"if": {"required": ["missing"]}, "then": obj(audit=obj(recordId=INTEGER)),
                  "else": obj(id=INTEGER)}
        self.assertEqual(self.lookup(schema, {"id": 101, "audit": {"recordId": 999}}), [101])

    def test_untyped_envelopes_still_follow_distinct_nested_records(self):
        for schema in (None, {"type": "object"}):
            for nested in ({"recordId": 101}, {"recordId": 101, "data": "sample"}):
                with self.subTest(schema=schema, nested=nested):
                    self.assertEqual(self.lookup(schema, {"id": 47, "record": nested}), [101])

    def test_conflicts_or_changed_nested_payload_do_not_authorize_a_binding(self):
        row = obj(recordId=INTEGER)
        output = obj(rows={"type": "array", "items": row})
        self.assertEqual(self.lookup(output, {"rows": [{"recordId": 101}, {"recordId": 102}]}), [1, 2])
        reply = {"id": 47, "record": {"recordId": 101, "data": "changed"}}
        self.assertEqual(self.lookup(obj(id=INTEGER), reply), [1, 2])
