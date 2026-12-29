"""The parent key and the lookup key need not name the same identifier."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_record_identity import lookup_tools


def sessions(catalog, handler):
    probe = Records(catalog)
    stores = {"original": [], "empty": []}

    def invoke(name, args):
        result = handler(stores[folder], name, deepcopy(args), phase)
        return {"content": [], "structuredContent": deepcopy(result)}

    with redirect_stdout(io.StringIO()):
        for phase, (step, folder) in enumerate(probe.sessions()):
            probe.check_live(deepcopy(catalog))
            step(invoke)
    if stores["empty"] or len(stores["original"]) != 3 or len(probe.snapshots) != 3:
        raise AssertionError("Incomplete persistence sessions")
    return probe, stores["original"]


class ParentIdentities(unittest.TestCase):
    def exercise(self, alias, *, parent="parent_id", reverse=False, lookup=False,
                 change=None, bare=False, repeat=False):
        writer, reader, get = lookup_tools()
        integer = {"type": "integer"}
        writer["inputSchema"]["properties"][parent] = integer
        keys = [alias, "id"] if reverse else ["id", alias]
        writer["outputSchema"] = {"type": "object", "required": keys,
                                  "properties": {key: integer for key in keys}}
        get["inputSchema"] = {"type": "object", "required": [alias], "properties": {alias: integer}}
        catalog = [writer, reader, get] if lookup else [writer, reader]
        requests = []

        def handler(db, name, args, phase):
            if name == "put":
                ids = {"id": 1 if repeat else len(db) + 1, alias: len(db) + 101}
                db.append({**args, **ids})
                return ids if bare else db[-1]
            if name == "get":
                requests.append(args[alias])
                return next((row for row in db if row[alias] == args[alias]), {})
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if rows and change is not None:
                rows[0][change] += 1000
            return {"rows": rows}

        probe, db = sessions(catalog, handler)
        self.assertEqual(probe.mode, "parent")
        self.assertEqual(requests, [101, 102, 103] * 3 if lookup else [])
        self.assertEqual([row.get(parent) for row in db],
                         [None, 1, 2] if parent == "parent_id" else [None, 101, 102])

    def test_lookup_and_parent_bind_separate_keys(self):
        for key in ("record_id", "recordId"):
            for bare in (False, True):
                with self.subTest(key=key, bare=bare):
                    self.exercise(key, lookup=True, bare=bare)

    def test_exact_parent_key_beats_catalogue_property_order(self):
        for key, field in (("record_id", "parent_record_id"), ("recordId", "parentRecordId")):
            for reverse in (False, True):
                with self.subTest(key=key, reverse=reverse):
                    self.exercise(key, parent=field, reverse=reverse)

    def test_retaining_the_parent_id_cannot_hide_another_changed_id(self):
        for key in ("record_id", "recordId"):
            for bare in (False, True):
                with self.subTest(key=key, bare=bare), self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(key, change=key, bare=bare)

    def test_parent_chain_requires_distinct_parent_keys(self):
        with self.assertRaises(ValueError):
            self.exercise("record_id", repeat=True)
