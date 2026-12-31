"""The verified endpoint IDs distinguish groups that contain only node references."""
from copy import deepcopy
from decimal import Decimal
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class GraphReferences(unittest.TestCase):
    def exercise(self, kind, *, move=None, wrapped=False, alias="id"):
        writer, reader = tools()
        connect = dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER))
        links = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append({**args, alias: len(db) + 1})
                return db[-1]
            if name == "connect":
                links.append(deepcopy(args))
                return {"ok": True}
            self.assertEqual(name, "list")
            arcs = deepcopy(links) if db else []
            ids = [Decimal(r[alias]) for r in db]
            opposite = [True, "2", 993]
            if kind == "object":
                ids = [{alias: k} for k in ids]
                opposite = [{alias: k} for k in opposite]
            if phase:
                ids.reverse()
                arcs.reverse()
            first = {"name": "same", "id": 91, "members": ids, "arcs": arcs}
            second = {"name": "same", "id": 91, "members": opposite, "arcs": []}
            if phase == move and len(arcs) == 2:
                first["arcs"], second["arcs"] = [], arcs
            peers = [second, first] if phase else [first, second]
            if wrapped:
                peers = [{"container": g} for g in peers]
            return {"rows": db, "groups": peers}

        sessions([writer, reader, connect], handle)
        self.assertEqual(links, [dict(sourceId=1, targetId=2), dict(sourceId=2, targetId=3)])

    def test_references_in_separate_groups_are_not_interchangeable(self):
        for kind in ("object", "scalar"):
            for move in (0, 1, 3):
                for alias in ("id", "recordId"):
                    with self.subTest(kind=kind, move=move, alias=alias):
                        with self.assertRaisesRegex(ValueError, "Directed link"):
                            self.exercise(kind, move=move, alias=alias, wrapped=alias == "recordId")

    def test_groups_their_references_and_connections_can_reorder(self):
        for kind in ("object", "scalar"):
            for alias in ("id", "recordId"):
                with self.subTest(kind=kind, alias=alias):
                    self.exercise(kind, alias=alias, wrapped=alias == "recordId")
