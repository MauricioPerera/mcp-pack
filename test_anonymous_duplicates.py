"""Changed anonymous records cannot claim the marker again under another key."""
from copy import deepcopy
import unittest

from test_owner_identity import TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class AnonymousDuplicates(unittest.TestCase):
    def exercise(self, shape, source, *, duplicate=True, phase=0):
        tools = lookup_tools()
        data = {"type": "array", "minItems": 2, "items": TEXT} if shape == "mixed" else TEXT
        tools[0]["inputSchema"] = obj(data=data, caption=TEXT)
        calls = []

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                rows = db[-1:]
            elif name == "get":
                calls.append(args["id"])
                rows = [db[args["id"] - 1]]
            else:
                self.assertEqual(name, "list")
                rows = list(db)
            rows = deepcopy(rows)
            if rows and name == source and (not duplicate or index == phase):
                token = rows[0]["caption"]
                value = token if duplicate else token + "-other"
                extra = {"caption": "unrelated", "data": "different"}
                if shape == "mixed":
                    self.assertEqual(rows[0]["data"], [token, token])
                    extra["data"] = ["a", "b"]
                if shape in ("nested", "mixed"):
                    extra["notes"] = {"aliases": [value]}
                if shape == "interior":
                    extra["data"] = {"aliases": [value]}
                if shape == "same":
                    extra["data"] = {"nested": {"value": value}}
                if shape == "direct":
                    extra["alias"] = value
                if shape == "array":
                    extra["notes"] = [value]
                rows.append(extra)
            return {"rows": rows}

        if duplicate:
            with self.assertRaisesRegex(ValueError, "identity"):
                sessions(tools, handle)
        else:
            sessions(tools, handle)
            self.assertEqual(calls, [1, 2, 3] * 3)

    def test_exact_values_in_other_fields_or_nested_metadata_count(self):
        for shape in ("direct", "array", "nested", "interior", "same", "mixed"):
            for source, phase in (("put", 0), ("list", 0), ("get", 0), ("list", 1), ("get", 3)):
                with self.subTest(shape=shape, source=source, phase=phase):
                    self.exercise(shape, source, phase=phase)

    def test_prefixes_in_anonymous_records_are_not_copies(self):
        for shape in ("direct", "array", "nested", "interior", "same", "mixed"):
            for source in ("put", "list", "get"):
                with self.subTest(shape=shape, source=source):
                    self.exercise(shape, source, duplicate=False)
