"""Compare directed links with their wire values through the real session parser."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
import json
from types import SimpleNamespace
import unittest

from automation import records, verify_native
from automation.tool_schemas import schema_json, schemas
from test_persistence import tools


class LinkNumbers(unittest.TestCase):
    def run_probe(self, sent, observed, change_at=0, nested=False):
        writer, reader = tools()
        expected = '{"weights":[' + sent + ']}' if nested else sent
        edge = dict(writer, name="connect", inputSchema={
            "type": "object", "required": ["source", "target", "weight"],
            "properties": {"source": {"type": "string"}, "target": {"type": "string"},
                           "weight": {"const": "WEIGHT"}}})
        catalog = json.dumps([writer, reader, edge]).replace('"WEIGHT"', expected)
        items = schema_json(catalog)
        probe = records.Records(items)
        self.assertEqual(probe.mode, "directed")
        stores = {key: {"items": [], "links": []} for key in ("original", "empty")}
        weights = []

        def responses(stream, db, weight):
            yield '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}'
            yield '{"jsonrpc":"2.0","id":2,"result":{"tools":' + catalog + '}}'
            for seq in range(3, 42):
                message = schema_json(stream.getvalue().splitlines()[-1])
                self.assertEqual((message["id"], message["method"]), (seq, "tools/call"))
                name = message["params"]["name"]
                args = message["params"]["arguments"]
                if name == "put":
                    db["items"].append(args)
                elif name == "connect":
                    weights.append(args["weight"])
                    self.assertEqual(args["weight"], schema_json(expected))
                    db["links"].append(dict(args, weight="ECHO"))
                else:
                    self.assertEqual(name, "list")
                result = {"content": [], "structuredContent": db}
                raw = json.dumps(dict(jsonrpc="2.0", id=seq, result=result))
                yield raw.replace('"ECHO"', weight)

        def checked(invoke, found, resources):
            probe.check_live(found)
            callback(invoke, resources)

        self.completed = []
        with redirect_stdout(io.StringIO()):
            for i, (callback, folder) in enumerate(probe.sessions()):
                weight = observed if i >= change_at else sent
                if nested:
                    weight = '{"weights":[' + weight + ']}'
                stream = io.StringIO()
                peer = SimpleNamespace(stdin=stream, stdout=responses(stream, stores[folder], weight))
                verify_native.session(peer, "v", "persistence", expected=schemas(items), probe=checked)
                self.completed.append(callback.__name__)
        self.assertEqual(len(weights), 2)
        self.assertEqual(self.completed, ["write", "reopen", "control", "recover"])

    def test_same_decimal_and_equivalent_spellings(self):
        for value in ("0.1", "0.1000", "1e-1"):
            with self.subTest(value=value):
                self.run_probe("0.1", value)

    def test_binary_neighbour_is_not_the_transmitted_decimal(self):
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.run_probe("0.1", str(Decimal.from_float(0.1)))
        self.assertEqual(self.completed, [])

    def test_nested_weight_and_late_change(self):
        self.run_probe("0.1", "0.10", nested=True)
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.run_probe("0.1", "0.1000000000000000001", change_at=3, nested=True)
        self.assertEqual(self.completed, ["write", "reopen", "control"])

    def test_json_types_and_exact_values(self):
        self.run_probe("0.5", "0.5")
        self.run_probe("9007199254740993.0", "9007199254740993")
        with self.assertRaisesRegex(ValueError, "Directed link"):
            self.run_probe("1", "true")
