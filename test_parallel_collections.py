"""Independent row collections can reorder without relaxing ordered data."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class ParallelCollections(unittest.TestCase):
    def exercise(self, *, shape="parallel", fault=None, phase=1, lookup=False, scalar=False):
        catalog = lookup_tools()[:3 if lookup else 2]
        if not scalar:
            catalog[0]["inputSchema"] = obj(data=TEXT, sequence={"const": [1, 2]})
        calls = []

        def handle(db, name, args, index):
            if name == "put":
                db.append(args["data"] if scalar else dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "get":
                calls.append(args["id"])
                return db[args["id"] - 1]
            self.assertEqual(name, "list")
            left, right = deepcopy(db[::2]), deepcopy(db[1::2])
            extra = [1, 2]
            if index == phase:
                left.reverse()
                if fault == "id":
                    left[0]["id"] += 10
                if fault == "sequence":
                    left[0]["sequence"].reverse()
                if fault == "extra":
                    extra.reverse()
            if shape == "grouped":
                groups = [{"id": 1, "items": left}, {"id": 2, "items": right}, {"id": 3, "items": extra}]
                return {"groups": groups[::-1] if index else groups}
            if shape == "nested":
                return {"a": {"records": left}, "b": {"records": right}, "c": {"records": extra}}
            return {"left": left, "right": right, "extra": extra}

        sessions(catalog, handle)
        self.assertEqual(calls, [1, 2, 3] * 3 if lookup else [])

    def test_switching_order_in_a_different_collection_is_harmless(self):
        for phase in (1, 3):
            for shape in ("parallel", "nested", "grouped"):
                for lookup, scalar in ((True, False), (False, False), (False, True)):
                    with self.subTest(shape=shape, phase=phase, lookup=lookup, scalar=scalar):
                        self.exercise(shape=shape, phase=phase, lookup=lookup, scalar=scalar)

    def test_row_content_and_unrelated_arrays_still_affect_the_digest(self):
        for phase in (1, 3):
            for shape in ("parallel", "nested", "grouped"):
                for fault in ("id", "sequence", "extra"):
                    with self.subTest(shape=shape, phase=phase, fault=fault), self.assertRaises(ValueError):
                        self.exercise(shape=shape, phase=phase, fault=fault)
