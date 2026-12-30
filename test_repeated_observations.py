"""Prove each observation on the same read channel, including intermediate writes."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import unittest

from automation.records import Records
from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_persistence import tools


class RepeatedObservations(unittest.TestCase):
    def graph(self, *, phase=None, ordinal=2, fault="drop", channel="list"):
        writer, reader = tools()
        connect = dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER))
        catalog = [writer, reader, connect]
        if channel == "query":
            reader["inputSchema"] = obj(query=TEXT)
        if channel == "other":
            catalog.append(dict(reader, name="fallback"))
        edges, reads = [], []

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                edges.append(args)
                return {"ok": True}
            self.assertIn(name, ("list", "fallback"))
            rows = db
            if channel == "query":
                rows = [row for row in db if row["data"] == args["query"]]
            if channel == "other" and name == "list":
                rows = db[:1]
            arcs = deepcopy(edges) if rows and rows[0] == db[0] and name == "list" else []
            if len(arcs) == 2:
                reads.append(index)
                if index == phase and reads.count(index) == ordinal:
                    if fault == "drop":
                        arcs.clear()
                    elif fault == "first":
                        arcs.pop(0)
                    elif fault == "second":
                        arcs.pop()
                    else:
                        arcs[0].update(sourceId=2, targetId=1)
                elif len(reads) % 2:
                    arcs.reverse()
            return {"rows": rows, "graph": {"id": 42, "name": "live", "edges": arcs}}

        probe, _ = sessions(catalog, handle)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(reads, [i for i in (0, 1, 3) for _ in range(3 if channel == "list" else 1)])

    def test_later_read_cannot_lose_or_reverse_either_link(self):
        for phase in (0, 1, 3):
            for ordinal in (2, 3):
                for fault in ("drop", "first", "second", "reverse"):
                    with self.subTest(phase=phase, ordinal=ordinal, fault=fault):
                        with self.assertRaisesRegex(ValueError, "Directed link"):
                            self.graph(phase=phase, ordinal=ordinal, fault=fault)

    def test_same_reads_allow_reordering_and_other_channels_can_project(self):
        for channel in ("list", "query", "other"):
            with self.subTest(channel=channel):
                self.graph(channel=channel)

    def test_resources_identify_different_projections(self):
        writer, reader = tools()
        connect = dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER))
        probe = Records([writer, reader, connect])
        stores = {"original": {}, "empty": {}}
        edges = []

        def invoke(name, args):
            if name == "put":
                uri = "urn:row:" + str(len(db) + 1)
                db[uri] = dict(args, id=len(db) + 1)
                return {"content": [{"type": "resource_link", "uri": uri, "name": "node"}]}
            if name == "connect":
                edges.append(deepcopy(args))
            return {"content": [], "structuredContent": {"ok": True}}

        def resources(uri=None):
            if uri is None:
                return set(db)
            arcs = edges if uri == "urn:row:1" else []
            return [json.dumps({"rows": [db[uri]], "edges": arcs})]

        with redirect_stdout(io.StringIO()):
            for step, folder in probe.sessions():
                db = stores[folder]
                step(invoke, resources)
        self.assertEqual([item.uri for item in probe.items], list(stores["original"]))
        self.assertEqual(len(edges), 2)

    def test_intermediate_move_is_rejected_before_third_write(self):
        for root in (False, True):
            writes = []

            def handle(db, name, args, phase):
                if name == "put":
                    writes.append(args["data"])
                    db.append(dict(args, id=len(db) + 1))
                    return {"ok": True}
                group = {"name": "archive" if len(db) == 2 else "live",
                         "collectionId": 42, "rows": db}
                return group if root else {"collection": group}

            with self.subTest(root=root):
                with self.assertRaisesRegex(ValueError, "identity"):
                    sessions(tools(), handle)
                self.assertEqual(len(writes), 2)
