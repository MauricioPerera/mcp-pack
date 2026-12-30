"""Only the order of a record collection and its groups is immaterial."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class CollectionOrder(unittest.TestCase):
    def exercise(self, lookup, *, scalar=False, fault=None, phase=1):
        catalog = lookup_tools()[:3 if lookup else 2]
        if not scalar:
            catalog[0]["inputSchema"] = obj(data=TEXT, sequence={"const": [1, 2]})

        def handle(db, name, args, index):
            if name == "put":
                db.append(args["data"] if scalar else dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "get":
                return db[args["id"] - 1]
            self.assertEqual(name, "list")
            rows, totals = deepcopy(db), [1, 2]
            other = {"id": 47, "data": "other"}
            if index == phase:
                if fault == "id":
                    rows[0]["id"] = 99
                if fault == "sequence":
                    rows[0]["sequence"].reverse()
                if fault == "other":
                    other["data"] = "changed"
                if fault == "totals":
                    totals.reverse()
            left, right = rows[::2], rows[1::2]
            if index:
                left.reverse()
                right.reverse()
            groups = [{"id": "left", "items": left}, {"id": "right", "items": right}]
            return {"groups": groups[::-1] if index else groups, "more": [other], "totals": totals}

        sessions(catalog, handle)

    def test_restart_and_recovery_can_reorder_rows_and_groups(self):
        for lookup, scalar in ((False, False), (True, False), (False, True)):
            with self.subTest(lookup=lookup, scalar=scalar):
                self.exercise(lookup, scalar=scalar)

    def test_ordered_values_and_auxiliary_data_still_contribute_to_the_digest(self):
        for lookup in (False, True):
            for fault in ("id", "sequence", "other", "totals"):
                for phase in (1, 3):
                    with self.subTest(lookup=lookup, fault=fault, phase=phase), self.assertRaises(ValueError):
                        self.exercise(lookup, fault=fault, phase=phase)
