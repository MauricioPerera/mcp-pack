"""A collection can reuse an empty field name without losing row boundaries."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class CollectionClaims(unittest.TestCase):
    def exercise(self, source, shape, *, copy=None, multiple=False, phase=None, field="meta"):
        catalog = lookup_tools()[:2 if shape == "scalar" else 3]
        fields = {"data": TEXT, field: {"const": {}}}
        if multiple:
            fields["title"] = TEXT
        catalog[0]["inputSchema"] = obj(**fields)
        calls = []

        def handle(db, name, args, index):
            if name == "put":
                if multiple:
                    self.assertEqual(args["data"], args["title"])
                db.append(args["data"] if shape == "scalar" else dict(args, id=len(db) + 1))
                rows = db[-1:]
            elif name == "get":
                calls.append(args["id"])
                rows = [db[args["id"] - 1]]
            else:
                self.assertEqual(name, "list")
                rows = list(db)
            if source != name:
                return {"rows": rows}
            values = deepcopy(rows)
            if copy and rows and (phase is None or phase == index):
                token = rows[0] if shape == "scalar" else rows[0]["data"]
                other = token + "-more" if copy == "prefix" else token
                if shape == "scalar":
                    values.append(other)
                else:
                    twin = {"data": "other", "extra": [{"alias": [other]}]}
                    if multiple:
                        twin["title"] = "another"
                    if copy == "key":
                        twin["extra"] = [{token: "other"}]
                    values.append(twin)
            if shape == "group":
                return {"groups": [{"id": 42, "name": "live", field: values}]}
            return {field if shape == "scalar" else "rows": values}

        sessions(catalog, handle)
        self.assertEqual(calls, [] if shape == "scalar" else [1, 2, 3] * 3)

    def test_anonymous_rows_claim_exact_copies_in_metadata(self):
        for source, phase in (("put", 0), ("list", None), ("get", None), ("list", 1), ("get", 3)):
            for multiple in (False, True):
                with self.subTest(source=source, phase=phase, multiple=multiple):
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise(source, "rows", copy="exact", multiple=multiple, phase=phase)

    def test_keys_and_prefixes_in_anonymous_metadata_are_unrelated(self):
        for source in ("put", "list", "get"):
            for copy in ("prefix", "key"):
                with self.subTest(source=source, copy=copy):
                    self.exercise(source, "rows", copy=copy, multiple=True)

    def test_a_named_identified_group_can_contain_complete_rows(self):
        for source in ("put", "list", "get"):
            for field in ("meta", "details"):
                with self.subTest(source=source, field=field):
                    self.exercise(source, "group", field=field)
                    self.exercise(source, "group", copy="prefix", multiple=True, field=field)
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise(source, "group", copy="exact", field=field)

    def test_scalar_collections_count_each_exact_row_once(self):
        for source in ("put", "list"):
            for field in ("meta", "details"):
                with self.subTest(source=source, field=field):
                    self.exercise(source, "scalar", field=field)
                    self.exercise(source, "scalar", copy="prefix", field=field)
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise(source, "scalar", copy="exact", field=field)
