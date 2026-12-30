"""An unmarked input field and a listing may have the same name."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class UnmarkedCollections(unittest.TestCase):
    def exercise(self, key, source, *, duplicate=False, identified=True):
        catalog = lookup_tools()
        catalog[0]["inputSchema"] = obj(data=TEXT, meta={"const": {}})
        calls = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1) if identified else args)
                rows = db[-1:]
            elif name == "get":
                calls.append(args["id"])
                rows = [db[args["id"] - 1]]
            else:
                self.assertEqual(name, "list")
                rows = db
            if name != source:
                return {"rows": rows}
            values = deepcopy(rows)
            if values and duplicate:
                values.append({"id": 999, "meta": {"alias": [values[0]["data"]]}})
            return {key: values}

        sessions(catalog, handle)
        self.assertEqual(calls, [1, 2, 3] * 3 if identified else [])

    def test_complete_rows_can_use_a_collection_named_like_either_input(self):
        for key in ("meta", "data", "rows"):
            for identified in (False, True):
                for source in (("put", "list", "get") if identified else ("put", "list")):
                    with self.subTest(key=key, source=source, identified=identified):
                        self.exercise(key, source, identified=identified)

    def test_hidden_duplicate_is_still_a_competing_claim(self):
        for key in ("meta", "data", "rows"):
            for source in ("put", "list", "get"):
                with self.subTest(key=key, source=source), self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(key, source, duplicate=True)
