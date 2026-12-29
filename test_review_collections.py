"""Prove the chain belongs to the observed graph and all three label groups."""
from copy import deepcopy
import unittest

from test_label_alternatives import DIALECTS, STRINGS, choose
from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class CollectionEvidence(unittest.TestCase):
    def graph(self, case, *, wrapped=False):
        writer, reader = tools()
        pair = obj(sourceId=INTEGER, targetId=INTEGER)
        request = obj(pair=pair, weight={"const": 1}) if wrapped else pair
        connect = dict(writer, name="connect", inputSchema=request)
        writes = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                writes.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            edges = deepcopy(writes) if db else []
            journal = deepcopy(edges)
            if case in ("groups", "moved"):
                if phase and case == "moved":
                    edges.clear()
                groups = [{"rows": db, "arcs": edges}, {"arcs": journal}]
                return {"groups": groups[::-1] if phase else groups}
            if case == "split":
                edges = edges[:1]
            if edges and not phase:
                if case == "reversed":
                    edges[0].update(sourceId=2, targetId=1)
                if case == "missing":
                    del edges[0]["weight"]
                if case == "type":
                    edges[0]["weight"] = True
            if phase:
                edges.reverse()
                if case == "reordered":
                    journal.clear()
            if case == "audit":
                return {"nodes": db, "audit": {"events": journal}}
            return {"nodos": db, "aristas": edges, "bitácora": {"peticiones": journal}}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(len(writes), 2)

    def test_secondary_copy_cannot_repair_the_primary_collection(self):
        for case in ("reversed", "split", "missing", "type", "audit"):
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "Directed link"):
                self.graph(case, wrapped=case in ("missing", "type"))

    def test_reordering_and_a_disappearing_log_keep_both_links(self):
        for wrapped in (False, True):
            with self.subTest(wrapped=wrapped):
                self.graph("reordered", wrapped=wrapped)

    def test_same_path_in_a_different_graph_does_not_own_the_chain(self):
        self.graph("groups")
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.graph("moved")

    def test_redundant_options_do_not_spend_the_next_conjuncts_budget(self):
        for dialect, _ in DIALECTS:
            for count in (0, 512):
                choice = {"anyOf": [STRINGS, *([True] * count)]}
                with self.subTest(dialect=dialect, count=count):
                    valid = {"allOf": [choice, {"maxItems": 2}]}
                    invalid = {"allOf": [choice, {"items": {"type": "integer"}}]}
                    self.assertEqual(choose(dialect, valid), "tags")
                    self.assertEqual(choose(dialect, invalid), "categories")
