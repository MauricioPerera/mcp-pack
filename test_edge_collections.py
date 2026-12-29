"""The observed graph must keep both its owners and the original edge collection."""
from copy import deepcopy
import unittest

from test_parent_identities import sessions
from test_persistence import tools


class EdgeCollections(unittest.TestCase):
    def exercise(self, *, names=False, fault=None, at=1, nested=False, journal=False):
        writer, reader = tools()
        start, end = ("from", "to") if names else ("sourceId", "targetId")
        kind = {"type": "string" if names else "integer"}
        connect = dict(writer, name="connect", inputSchema={"type": "object",
                       "required": [start, end], "properties": {start: kind, end: kind}})
        self.links = []

        def handler(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                self.links.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            nodes, edges = deepcopy(db), deepcopy(self.links) if db else []
            archive = deepcopy(edges) if journal else []
            if nodes and at == phase:
                if fault == "duplicate":
                    nodes.append({"id": 99, "data": nodes[0]["data"], start: 98, end: 99})
                if fault == "decorated" and edges:
                    edges[0].update(id=99, data=nodes[0]["data"])
                if fault == "renamed" and edges:
                    edges[0].update(id=99, value=nodes[0]["data"])
                if fault in ("missing", "reversed", "relocated") and edges:
                    archive = deepcopy(edges)
                    if fault == "reversed":
                        edges[0][start], edges[0][end] = edges[0][end], edges[0][start]
                    else:
                        edges = []
                if fault == "reordered":
                    edges.reverse()
                    for edge in edges:
                        edge.update(id=33, data="separate information")
            graph = {"nodes": nodes, "arcs": edges} if nested else {"nodes": nodes, "edges": edges}
            result = {"graph": graph} if nested else graph
            if fault == "relocated" and at == phase:
                result["mirror"] = archive
            else:
                result["audit"] = {"operations": archive}
            return result

        probe, _ = sessions([writer, reader, connect], handler)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(len(self.links), 2)

    def test_duplicate_node_with_endpoints_stops_before_connection(self):
        for names in (True, False):
            with self.subTest(names=names):
                with self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(names=names, fault="duplicate", at=0)
                self.assertEqual(self.links, [])

    def test_link_cannot_claim_the_same_marker_outside_its_endpoints(self):
        for fault in ("decorated", "renamed"):
            for names in (True, False):
                with self.subTest(names=names, fault=fault), self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(names=names, fault=fault)

    def test_restart_and_recovery_keep_the_original_collection(self):
        for fault in ("missing", "reversed", "relocated"):
            for phase in (1, 3):
                for nested in (True, False):
                    with self.subTest(fault=fault, phase=phase, nested=nested):
                        with self.assertRaisesRegex(ValueError, "Directed link"):
                            self.exercise(fault=fault, at=phase, nested=nested, names=nested)

    def test_a_journal_present_since_creation_cannot_prove_a_lost_link(self):
        for phase in (0, 1, 3):
            with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, "Directed link"):
                self.exercise(fault="reversed", at=phase, journal=True)

    def test_reordering_and_independent_metadata_are_allowed(self):
        for names in (True, False):
            for journal in (True, False):
                with self.subTest(names=names, journal=journal):
                    self.exercise(names=names, nested=True, fault="reordered", journal=journal)
