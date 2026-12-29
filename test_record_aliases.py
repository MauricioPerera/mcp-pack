"""An unchanged generic ID must not conceal a changed record ID."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_record_identity import lookup_tools


class RecordAliases(unittest.TestCase):
    def sessions(self, alias, *, bare=False, lookup=False, wrapped=False, change=None):
        catalog = lookup_tools()
        if lookup:
            catalog[-1]["inputSchema"] = {"type": "object", "required": [alias],
                                          "properties": {alias: {"type": "integer"}}}
        else:
            catalog.pop()
        probe = Records(catalog)
        stores = {"original": [], "empty": []}
        queries = []

        def invoke(name, args):
            if name == "put":
                ids = {alias: len(db) + 101}
                if not wrapped:
                    ids["id"] = len(db) + 1
                row = {**args, **ids}
                db.append(row)
                result = ids if bare else row
                if wrapped:
                    result = {"id": 47, "record": result}
            elif name == "get":
                queries.append(args[alias])
                result = db[args[alias] - 101]
            else:
                self.assertEqual(name, "list")
                rows = deepcopy(db)
                if change and rows:
                    rows[0][change] += 1000
                result = {"rows": rows}
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for step, folder in probe.sessions():
                db = stores[folder]
                probe.check_live(deepcopy(catalog))
                step(invoke)
        self.assertEqual(queries, [101, 102, 103] * 3 if lookup else [])
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)

    def test_each_id_returned_in_the_same_row_must_be_stable(self):
        for alias in ("record_id", "recordId"):
            for bare in (False, True):
                for key in ("id", alias):
                    with self.subTest(alias=alias, bare=bare, key=key):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.sessions(alias, bare=bare, change=key)

    def test_lookup_key_wins_and_envelope_metadata_is_separate(self):
        for alias in ("record_id", "recordId"):
            for lookup in (False, True):
                with self.subTest(alias=alias, lookup=lookup):
                    self.sessions(alias, lookup=lookup)
                    self.sessions(alias, lookup=lookup, wrapped=True)
