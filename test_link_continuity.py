"""A late mirror cannot relocate the first connection or become mandatory."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class LinkContinuity(unittest.TestCase):
    def graph(self, primary_complete, *, wrapped=False, remove_copy=False):
        writer, reader = tools()
        edge = obj(sourceId=INTEGER, targetId=INTEGER)
        connect = dict(writer, name="connect", inputSchema=obj(pair=edge) if wrapped else edge)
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
            main = {"id": "main", "arcs": edges if primary_complete else edges[:1]}
            # This sibling appears only after the second write. It has never
            # demonstrated that the first connection was stored here.
            groups = [main]
            if len(edges) == 2 and not (phase and remove_copy):
                groups.append({"id": "copy", "arcs": deepcopy(edges)})
            return {"nodes": db, "graphs": groups[::-1] if phase else groups}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual((probe.mode, len(links)), ("directed", 2))

    def test_late_copy_of_first_link_cannot_prove_shared_storage(self):
        for wrapped in (False, True):
            with self.subTest(wrapped=wrapped), self.assertRaisesRegex(ValueError, "Directed link"):
                self.graph(False, wrapped=wrapped)

    def test_disappearing_late_copy_does_not_invalidate_the_original(self):
        for wrapped in (False, True):
            for remove in (False, True):
                with self.subTest(wrapped=wrapped, remove=remove):
                    self.graph(True, wrapped=wrapped, remove_copy=remove)
