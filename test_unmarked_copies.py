"""A second identified row can claim a marker through an unmarked argument."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class UnmarkedCopies(unittest.TestCase):
    def exercise(self, source, duplicate, *, array=False, phase=None):
        catalog = lookup_tools()
        field = {"type": "array", "items": TEXT, "minItems": 2} if array else TEXT
        catalog[0]["inputSchema"] = obj(data=field, meta={"const": {}})

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                rows = db[-1:]
            elif name == "get":
                rows = [db[args["id"] - 1]]
            else:
                rows = db
            result = deepcopy(rows)
            if rows and name == source and (phase is None or index == phase):
                value = rows[0]["data"]
                if duplicate == "wrapped":
                    value = {"note": value}
                if duplicate == "partial":
                    value = value[:1] if array else value + "-suffix"
                if duplicate == "key":
                    value = {value: "unrelated"}
                result.append({"id": 999, "meta": {"alias": [value]}})
            return {"rows": result}

        sessions(catalog, handle)

    def test_complete_claims_under_an_unmarked_key(self):
        for source, phase in (("put", 0), ("list", None), ("get", None), ("list", 1), ("get", 3)):
            for duplicate in ("exact", "wrapped"):
                for array in (False, True):
                    with self.subTest(source=source, phase=phase, duplicate=duplicate, array=array):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(source, duplicate, array=array, phase=phase)

    def test_partial_sequences_keys_and_substrings_are_not_claims(self):
        for source in ("put", "list", "get"):
            with self.subTest(source=source):
                self.exercise(source, "key")
                self.exercise(source, "partial")
                self.exercise(source, "partial", array=True)
