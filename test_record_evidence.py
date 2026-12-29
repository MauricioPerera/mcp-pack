"""Each read must prove its own row, and each group its actual constraints."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_effective_labels import STRINGS, labels
from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_record_identity import lookup_tools


class RecordEvidence(unittest.TestCase):
    def test_one_nested_value_counts_as_one_node_without_an_id(self):
        writer, reader = tools()
        writer["inputSchema"]["properties"]["data"] = {
            "type": "object", "required": ["text"], "properties": {"text": {"type": "string"}}}
        edge = dict(writer, name="connect", inputSchema={"type": "object",
                    "required": ["source", "target"],
                    "properties": {key: {"type": "string"} for key in ("source", "target")}})
        probe = Records([writer, reader, edge])
        self.assertEqual(probe.mode, "directed")
        stores = {"original": ([], []), "empty": ([], [])}

        def invoke(name, args):
            if name == "put":
                nodes.append(deepcopy(args))
            elif name == "connect":
                edges.append(deepcopy(args))
            return {"content": [], "structuredContent": {"nodes": nodes, "edges": edges}}

        with redirect_stdout(io.StringIO()):
            for step, folder in probe.sessions():
                nodes, edges = stores[folder]
                step(invoke)
            self.assertEqual((len(nodes), len(edges)), (3, 2))
            nodes.append(deepcopy(nodes[0]))
            with self.assertRaises(ValueError):
                probe.recover(invoke)

    def test_get_does_not_erase_contradictory_list_evidence(self):
        for phase in (0, 1, 3):
            catalog = lookup_tools()
            probe = Records(catalog)
            stores = {"original": [], "empty": []}

            def invoke(name, args):
                if name == "put":
                    db.append(dict(args, id=len(db) + 1))
                    result = {"record": db[-1].copy()}
                elif name == "get":
                    result = db[args["id"] - 1].copy()
                else:
                    self.assertEqual(name, "list")
                    rows = list(db)
                    if index == phase and rows:
                        first = rows.pop(0)
                        rows.extend([{"id": first["id"], "data": "other"}, {"data": first["data"]}])
                    result = {"rows": rows}
                return {"content": [], "structuredContent": result}

            with self.subTest(phase=phase), redirect_stdout(io.StringIO()):
                for index, (step, folder) in enumerate(probe.sessions()):
                    db = stores[folder]
                    if index == phase:
                        with self.assertRaisesRegex(ValueError, "identity"):
                            step(invoke)
                        break
                    step(invoke)

    def test_tuple_restriction_can_be_active_for_only_one_group_size(self):
        for op in ("anyOf", "oneOf"):
            short, long = {"maxItems": 1}, {"minItems": 2}
            for rule in (short, long):
                with self.subTest(op=op, rule=rule):
                    rule["prefixItems"] = [True]
                    field = {**STRINGS, op: [short, long]}
                    self.assertEqual(labels(CURRENT, field, fallback=True).tag, "categories")
                    self.assertEqual(labels(DRAFT7, field, fallback=True).tag, "categories")
                    del rule["prefixItems"]
                    self.assertEqual(labels(CURRENT, field, fallback=True).tag, "categories")
