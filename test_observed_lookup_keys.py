"""Resolve query keys from the verified owner, including delayed specific IDs."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class ObservedLookupKeys(unittest.TestCase):
    def exercise(self, timing, *, receipt=False, page=False, key="recordId", broken=None, graph=False):
        writer, reader, lookup = lookup_tools()
        extra = {"page": {"const": 4}} if page else {}
        lookup["inputSchema"] = obj(**{key: INTEGER}, **extra)
        tools = [writer, reader, lookup]
        if graph:
            tools.append(dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER)))
        original = deepcopy(tools)
        calls, links = [], []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"id": len(db)} if receipt else {"ok": True}
            if name == "connect":
                links.append(args)
                return {"ok": True}
            rows = deepcopy(db)
            if timing == "early" or timing == "late" and len(db) == 3:
                for row in rows:
                    row[key] = row["id"] + 100
            if name == "list":
                return {"rows": rows, "links": links if rows else []}
            self.assertEqual(name, "get")
            self.assertNotEqual(phase, 2)
            self.assertEqual(len(rows), 3)
            calls.append((phase, args))
            if phase == broken:
                return {}
            return next((r for r in rows if r.get(key, r["id"]) == args[key]), {})

        start = 1 if timing == "generic" else 101
        expected = [(phase, {key: value, **({"page": 4} if page else {})})
                    for phase in (0, 1, 3) for value in range(start, start + 3)]
        if broken is None:
            sessions(tools, handle)
        else:
            with self.assertRaisesRegex(ValueError, "identity"):
                sessions(tools, handle)
            expected = expected[:next(i for i, call in enumerate(expected) if call[0] == broken) + 1]
        self.assertEqual(calls, expected)
        self.assertEqual(tools, original)
        if graph:
            self.assertEqual(links, [dict(sourceId=1, targetId=2), dict(sourceId=2, targetId=3)])

    def test_unique_generic_key_with_or_without_receipt(self):
        for key in ("recordId", "entry_id", "id"):
            for receipt in (False, True):
                for page in (False, True):
                    with self.subTest(key=key, receipt=receipt, page=page):
                        self.exercise("generic", key=key, receipt=receipt, page=page)

    def test_specific_key_supersedes_generic_before_the_first_lookup(self):
        for timing in ("early", "late"):
            for graph in (False, True):
                for receipt in (False, True):
                    for page in (False, True):
                        with self.subTest(timing=timing, receipt=receipt, graph=graph, page=page):
                            self.exercise(timing, graph=graph, receipt=receipt, page=page)

    def test_a_failed_lookup_is_never_skipped_after_a_bare_acknowledgement(self):
        for timing in ("late", "generic"):
            for phase in (0, 1, 3):
                with self.subTest(timing=timing, phase=phase):
                    self.exercise(timing, page=True, broken=phase)
