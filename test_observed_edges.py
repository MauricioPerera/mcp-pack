"""ID endpoints must be proved by the owner of the marker in storage."""
from copy import deepcopy
import unittest

from test_parent_identities import sessions
from test_record_identity import lookup_tools


class ObservedEdges(unittest.TestCase):
    def exercise(self, key="id", *, numeric=False, receipt=False, query=False,
                 duplicate=False, change=False, omit=False, require_ids=True):
        writer, reader, get = lookup_tools()
        writer.pop("outputSchema", None)
        fields = ["sourceId", "targetId"] if require_ids else ["source", "target"]
        kind = {"type": "integer" if numeric else "string"}
        connect = {"name": "connect", "annotations": deepcopy(writer["annotations"]),
                   "inputSchema": {"type": "object", "required": fields,
                                   "properties": dict.fromkeys(fields, kind)}}
        catalog = [writer, reader, connect]
        if query:
            get["inputSchema"] = {"type": "object", "required": ["recordId"],
                                  "properties": {"recordId": {"type": "integer"}}}
            catalog.append(get)
        self.links, requests = [], []

        def handle(db, name, args, phase):
            if name == "put":
                index = 1 if duplicate else len(db) + 1
                row = dict(args)
                if not omit:
                    row[key] = index if numeric else "row-" + str(index)
                if query:
                    row["recordId"] = len(db) + 101
                db.append(row)
                return {"recordId": row["recordId"]} if receipt else {"ok": True}
            if name == "get":
                requests.append(args["recordId"])
                return db[requests[-1] - 101]
            if name == "connect":
                self.links.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if change and self.links and rows:
                rows[0][key] = "different"
            return {"nodes": rows, "edges": self.links if db else [], "audit": {"id": "request"}}

        probe, db = sessions(catalog, handle)
        self.assertEqual(probe.mode, "directed")
        self.assertEqual(requests, [101, 102, 103] * 3 if query else [])
        field = key if require_ids else "data"
        self.assertEqual(self.links, [dict(zip(fields, [a[field], b[field]])) for a, b in zip(db, db[1:])])

    def test_ack_uses_the_observed_ids_for_all_spellings(self):
        for key in ("id", "record_id", "recordId"):
            for numeric in (True, False):
                with self.subTest(key=key, numeric=numeric):
                    self.exercise(key, numeric=numeric)

    def test_query_alias_does_not_displace_the_node_id(self):
        for receipt in (False, True):
            with self.subTest(receipt=receipt):
                self.exercise(numeric=True, query=True, receipt=receipt)

    def test_unproved_or_repeated_endpoints_stop_before_connect(self):
        for options in ({"omit": True}, {"duplicate": True}):
            with self.subTest(options=options):
                with self.assertRaisesRegex(ValueError, "identity|distinct"):
                    self.exercise(**options)
                self.assertEqual(self.links, [])

    def test_first_observation_cannot_change_after_connection(self):
        with self.assertRaisesRegex(ValueError, "identity"):
            self.exercise(change=True)

    def test_value_endpoints_still_use_the_marker(self):
        self.exercise(omit=True, require_ids=False)
