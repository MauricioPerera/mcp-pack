"""The same graph key can label distinct sets of observed nodes."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class GraphPeers(unittest.TestCase):
    def exercise(self, keys, move=None, *, wrapped=False):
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
            left, right = db[:2], db[2:]
            if phase:
                edges.reverse()
                left.reverse()
            main = dict(keys, nodes=left, edges=edges)
            other = dict(keys, nodes=right, edges=[])
            if move == phase and len(edges) == 2:
                main["edges"], other["edges"] = [], edges
            groups = [other, main] if phase else [main, other]
            if wrapped:
                groups = [{"id": 5, "graph": graph} for graph in groups]
            return {"groups": groups}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(links, [dict(sourceId=1, targetId=2), dict(sourceId=2, targetId=3)])

    def test_equal_keys_do_not_allow_the_links_to_change_graphs(self):
        for phase in (0, 1, 3):
            for keys in ({"id": 42}, {"name": "shared", "graphId": "g"}, {}):
                for wrapped in (False, True):
                    with self.subTest(phase=phase, keys=keys, wrapped=wrapped):
                        with self.assertRaisesRegex(ValueError, "Directed link"):
                            self.exercise(keys, phase, wrapped=wrapped)

    def test_graphs_edges_and_nodes_can_reorder(self):
        for keys in ({"id": 42}, {"name": "shared", "graphId": "g"}, {}):
            for wrapped in (False, True):
                with self.subTest(keys=keys, wrapped=wrapped):
                    self.exercise(keys, wrapped=wrapped)
