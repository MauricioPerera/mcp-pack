"""Directed writes need new, independent evidence of the complete message."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from types import SimpleNamespace
import unittest

from automation import verify_native
from automation.records import Records
from automation.tool_schemas import schema_json, schemas
from test_persistence import tools


def obj(**fields):
    return {"type": "object", "properties": fields, "required": list(fields)}


class ReviewEdges(unittest.TestCase):
    def exercise(self, fault=None, *, nested=False, values=False, template=False, phase=1):
        writer, reader = tools()
        integer = {"type": "integer"}
        writer["outputSchema"] = obj(id=integer)
        chain = [{"sourceId": i, "targetId": i + 1} for i in (1, 2)]
        if template:
            writer["inputSchema"] = obj(data={"type": "string"}, template={"const": chain})
        ends = (obj(source={"type": "string"}, target={"type": "string"}) if values
                else obj(sourceId=integer, targetId=integer))
        request = obj(edge=ends, weight={"const": 0.1}, flags={"const": [1, False]}) if nested else ends
        connect = dict(name="connect", annotations=writer["annotations"], inputSchema=request)
        catalog = [writer, reader, connect]
        probe_catalog = schema_json(json.dumps(catalog))
        probe = Records(probe_catalog)
        self.assertEqual(probe.mode, "directed")
        self.completed, self.sent = [], []
        stores = {"original": [], "empty": []}

        def handle(name, args):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"id": len(db)}
            if name == "connect":
                self.sent.append(args)
                return {"ok": True}
            self.assertEqual(name, "list")
            nodes, edges = deepcopy(db), deepcopy(self.sent) if db else []
            if fault in ("drop", "late-template"):
                edges = []
            if fault == "late-template" and not self.sent:
                for row in nodes:
                    row.pop("template")
            if fault == "existing" and len(db) == 3 or fault == "premature" and self.sent and db:
                edges = deepcopy(chain)
            if fault == "leak" and folder == "empty":
                edges = deepcopy(chain)
            if current == phase and edges and nodes:
                if fault == "weight":
                    edges[0]["weight"] = "CHANGED"
                if fault == "missing":
                    edges[1].pop("weight")
                if fault == "moved":
                    edges[0]["other"] = edges[0].pop("edge")
                if fault == "bool":
                    edges[1]["flags"] = [True, False]
                if fault == "reverse":
                    edges[1].update(sourceId=3, targetId=2)
                if fault == "hidden":
                    row = edges[0]["edge"] if nested else edges[0]
                    row["related"] = [{"history": [{"id": 777, "data": nodes[0]["data"]}]}]
                if fault == "metadata":
                    row = edges[0]["edge"] if nested else edges[0]
                    row["audit"] = {"id": 777, "data": "independent"}
            return {"nodes": nodes, "edges": edges}

        def responses():
            yield json.dumps(dict(jsonrpc="2.0", id=1, result=dict(protocolVersion="v", capabilities={"tools": {}})))
            yield json.dumps(dict(jsonrpc="2.0", id=2, result={"tools": catalog}))
            for seq in range(3, 44):
                message = json.loads(stream.getvalue().splitlines()[-1])
                self.assertEqual((message["id"], message["method"]), (seq, "tools/call"))
                params = message["params"]
                reply = {"content": [], "structuredContent": handle(params["name"], params["arguments"])}
                line = json.dumps(dict(jsonrpc="2.0", id=seq, result=reply))
                yield line.replace('"CHANGED"', '0.1000000000000000001')

        def checked(invoke, found, resources):
            probe.check_live(found)
            callback(invoke, resources)

        with redirect_stdout(io.StringIO()):
            for current, (callback, folder) in enumerate(probe.sessions()):
                db = stores[folder]
                stream = io.StringIO()
                peer = SimpleNamespace(stdin=stream, stdout=responses())
                verify_native.session(peer, "v", "persistence", expected=schemas(probe_catalog), probe=checked)
                self.completed.append(callback.__name__)
        self.assertEqual(self.completed, ["write", "reopen", "control", "recover"])
        if values:
            chain = [{"source": a["data"], "target": b["data"]} for a, b in zip(db, db[1:])]
        if nested:
            chain = [dict(edge=row, weight=0.1, flags=[1, False]) for row in chain]
        self.assertEqual(self.sent, chain)
        self.assertEqual(len(probe.links), 2)

    def test_template_is_never_independent_evidence(self):
        for fault in ("drop", "late-template"):
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, "Directed link"):
                self.exercise(fault, template=True)
        self.exercise(template=True)

    def test_each_write_requires_a_new_link(self):
        for fault in ("drop", "existing", "premature"):
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, "Directed link"):
                self.exercise(fault)

    def test_whole_nested_message_survives_restart_and_recovery(self):
        for fault in ("weight", "missing", "moved", "bool"):
            for phase in (1, 3):
                with self.subTest(fault=fault, phase=phase):
                    with self.assertRaisesRegex(ValueError, "Directed link"):
                        self.exercise(fault, nested=True, phase=phase)
                    self.assertEqual(len(self.completed), phase)

    def test_conflicting_owner_inside_an_edge(self):
        for nested in (False, True):
            for values in (False, True):
                with self.subTest(nested=nested, values=values):
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise("hidden", nested=nested, values=values)
                    self.assertEqual(self.completed, ["write"])
                    self.exercise("metadata", nested=nested, values=values)

    def test_direction_and_empty_store(self):
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.exercise("reverse")
        with self.assertRaisesRegex(ValueError, "empty storage"):
            self.exercise("leak")
        self.assertEqual(self.completed, ["write", "reopen"])
