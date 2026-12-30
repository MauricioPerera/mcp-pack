"""Bind directed links to the original named graph before considering newer copies."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class GraphLocations(unittest.TestCase):
    def exercise(self, *, mirror=None, fault=None, phase=1, grouped=False):
        writer, reader = tools()
        ends = obj(sourceId=INTEGER, targetId=INTEGER)
        connect = dict(writer, name="connect", inputSchema=ends)
        links = []

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                links.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            edges = deepcopy(links) if db else []
            copied = len(edges) == 2 and (mirror == "always" or mirror == index)
            result = {"nodes": db, "mirror": deepcopy(edges) if copied else []}
            original = {"id": 42, "name": "live", "edges": edges}
            other = {"id": 42, "name": "archive", "edges": []}
            if len(edges) == 2 and index == phase:
                if fault == "move":
                    original["edges"], other["edges"] = [], edges
                if fault == "loss":
                    edges.pop(0)
                if fault == "split":
                    edges.pop()
                if fault == "reverse":
                    edges[0].update(sourceId=2, targetId=1)
            if grouped:
                result["groups"] = [other, original] if index else [original, other]
            else:
                result["graph"] = original
            return result

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual((probe.mode, len(links)), ("directed", 2))

    def test_common_id_cannot_hide_a_change_of_name(self):
        self.exercise(grouped=True)
        for phase in (0, 1, 3):
            with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, "Directed link"):
                self.exercise(grouped=True, fault="move", phase=phase)

    def test_closer_copy_can_appear_and_disappear(self):
        for mirror in ("always", 0, 1, 3):
            for grouped in (False, True):
                with self.subTest(mirror=mirror, grouped=grouped):
                    self.exercise(mirror=mirror, grouped=grouped)

    def test_closer_copy_never_replaces_an_original_link(self):
        for phase in (0, 1, 3):
            for fault in ("loss", "split", "reverse"):
                with self.subTest(phase=phase, fault=fault), self.assertRaisesRegex(ValueError, "Directed link"):
                    self.exercise(mirror=phase, fault=fault, phase=phase)
