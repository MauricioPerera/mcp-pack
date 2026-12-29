"""A parent must come from the effective schema and the first observed row."""
from copy import deepcopy
import unittest

from test_dependency_guards import DIALECTS
from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_persistence import tools
import test_owner_identity


class ParentAlternatives(unittest.TestCase):
    simulate = test_owner_identity.OwnerIdentity.sessions

    def test_shared_fields_apply_to_the_selected_object_branch(self):
        def receipt(row):
            return {"data": dict(row, audit="created")}

        def loose(name, data):
            if name == "list":
                for row in data["rows"]:
                    row.pop("parent_id", None)
            return data

        for dialect, _ in DIALECTS:
            for op in ("anyOf", "oneOf"):
                row = {**obj(id=INTEGER, audit=TEXT), op: [obj(data=TEXT), {"type": "null"}]}
                spec = {"$schema": dialect, **obj(data=row)}
                options = dict(query=False, parent="parent_id", output=spec, ack=receipt)
                with self.subTest(dialect=dialect, op=op):
                    self.assertEqual(self.simulate(**options), ("parent", [None, 1, 2]))
                    with self.assertRaisesRegex(ValueError, "parent"):
                        self.simulate(**options, alter=loose)

    def exercise(self, op, keys):
        writer, reader = tools()
        writer["inputSchema"]["properties"]["parent_record_id"] = INTEGER
        writer["outputSchema"] = {"type": "object", op: [obj(id=INTEGER), obj(record_id=INTEGER)]}

        def handler(db, name, args, phase):
            if name == "put":
                receipt = {keys[len(db)]: 101 + len(db)}
                db.append({**args, **receipt})
                return receipt
            self.assertEqual(name, "list")
            return {"rows": deepcopy(db)}

        probe, db = sessions([writer, reader], handler)
        self.assertEqual(probe.mode, "parent")
        self.assertEqual([r.get("parent_record_id") for r in db], [None, 101, 102])

    def test_initial_receipt_selects_generic_or_specific_key(self):
        for op in ("anyOf", "oneOf"):
            for key in ("id", "record_id"):
                with self.subTest(op=op, key=key):
                    self.exercise(op, [key] * 3)

    def test_later_receipts_cannot_switch_the_bound_key(self):
        for op in ("anyOf", "oneOf"):
            with self.subTest(op=op), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(op, ["record_id", "id", "record_id"])
