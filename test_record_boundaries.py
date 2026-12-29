"""Record boundaries apply inside wrappers and across repeated observations."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_record_identity import lookup_tools
from test_record_paths import VALUE


class RecordBoundaries(unittest.TestCase):
    def run_probe(self, source, transform, *, ids=True, array=False):
        tools = lookup_tools()
        if not ids:
            tools.pop()
        value = {"type": "array", "items": VALUE} if array else VALUE
        tools[0]["inputSchema"]["properties"]["data"] = value
        probe = Records(tools)
        stores = {"empty": [], "original": []}
        seen = []

        def invoke(name, args):
            if name == "put":
                db.append(dict(args, id=len(db) + 1) if ids else deepcopy(args))
                rows = db[-1:]
            elif name == "get":
                seen.append(args["id"])
                rows = [db[args["id"] - 1]]
            else:
                self.assertEqual(name, "list")
                rows = db
            rows = deepcopy(rows)
            if name == source:
                result = transform(rows)
            else:
                result = {"rows": rows} if name == "list" else rows[0]
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for callback, folder in probe.sessions():
                db = stores[folder]
                probe.check_live(deepcopy(tools))
                callback(invoke)
        self.assertEqual(seen, [1, 2, 3] * 3 if ids else [])
        self.assertEqual(len(probe.snapshots), 3)
        self.assertFalse(stores["empty"])

    def test_sibling_record_cannot_hide_behind_a_matching_value(self):
        def duplicate(rows):
            return {"rows": [dict(r, other=dict(r, id=r["id"] + 100)) for r in rows]}

        for source in ("put", "list", "get"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "identity"):
                self.run_probe(source, duplicate)

    def test_no_id_requires_the_whole_value(self):
        def misplaced(rows):
            return {"unrelated": [row["data"]["text"] for row in rows]}

        for source in ("put", "list"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "identity"):
                self.run_probe(source, misplaced, ids=False)

    def test_collection_and_field_can_have_the_same_name(self):
        for source in ("put", "list", "get"):
            for array in (False, True):
                with self.subTest(source=source, array=array):
                    self.run_probe(source, lambda rows: {"data": rows}, array=array)

    def test_an_unrelated_nested_row_is_not_the_missing_value(self):
        def unrelated(rows):
            return {"rows": [{"data": "other", "more": [{"text": r["data"]["text"]}]}
                             for r in rows]}

        for source in ("put", "list"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "identity"):
                self.run_probe(source, unrelated, ids=False)
