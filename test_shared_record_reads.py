"""Every equivalent read must agree with all records already witnessed there."""
from collections import Counter
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class SharedRecordReads(unittest.TestCase):
    def exercise(self, *, graph=False, fault=None, phase=0, missing=False):
        writer, reader = tools()
        catalog = [writer, reader]
        if graph:
            catalog.append(dict(writer, name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER)))
        reads, writes, links = Counter(), [], []

        def handle(db, name, args, index):
            if name == "put":
                writes.append(args)
                db.append(dict(args, id=len(db) + 1))
                return db[-1]
            if name == "connect":
                links.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            state = (index, len(db), len(links))
            reads[state] += 1
            rows = deepcopy(db)
            before = state == (0, 2, 0) and reads[state] == 2
            connect = state == (0, 3, 1)
            final = state == (phase, 3, 2 if graph else 0) and reads[state] == 2 + int(not phase and not graph)
            if {"write": before, "connect": connect, "final": final}.get(fault):
                target = 1 if connect else 0
                if missing:
                    rows.pop(target)
                else:
                    rows[target]["id"] += 70
            if reads[state] % 2:
                rows.reverse()
            return {"rows": rows, "arcs": links if db else []}

        if fault is None:
            sessions(catalog, handle)
        else:
            with self.assertRaisesRegex(ValueError, "identity|record|Record"):
                sessions(catalog, handle)
        self.assertEqual(len(writes), 2 if fault == "write" else 3)
        self.assertEqual(len(links), 0 if fault == "write" else 1 if fault == "connect" else 2 if graph else 0)

    def test_before_the_next_operation(self):
        for missing in (False, True):
            for fault, graph in (("write", False), ("write", True), ("connect", True)):
                with self.subTest(missing=missing, fault=fault, graph=graph):
                    self.exercise(graph=graph, fault=fault, missing=missing)

    def test_final_second_read_also_proves_the_first_record(self):
        for graph in (False, True):
            for phase in (0, 1, 3):
                for missing in (False, True):
                    with self.subTest(missing=missing, phase=phase, graph=graph):
                        self.exercise(graph=graph, fault="final", missing=missing, phase=phase)

    def test_reordering_each_time_is_harmless(self):
        for graph in (False, True):
            with self.subTest(graph=graph):
                self.exercise(graph=graph)
