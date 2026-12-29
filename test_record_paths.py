"""A persisted value may itself hold identifiers and nested arrays."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_effective_labels import STRINGS
from test_record_identity import lookup_tools


VALUE = {"type": "object", "required": ["id", "text"],
         "properties": {"id": {"const": 47}, "text": {"type": "string"}}}


class RecordPaths(unittest.TestCase):
    def sessions(self, schema=None, *, created="id", misplaced=None):
        tools = lookup_tools()
        if schema:
            tools[0]["inputSchema"]["properties"]["data"] = schema
        probe = Records(tools)
        stores = {"original": [], "empty": []}
        lookups = []

        def result(row, source):
            if misplaced == source:
                return {"id": row["id"], "data": "other", "rows": [row["data"]]}
            return deepcopy(row)

        def invoke(name, args):
            if name == "put":
                row = dict(args, id=len(db) + 1)
                db.append(row)
                data = {"id": row["id"]} if created == "id" else result(row, name)
            elif name == "get":
                lookups.append(args["id"])
                data = result(db[args["id"] - 1], name)
            else:
                self.assertEqual(name, "list")
                data = {"rows": [result(row, name) for row in db]}
            return {"content": [], "structuredContent": data}

        with redirect_stdout(io.StringIO()):
            for callback, folder in probe.sessions():
                db = stores[folder]
                probe.check_live(deepcopy(tools))
                callback(invoke)
        self.assertEqual(lookups, [1, 2, 3] * 3)
        self.assertEqual(len(probe.snapshots), 3)
        self.assertEqual(stores["empty"], [])

    def test_array_outside_the_input_does_not_prove_identity(self):
        for source in ("put", "list", "get"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "identity"):
                self.sessions(created="row", misplaced=source)

    def test_input_id_never_replaces_the_record_id(self):
        for value in (VALUE, {"type": "array", "items": VALUE}):
            for created in ("id", "row"):
                with self.subTest(value=value, created=created):
                    self.sessions(value, created=created)

    def test_unusable_extensions_do_not_hide_working_label_branches(self):
        for bad in ({"type": "nonsense"}, {"$schema": 42},
                    {"type": "array", "items": {"pattern": "["}}):
            for alternative in (True, False):
                catalog = lookup_tools()
                schema = catalog[0]["inputSchema"]
                schema["x-bad"] = bad
                branches = [True, {"$ref": "#/x-bad"}]
                if alternative:
                    branches.append(STRINGS)
                schema["properties"].update(tags={"anyOf": branches}, categories=STRINGS)
                with self.subTest(bad=bad, alternative=alternative):
                    self.assertEqual(Records(catalog).tag, "tags" if alternative else "categories")
