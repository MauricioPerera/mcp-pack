"""The first listing binds the owner even when an independent lookup is available."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class CollectionOwners(unittest.TestCase):
    def exercise(self, *, lookup=True, scalar=False, change=None, swap=False, at=0, nested=True):
        catalog = lookup_tools()[:3 if lookup else 2]
        if not scalar:
            catalog[0]["inputSchema"] = obj(data=TEXT, rank={"const": 1})
        requests = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(args["data"] if scalar else dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "get":
                requests.append(args["id"])
                row = deepcopy(db[args["id"] - 1])
                if change == "query" and phase == at:
                    row["rank"] = 9
                return {"result": row}
            self.assertEqual(name, "list")
            rows, history = deepcopy(db), []
            grouped = [dict(id=42, name=key, rows=[]) for key in ("current", "archive")]
            if len(rows) > 1 and phase == at:
                if change == "rank":
                    rows[0]["rank"] = True
                if change == "id":
                    rows[0]["id"] = 99
                if change == "history":
                    history.append(rows.pop(0))
                if change == "group":
                    grouped[1]["rows"].append(rows.pop(0))
            grouped[0]["rows"] = rows
            if not nested:
                return {"items": rows, "audit": {"history": history}}
            if swap and len(db) > 1:
                grouped.reverse()
            return {"spaces": [{"groupId": 1, "groups": grouped}], "audit": {"history": history}}

        sessions(catalog, handle)
        self.assertEqual(requests, [1, 2, 3] * 3 if lookup and not scalar else [])

    def test_get_does_not_replace_the_first_listing(self):
        self.exercise()
        for change in ("rank", "id", "history", "query"):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(change=change)

    def test_scalar_values_cannot_move_to_a_history(self):
        for lookup in (False, True):
            self.exercise(lookup=lookup, scalar=True, nested=False)
            with self.subTest(lookup=lookup), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(lookup=lookup, scalar=True, change="history", nested=False)

    def test_nested_siblings_can_reorder_but_cannot_exchange_rows(self):
        for scalar in (False, True):
            for swap in (False, True):
                with self.subTest(scalar=scalar, swap=swap):
                    self.exercise(lookup=False, scalar=scalar, swap=swap)
                    for phase in (0, 1, 3):
                        with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(lookup=False, scalar=scalar, swap=swap, change="group", at=phase)
