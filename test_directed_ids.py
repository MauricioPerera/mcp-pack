"""Directed ID endpoints must identify three real nodes and two links."""
import unittest

from test_parent_identities import sessions
from test_persistence import tools


class DirectedIds(unittest.TestCase):
    def exercise(self, key, *, duplicate=False, drop=False, bare=False):
        writer, reader = tools()
        string = {"type": "string"}
        writer["outputSchema"] = {"type": "object", "required": [key],
                                  "properties": {key: string}}
        endpoints = ["sourceId", "targetId"]
        edge = dict(writer, name="connect", inputSchema={
            "type": "object", "required": endpoints, "properties": {k: string for k in endpoints}})
        edge.pop("outputSchema")
        links = []

        def handler(db, name, args, phase):
            if name == "put":
                identity = "node-1" if duplicate else "node-" + str(len(db) + 1)
                row = {key: identity, **args}
                db.append(row)
                return {key: identity} if bare else row
            if name == "connect":
                if not drop or not links:
                    links.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            return {"nodes": db, "edges": links if db else []}

        probe, db = sessions([writer, reader, edge], handler)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(links, [{"sourceId": a[key], "targetId": b[key]} for a, b in zip(db, db[1:])])

    def test_real_endpoints_for_each_id_spelling(self):
        for key in ("id", "record_id", "recordId"):
            for bare in (True, False):
                with self.subTest(key=key, bare=bare):
                    self.exercise(key, bare=bare)

    def test_a_single_self_loop_cannot_prove_a_three_node_chain(self):
        for key in ("id", "record_id", "recordId"):
            for drop in (False, True):
                with self.subTest(key=key, drop=drop), self.assertRaises(ValueError):
                    self.exercise(key, duplicate=True, drop=drop)
        with self.assertRaises(ValueError):
            self.exercise("id", drop=True)
