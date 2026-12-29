"""A chain belongs to one concrete collection. Only scalar endpoints can echo its nodes."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_persistence import tools


class LinkContainers(unittest.TestCase):
    def graph(self, fault=None, *, at=1, named=True, labels=False, grouped=False):
        writer, reader = tools()
        fields = obj(source=TEXT, target=TEXT) if labels else obj(sourceId=INTEGER, targetId=INTEGER)
        connect = dict(writer, name="connect", inputSchema=fields)
        writes = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                writes.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            rows, edges = deepcopy(db), deepcopy(writes) if db else []
            left, right = {"edges": edges}, {"edges": []}
            if named:
                left["id"], right["id"] = "one", "two"
            if rows and phase == at:
                if fault == "split" and len(edges) == 2:
                    right["edges"].append(edges.pop())
                if fault == "move":
                    left["edges"], right["edges"] = [], edges
                if fault in ("object", "array"):
                    extra = dict(rows[0], id=55)
                    start, end = fields["required"]
                    rows.append({start: extra, end: 2} if fault == "object" else {start: 1, end: [extra]})
            if grouped:
                left["rows"], right["rows"], rows = rows[:2], rows[2:], []
            groups = [left, right]
            if phase:
                groups.reverse()
                edges.reverse()
            return {"rows": rows, "collections": groups}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual((probe.mode, len(writes)), ("directed", 2))

    def test_split_across_equal_depth_groups(self):
        for at in (0, 1, 3):
            for named in (True, False):
                for grouped in (True, False):
                    with self.subTest(at=at, named=named, grouped=grouped):
                        with self.assertRaisesRegex(ValueError, "Directed link"):
                            self.graph("split", at=at, named=named, grouped=grouped)

    def test_moving_the_whole_chain_to_another_named_group(self):
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.graph("move")

    def test_moving_anonymous_links_away_from_their_owners(self):
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.graph("move", named=False, grouped=True)

    def test_reordered_groups_rows_and_scalar_endpoints(self):
        for named in (True, False):
            for labels in (True, False):
                with self.subTest(named=named, labels=labels):
                    self.graph(named=named, labels=labels)
                    self.graph(named=named, labels=labels, grouped=True)

    def test_endpoint_cannot_conceal_a_second_marker_owner(self):
        for fault in ("object", "array"):
            for at in (0, 1, 3):
                for labels in (True, False):
                    with self.subTest(fault=fault, at=at, labels=labels):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.graph(fault, at=at, labels=labels)
