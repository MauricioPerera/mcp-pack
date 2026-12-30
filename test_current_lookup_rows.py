"""A lookup must agree with both the first listing and its current listing."""
from copy import deepcopy
from decimal import Decimal
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class CurrentLookupRows(unittest.TestCase):
    def exercise(self, rank, *, hidden=True, phase=0, metadata=None):
        catalog = lookup_tools()
        catalog[0]["inputSchema"] = obj(data=TEXT, rank={"const": 1})
        calls = []

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "get":
                calls.append(args["id"])
                row = deepcopy(db[args["id"] - 1])
                if args["id"] == 1 and index == phase:
                    if rank is None:
                        del row["rank"]
                    else:
                        row["rank"] = rank
                if args["id"] == 1 and metadata is not None:
                    row["extra"] = {"number": metadata}
                return {"result": row}
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if len(rows) == 1 and hidden:
                del rows[0]["rank"]
            if len(rows) == 3:
                rows[0]["extra"] = {"number": 1, "display": [1, 2]}
            return {"rows": rows}

        sessions(catalog, handle)
        self.assertEqual(calls, [1, 2, 3] * 3)

    def test_lookup_must_preserve_a_submitted_field_once_listed(self):
        for phase in (0, 1, 3):
            for hidden in (True, False):
                for rank in (True, 2, None):
                    with self.subTest(phase=phase, hidden=hidden, rank=rank):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(rank, hidden=hidden, phase=phase)

    def test_new_listing_metadata_may_be_omitted_but_must_agree_if_shared(self):
        self.exercise(Decimal("1.00"))
        self.exercise(1, metadata=Decimal("1.0"))
        for metadata in (True, Decimal("1.0000000000000001")):
            with self.subTest(metadata=metadata), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(1, metadata=metadata)
