"""Claims can be added even inside a field that carried no marker."""
from copy import deepcopy
import unittest

from test_parent_identities import sessions
from test_record_identity import lookup_tools


class MarkerDescendants(unittest.TestCase):
    def exercise(self, location, source, *, identified=True, unrelated=False, phase=None):
        catalog = lookup_tools()
        schema = catalog[0]["inputSchema"]
        schema["required"].append("meta")
        meta = {"type": "object", "properties": {"id": {"const": 47}}, "required": ["id"]}
        schema["properties"]["meta"] = {"type": "array", "items": meta}
        data = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}
        schema["properties"]["data"] = data
        queries = []

        def handler(db, name, args, index):
            def observe(row):
                copy = deepcopy(row)
                if name == source and (phase is None or phase == index):
                    other = {"data": {"text": "unrelated"} if unrelated else deepcopy(row["data"])}
                    if identified:
                        other["id"] = row["id"] + 100
                    target = copy["meta"][0] if location == "meta" else copy["data"]
                    target["extra"] = {"rows": [other]}
                return copy

            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return observe(db[-1])
            if name == "get":
                queries.append(args["id"])
                return observe(db[args["id"] - 1])
            self.assertEqual(name, "list")
            return {"rows": [observe(r) for r in db]}

        sessions(catalog, handler)
        self.assertEqual(queries, [1, 2, 3] * 3)

    def test_added_claim_in_marked_or_unmarked_argument(self):
        for location in ("data", "meta"):
            for identified in (True, False):
                for source in ("put", "list", "get"):
                    with self.subTest(location=location, identified=identified, source=source):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(location, source, identified=identified)

    def test_late_claims_are_checked_before_comparing_snapshots(self):
        for phase, source in ((1, "get"), (3, "list")):
            with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise("meta", source, phase=phase)

    def test_input_ids_and_unrelated_extra_rows_are_legal(self):
        for location in ("meta", "data"):
            with self.subTest(location=location):
                self.exercise(location, "list", unrelated=True)
