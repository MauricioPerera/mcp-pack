"""A live session must retain its effects and prove one identity per record."""
from contextlib import redirect_stdout
from copy import deepcopy
from decimal import Decimal
import io
import unittest

from automation.records import Records
from test_persistence import tools


def lookup_tools():
    writer, reader = tools()
    lookup = dict(reader, name="get", inputSchema={"type": "object", "required": ["id"],
                                                   "properties": {"id": {"type": "integer"}}})
    return [writer, reader, lookup]


class RecordIdentity(unittest.TestCase):
    def test_effect_types_must_match_before_first_call(self):
        for tool, key, drift in ((0, "openWorldHint", 0), (0, "destructiveHint", 0),
                                 (0, "readOnlyHint", 0), (1, "readOnlyHint", 1),
                                 (2, "readOnlyHint", 1), (0, "openWorldHint", True)):
            with self.subTest(tool=tool, key=key, drift=drift):
                original = lookup_tools()
                probe = Records(original)
                probe.check_live(deepcopy(original))
                live = deepcopy(original)
                live[tool]["annotations"][key] = drift
                with self.assertRaises(ValueError):
                    probe.check_live(live)

    def test_edge_effects_are_checked_too(self):
        writer, reader = tools()
        edge = dict(deepcopy(writer), name="connect", inputSchema={"type": "object",
                    "required": ["source", "target"],
                    "properties": {k: {"type": "string"} for k in ("source", "target")}})
        original = [writer, reader, edge]
        probe = Records(original)
        self.assertEqual(probe.mode, "directed")
        live = deepcopy(original)
        live[2]["annotations"]["destructiveHint"] = 0
        with self.assertRaises(ValueError):
            probe.check_live(live)

    def run_sessions(self, *, change=None, parent=False, lookup=True):
        catalog = lookup_tools()
        if not lookup:
            catalog.pop()
        if parent:
            catalog[0]["inputSchema"]["properties"]["parent_id"] = {"type": "integer"}
            catalog[0]["outputSchema"] = {"properties": {"id": {"type": "integer"}}}
        probe = Records(catalog)
        self.assertTrue(probe.plan)
        self.assertEqual(bool(probe.lookup), lookup)
        self.assertEqual(bool(probe.parent), parent)
        stores = {"original": [], "empty": []}

        def invoke(name, args):
            if name == "put":
                row = dict(args, id=len(db) + 1)
                db.append(row)
                response = {"id": row["id"]}
            elif name == "get":
                row = db[args["id"] - 1].copy()
                response = change(row) if change else row
            else:
                self.assertEqual(name, "list")
                response = {"rows": [change(r.copy()) if not lookup and change else r for r in db]}
            return {"content": [], "structuredContent": response}

        with redirect_stdout(io.StringIO()):
            for step, folder in probe.sessions():
                db = stores[folder]
                probe.check_live(deepcopy(catalog))
                step(invoke)
        self.assertEqual(len(stores["original"]), 3)
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)

    def test_exact_id_in_its_own_row(self):
        self.run_sessions(change=lambda row: {"rows": [dict(row, id=Decimal(row["id"]))]})
        for wrong in (True, "1", None):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "identity"):
                self.run_sessions(change=lambda row: dict(row, id=wrong) if row["id"] == 1 else row)

    def test_marker_cannot_be_borrowed_from_another_record(self):
        def split(row):
            return {"rows": [{"id": row["id"]}, dict(row, id=1000)]}
        with self.assertRaisesRegex(ValueError, "identity"):
            self.run_sessions(change=split)

    def test_parent_reference_has_a_specific_key_and_type(self):
        for lookup in (False, True):
            with self.subTest(lookup=lookup):
                self.run_sessions(parent=True, lookup=lookup)
            for field in ("boolean", "unrelated"):
                def change(row):
                    if row["id"] == 2:
                        if field == "boolean":
                            row["parent_id"] = True
                        else:
                            row["unrelated"] = row.pop("parent_id")
                    return row

                with self.subTest(lookup=lookup, field=field), self.assertRaisesRegex(ValueError, "parent"):
                    self.run_sessions(change=change, parent=True, lookup=lookup)
