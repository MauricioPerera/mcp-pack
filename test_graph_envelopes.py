"""Graph identity belongs to each enclosing object, even across wrapper keys."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class GraphEnvelopes(unittest.TestCase):
    def exercise(self, shape, change=None, at=1):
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
            self.assertEqual(name, "list")
            edges = deepcopy(links) if db else []
            live = {"id": 42, "name": "live", "edges": edges}
            archive = {"id": 42, "name": "archive", "edges": []}
            if phase == at and len(edges) == 2:
                if change == "move":
                    live["edges"], archive["edges"] = [], edges
                elif change:
                    live[change] = 99 if change == "id" else "archive"
            if phase:
                edges.reverse()
            if shape == "object":
                return {"nodes": db, "graph": live}
            groups = [live, archive]
            if shape == "wrapped":
                groups = [{"id": 5, "view": {"graph": g}} for g in groups]
            return {"nodes": db, "groups": groups[::-1] if phase else groups}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(links, [dict(sourceId=1, targetId=2), dict(sourceId=2, targetId=3)])

    def test_original_graph_can_reorder_its_edges_and_siblings(self):
        for shape in ("object", "array", "wrapped"):
            with self.subTest(shape=shape):
                self.exercise(shape)

    def test_wrappers_do_not_hide_a_move_to_a_graph_with_the_same_id(self):
        for shape in ("array", "wrapped"):
            for phase in (0, 1, 3):
                with self.subTest(shape=shape, phase=phase), self.assertRaisesRegex(ValueError, "Directed link"):
                    self.exercise(shape, "move", phase)

    def test_stable_object_keys_do_not_hide_changed_graph_identity(self):
        for key in ("name", "id"):
            for phase in (0, 1, 3):
                with self.subTest(key=key, phase=phase), self.assertRaisesRegex(ValueError, "Directed link"):
                    self.exercise("object", key, phase)
