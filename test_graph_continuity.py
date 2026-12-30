"""Directed writes use the chosen pair and require both arcs in the original graph."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_persistence import tools


class GraphContinuity(unittest.TestCase):
    def pair(self, *, array=False, numeric=False, fault=None):
        writer, reader = tools()
        kind = INTEGER if numeric else TEXT
        defaults = (700, 701) if numeric else ("catalogue", "info")
        audit = obj(sourceId=dict(kind, default=defaults[0]), targetId=dict(kind, default=defaults[1]))
        ends = obj(sourceId=kind, targetId=kind)
        if array:
            ends = {"type": "array", "items": ends}
        connect = dict(writer, name="connect", inputSchema=obj(audit=audit, edge=ends))
        writes = []

        def selected(row):
            return row["edge"][0] if array else row["edge"]

        def handle(db, name, args, phase):
            if name == "put":
                key = len(db) + 1 if numeric else "node-" + str(len(db) + 1)
                db.append(dict(args, id=key))
                return {"id": key}
            if name == "connect":
                writes.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            observed = deepcopy(writes) if db else []
            if observed and phase:
                row = selected(observed[0])
                if fault == "reverse":
                    row["sourceId"], row["targetId"] = row["targetId"], row["sourceId"]
                if fault == "metadata":
                    row["created"] = True
                if fault == "tamper":
                    observed[0]["audit"]["targetId"] = "changed"
            return {"nodes": db, "connections": observed}

        probe, db = sessions([writer, reader, connect], handle)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual([selected(w) for w in writes],
                         [dict(sourceId=a["id"], targetId=b["id"]) for a, b in zip(db, db[1:])])
        self.assertEqual([w["audit"] for w in writes],
                         [dict(sourceId=defaults[0], targetId=defaults[1])] * 2)

    def test_earlier_identical_keys_do_not_redirect_the_write(self):
        for array in (False, True):
            for numeric in (False, True):
                with self.subTest(array=array, numeric=numeric):
                    self.pair(array=array, numeric=numeric)

    def test_only_the_selected_edge_may_gain_metadata(self):
        for array in (False, True):
            with self.subTest(array=array):
                self.pair(array=array, fault="metadata")
                for fault in ("reverse", "tamper"):
                    with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, "Directed link"):
                        self.pair(array=array, fault=fault)

    def graph(self, key, *, keep=2, late=2, drop=False, reverse=False):
        writer, reader = tools()
        connect = dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER))
        arcs = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                arcs.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            edges = deepcopy(arcs) if db else []
            main, mirror = {"arcs": edges}, {"arcs": edges[:late]}
            if key:
                main[key], mirror[key] = "main", "copy"
            graphs = [main]
            if len(edges) == 2:
                main["arcs"] = edges[:keep]
                if not drop or not phase:
                    graphs.append(mirror)
            if bool(phase) != reverse:
                graphs.reverse()
                for graph in graphs:
                    graph["arcs"].reverse()
            return {"nodes": db, "graphs": graphs}

        probe, _ = sessions([writer, reader, connect], handle)
        self.assertEqual((probe.mode, len(arcs)), ("directed", 2))

    def test_late_copy_cannot_finish_the_chain(self):
        for key in (None, "uuid", "id"):
            for reverse in (False, True):
                with self.subTest(key=key, reverse=reverse), self.assertRaisesRegex(ValueError, "Directed link"):
                    self.graph(key, keep=1, reverse=reverse)

    def test_the_whole_chain_cannot_move_to_a_new_uuid(self):
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.graph("uuid", keep=0)

    def test_reordering_and_loss_of_a_redundant_copy_are_harmless(self):
        for key in (None, "uuid", "id"):
            for drop in (False, True):
                with self.subTest(key=key, drop=drop):
                    self.graph(key, drop=drop)
        self.graph("uuid", late=1)
