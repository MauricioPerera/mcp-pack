"""Bind each relation to its own typed key, without borrowing envelope IDs."""
from copy import deepcopy
import unittest

from test_parent_identities import sessions
from test_record_identity import lookup_tools
import test_nested_lookups


class RelationBindings(unittest.TestCase):
    def test_only_an_identified_receipt_can_supply_a_nested_key(self):
        query = test_nested_lookups.NestedLookups().exercise
        for key in ("recordId", "record_id"):
            with self.subTest(key=key):
                self.assertEqual(query(key, lambda a: {"id": 47, "record": {key: 101}}), [101])
                for value in query(key, lambda a: {"id": 47, "record": a}):
                    self.assertIn(value, (1, 2))
                for value in query(key, lambda a: {"rows": [{key: 101}, {key: 102}]}):
                    self.assertIn(value, (1, 2))

    def exercise(self, *, duplicate=False):
        writer, reader, get = lookup_tools()
        integer = {"type": "integer"}
        writer["outputSchema"] = {"type": "object", "required": ["id", "recordId"],
                                  "properties": {"id": integer, "recordId": integer}}
        get["inputSchema"] = {"type": "object", "required": ["recordId"],
                              "properties": {"recordId": integer}}
        ends = ["sourceId", "targetId"]
        connect = {"name": "connect", "annotations": deepcopy(writer["annotations"]),
                   "inputSchema": {"type": "object", "required": ends,
                                   "properties": {k: integer for k in ends}}}
        links, queries = [], []

        def handler(db, name, args, phase):
            if name == "put":
                db.append({**args, "id": 1 if duplicate else len(db) + 1, "recordId": len(db) + 101})
                return db[-1]
            if name == "connect":
                links.append((args["sourceId"], args["targetId"]))
                return {"ok": True}
            if name == "get":
                queries.append(args["recordId"])
                return next(row for row in db if row["recordId"] == args["recordId"])
            self.assertEqual(name, "list")
            return {"rows": db, "edges": [dict(zip(ends, pair)) for pair in links] if db else []}

        probe, _ = sessions([writer, reader, get, connect], handler)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(links, [(1, 2), (2, 3)])
        self.assertEqual(queries, [101, 102, 103] * 3)

    def test_numeric_endpoints_are_independent_of_the_lookup(self):
        self.exercise()

    def test_distinct_lookup_ids_cannot_hide_a_repeated_node(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.exercise(duplicate=True)
