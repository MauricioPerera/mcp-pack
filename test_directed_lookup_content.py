"""Compare each query's full response, allowing only proven row arrays to reorder."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class DirectedLookupContent(unittest.TestCase):
    def exercise(self, *, graph, field, fault=None, phase=1, nested=False):
        writer, reader, get = lookup_tools()
        tools = [writer, reader, get]
        if graph:
            tools.append(dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER)))
        links, queries = [], []

        def handle(db, name, args, index):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            if name == "connect":
                links.append(args)
                return {"ok": True}
            if name == "list":
                return {"nodes": db, "arcs": links if db else []}
            self.assertEqual(name, "get")
            key = args["id"]
            queries.append((index, key))
            rows = deepcopy(db)
            for row in rows:
                row["chosen"] = row["id"] == key
                row["detail"] = [1, 2]
            left, right, totals = rows[::2], rows[1::2], [1, 2]
            if index == phase and key == 2:
                left.reverse()
                if fault == "identity":
                    left[0]["id"] = 99
                if fault == "own":
                    right[0]["chosen"] = False
                if fault == "other":
                    left[0]["chosen"] = True
                if fault == "totals":
                    totals.reverse()
                if fault == "detail":
                    left[0]["detail"].reverse()
                if fault == "focus":
                    key += 30
            if nested:
                groups = [dict(id="a", rows=left), dict(id="b", rows=right), dict(id="c", rows=totals)]
                return {field: key, "groups": groups[::-1] if index else groups}
            return {field: key, "west": left, "east": right, "totals": totals}

        sessions(tools, handle)
        self.assertEqual(queries, [(i, k) for i in (0, 1, 3) for k in (1, 2, 3)])

    def test_directed_queries_retain_full_content_even_outside_the_owner(self):
        for phase in (1, 3):
            for fault in ("identity", "own", "other", "totals", "detail", "focus"):
                with self.subTest(phase=phase, fault=fault):
                    with self.assertRaisesRegex(ValueError, "changed|identity"):
                        self.exercise(graph=True, field="focus", fault=fault, phase=phase)

    def test_query_key_does_not_pin_the_order_of_a_parallel_collection(self):
        for graph in (False, True):
            for field in ("id", "recordId", "record_id", "focus"):
                for nested in (False, True):
                    with self.subTest(graph=graph, field=field, nested=nested):
                        self.exercise(graph=graph, field=field, nested=nested)

    def test_query_key_and_unrelated_arrays_still_affect_the_digest(self):
        for graph in (False, True):
            for fault in ("focus", "totals", "detail"):
                with self.subTest(graph=graph, fault=fault):
                    with self.assertRaisesRegex(ValueError, "changed|identity"):
                        self.exercise(graph=graph, field="id", fault=fault, nested=True)
