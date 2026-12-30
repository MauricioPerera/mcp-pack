"""Bind the first group and compare all data in later per-query projections."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class CollectionSnapshots(unittest.TestCase):
    def root(self, *, change=None, scalar=False):
        catalog = lookup_tools()[:2 if scalar else 3]

        def handle(db, name, args, phase):
            if name == "put":
                db.append(args["data"] if scalar else dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "get":
                return db[args["id"] - 1]
            self.assertEqual(name, "list")
            group = dict(collectionId=42, name="live", rows=list(db))
            if len(db) >= 2 and change:
                group[change] = "archive" if change == "name" else 98
            return group

        sessions(catalog, handle)

    def test_the_initial_root_cannot_change_while_writing(self):
        for scalar in (False, True):
            with self.subTest(scalar=scalar):
                self.root(scalar=scalar)
                for change in ("collectionId", "name"):
                    with self.subTest(change=change), self.assertRaisesRegex(ValueError, "identity"):
                        self.root(change=change, scalar=scalar)

    def projected(self, phase, fault=None, *, nested=False):
        catalog = lookup_tools()
        catalog[0]["inputSchema"] = obj(data=TEXT, sequence={"const": [1, 2]})
        calls = []

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "list":
                return {"rows": list(db)}
            self.assertEqual(name, "get")
            calls.append(args["id"])
            rows = deepcopy(db)
            for row in rows:
                row["selected"] = row["id"] == args["id"]
                row["view"] = {"focus": args["id"]}
            left, right, totals = rows[::2], rows[1::2], [1, 2]
            if index == phase:
                left.reverse()
                if args["id"] == 2:
                    if fault == "selection":
                        left[0]["selected"] = True
                    if fault == "focus":
                        left[0]["view"]["focus"] = 3
                    if fault == "identity":
                        left[0]["id"] = 99
                    if fault == "sequence":
                        left[0]["sequence"].reverse()
                    if fault == "totals":
                        totals.reverse()
            if nested:
                groups = [dict(id=1, items=left), dict(id=2, items=right), dict(id=3, items=totals)]
                return {"groups": groups[::-1] if index else groups}
            return {"left": left, "right": right, "totals": totals}

        sessions(catalog, handle)
        self.assertEqual(calls, [1, 2, 3] * 3)

    def test_each_lookup_can_reorder_its_parallel_collections(self):
        for phase in (1, 3):
            for nested in (False, True):
                with self.subTest(phase=phase, nested=nested):
                    self.projected(phase, nested=nested)

    def test_each_lookup_still_compares_all_metadata_and_ordered_values(self):
        for phase in (1, 3):
            for nested in (False, True):
                for fault in ("selection", "focus", "identity", "sequence", "totals"):
                    with self.subTest(phase=phase, nested=nested, fault=fault):
                        with self.assertRaisesRegex(ValueError, "changed"):
                            self.projected(phase, fault, nested=nested)
