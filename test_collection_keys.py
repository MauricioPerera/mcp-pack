"""Stable collection IDs must survive reordering without collapsing distinct graphs."""
from copy import deepcopy
from decimal import Decimal
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class CollectionKeys(unittest.TestCase):
    def graph(self, alias, move, *, values=("main", "copy"), shared=True):
        writer, reader = tools()
        connect = dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER))
        links = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                links.append(args)
                return {"ok": True}
            edges = deepcopy(links) if db else []
            transfer = len(edges) == 2 and phase == move
            common = {"id": 42} if shared else {}
            first = {**common, alias: values[0], "edges": edges[:1] if transfer else edges}
            other = {**common, alias: values[1], "edges": edges if transfer else []}
            return {"nodes": db, "graphs": [other, first] if phase else [first, other]}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual((probe.mode, len(probe.links)), ("directed", 2))

    def test_shared_id_cannot_hide_a_late_copy_or_a_move(self):
        for key in ("graphId", "group_id", "collectionId"):
            for phase in (0, 1, 3):
                with self.subTest(key=key, phase=phase), self.assertRaisesRegex(ValueError, "Directed link"):
                    self.graph(key, phase)

    def test_record_aliases_and_exact_numeric_group_ids(self):
        for key, values in (("recordId", (1, 2)), ("record_id", ("one", "two")), ("uuid", ("a", "b")),
                            ("id", (Decimal("1.1"), Decimal("1.10000000000000001")))):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Directed link"):
                self.graph(key, 1, values=values, shared=False)

    def test_reordering_the_same_groups_is_not_a_move(self):
        for key in ("graph_id", "collectionId", "recordId", "groupId"):
            with self.subTest(key=key):
                self.graph(key, None)
