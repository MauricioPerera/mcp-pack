import io
import json
from types import SimpleNamespace
import unittest

from automation.generated import cases, check_result, exercise
from automation.verify_native import session


def tool(properties, **extra):
    return {"name": "lookup", "annotations": {"readOnlyHint": True},
            "inputSchema": {"type": "object", "properties": properties,
                            "required": list(properties), "additionalProperties": False}, **extra}


class GeneratedTests(unittest.TestCase):
    def test_lookup_binds_generated_id(self):
        read = tool({"record_id": {"type": "integer"}})
        write = tool({}, name="write", annotations={"readOnlyHint": False,
                     "destructiveHint": False, "openWorldHint": False})
        calls = []

        def invoke(name, args):
            calls.append((name, args))
            return {"content": [], "structuredContent": {"id": 57}}

        exercise([read, write], invoke)
        self.assertEqual(calls, [("write", {}), ("lookup", {"record_id": 57})])

    def test_nested(self):
        spec = tool({"a": {"$ref": "#/$defs/x"}, "b": {"enum": ["one", "two"]},
                     "c": {"type": "array", "items": {"const": 4}},
                     "d": {"type": "integer", "minimum": 10, "multipleOf": 3}})
        spec["inputSchema"]["$defs"] = {"x": {"type": "object", "required": ["ok"],
                                              "properties": {"ok": {"type": "boolean"}}}}
        examples, _ = cases(spec)
        self.assertEqual(examples[0], {"a": {"ok": False}, "b": "one", "c": [4], "d": 12})
        self.assertEqual(examples[1]["b"], "two")
        self.assertEqual(examples, cases(spec)[0])

    def test_skip(self):
        for hints in ({}, {"destructiveHint": True}, {"readOnlyHint": True, "openWorldHint": True}):
            self.assertEqual(cases(tool({}, annotations=hints))[0], [])
        for props in [{"token": {"type": "string"}}, {"a": {"type": "string", "pattern": "^Z$"}},
                      {"a": {"$ref": "#"}}, {"a": {"type": "array", "minItems": 2000}}]:
            self.assertEqual(cases(tool(props))[0], [])

    def test_output_contract(self):
        spec = tool({}, outputSchema={"type": "object", "required": ["n"],
                                      "properties": {"n": {"type": "integer"}}})
        good = {"content": [], "structuredContent": {"n": 2}}
        self.assertEqual(exercise([spec], lambda *_: good), (1, 1))
        for reply in [dict(good, isError=True), dict(good, structuredContent={"n": "2"}),
                      {"content": []}, dict(good, content=[{"type": "text"}])]:
            with self.assertRaises(ValueError):
                check_result(spec, reply)

    def test_unseen_server(self):
        spec = tool({"value": {"type": "integer", "minimum": 3}},
                    annotations={"openWorldHint": False, "destructiveHint": False})
        results = [{"protocolVersion": "v", "capabilities": {"tools": {}}},
                   {"tools": [spec]}, {"content": [{"type": "text", "text": "ok"}]},
                   {"isError": True, "content": [{"type": "text", "text": "Unknown tool"}]}]
        def run():
            lines = [json.dumps(dict(jsonrpc="2.0", id=i, result=r))
                     for i, r in enumerate(results, 1)]
            proc = SimpleNamespace(stdout=iter(lines), stdin=io.StringIO())
            session(proc, "v", "generated")
            return [json.loads(line) for line in proc.stdin.getvalue().splitlines()]
        calls = run()
        self.assertEqual(calls[-2]["params"], {"name": "lookup", "arguments": {"value": 3}})
        results[-1] = {"content": []}
        with self.assertRaisesRegex(ValueError, "unknown tool"):
            run()
