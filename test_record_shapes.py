"""Keep identifiers and typed values within the same observable record."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_effective_labels import STRINGS, labels
from test_numeric_dialects import CURRENT, DRAFT7
from test_record_identity import lookup_tools


class RecordShapes(unittest.TestCase):
    def sessions(self, *, envelope=False, array=False, corrupt=False, ambiguous=False):
        tools = lookup_tools()
        if array:
            tools[0]["inputSchema"]["properties"]["data"] = STRINGS
        probe = Records(tools)
        stores = {"original": [], "empty": []}
        lookups = []

        def visible(row):
            return dict(row, id=100 + row["id"]) if corrupt else row.copy()

        def invoke(name, args):
            if name == "put":
                row = dict(args, id=len(db) + 1)
                db.append(row)
                result = {"record": row.copy()} if envelope else {"id": row["id"]}
                if ambiguous:
                    result["other"] = dict(row, id=20 + row["id"])
            elif name == "get":
                lookups.append(args["id"])
                result = {"record": visible(db[args["id"] - 1])}
            else:
                self.assertEqual(name, "list")
                result = {"rows": [visible(row) for row in db]}
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for callback, folder in probe.sessions():
                db = stores[folder]
                probe.check_live(deepcopy(tools))
                callback(invoke)
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)
        self.assertEqual(lookups, [1, 2, 3] * 3)

    def test_nested_write_identity_survives_restart_and_recovery(self):
        self.sessions(envelope=True)
        with self.assertRaises(ValueError):
            self.sessions(envelope=True, corrupt=True)

    def test_two_nested_rows_with_conflicting_ids_are_ambiguous(self):
        with self.assertRaises(ValueError):
            self.sessions(envelope=True, ambiguous=True)

    def test_array_of_markers_belongs_to_the_row(self):
        self.sessions(array=True)
        with self.assertRaises(ValueError):
            self.sessions(array=True, corrupt=True)

    def test_only_applicable_tuple_constraints_block_shared_labels(self):
        for condition, active, inactive in ((True, "then", "else"), (False, "else", "then")):
            rule = {"prefixItems": [True]}
            with self.subTest(condition=condition):
                field = {**STRINGS, "if": condition, active: rule}
                self.assertEqual(labels(CURRENT, field, fallback=True).tag, "categories")
                self.assertEqual(labels(DRAFT7, field, fallback=True).tag, "tags")
                skipped = {**STRINGS, "if": condition, inactive: rule}
                self.assertEqual(labels(CURRENT, skipped, fallback=True).tag, "tags")
