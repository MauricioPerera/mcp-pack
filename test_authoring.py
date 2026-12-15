"""Contract validation and real MCP process checks. Standard library only."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from authoring import accept, contract, project


class Authoring(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "demo"
        with redirect_stdout(StringIO()):
            project.init(self.root)
        self.path = self.root / "capabilities.json"
        self.doc, self.pin = contract.load(self.root)
        self.impl = self.root / "implementation.py"

    def save(self):
        self.path.write_text(json.dumps(self.doc, ensure_ascii=False), encoding="utf-8")

    def run_cases(self, *args, **kwargs):
        with redirect_stdout(StringIO()) as stream:
            report = accept.run(self.root, *args, **kwargs)
            self.assertEqual(json.loads(stream.getvalue()), report)
        return report

    def test_init_and_source(self):
        with self.assertRaises(ValueError):
            project.init(self.root)
        self.assertEqual(self.run_cases(self.pin)["passed"], 2)
        self.assertEqual(contract.load(self.root)[1], self.pin)
        self.assertFalse((self.root / "__pycache__").exists())

    def test_validate_never_runs_code_and_pin_fails_closed(self):
        sentinel = self.root / "invoked"
        self.impl.write_text(f"open({str(sentinel)!r}, 'w').close()\n", encoding="utf-8")
        cli = [sys.executable, str(project.ROOT / "pack.py")]
        self.assertEqual(subprocess.check_output(
            [*cli, "validate", str(self.root), "--digest"], text=True).strip(), self.pin)
        self.save()  # Same objects, different bytes.
        for command in ("validate", "test", "build"):
            args = [command, str(self.root), "--contract-sha256", self.pin]
            if command == "build":
                args += ["-o", str(self.root.parent / "bundle")]
            proc = subprocess.run([*cli, *args], capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("SHA-256 mismatch", proc.stderr)
        self.assertFalse(sentinel.exists())

    def test_duplicate_keys_and_non_json_numbers(self):
        for message in ('{"x":3,"x":4}', "Infinity", "-Infinity", "1e999", "NaN"):
            with self.assertRaises(ValueError):
                contract.loads(message)

    def test_schema_and_case_errors(self):
        case = self.doc["acceptance_tests"][0]
        tool = self.doc["tools"][0]
        for change in (
            lambda d: d.update(format="mcp-pack/v100"),
            lambda d: d.update(unexpected=True),
            lambda d: d.update(acceptance_tests=[]),
            lambda d: d["tools"].append(tool),
            lambda d: d["tools"].append(dict(tool, name="uncovered")),
            lambda d: d["acceptance_tests"].append(case),
            lambda d: d["acceptance_tests"][0].update(tool="bogus"),
            lambda d: d["acceptance_tests"][0].update(expected_error={"code": "invalid_input"}),
            lambda d: d["acceptance_tests"][0].pop("expected"),
            lambda d: d["acceptance_tests"][0].update(expected={"text": 1}),
            lambda d: d["acceptance_tests"][0].update(input={"text": "ok", "extra": True}),
            lambda d: d["acceptance_tests"][1].update(input={"text": "ok"}),
            lambda d: d["acceptance_tests"][1].update(expected_error={"code": "exception"}),
            lambda d: d["tools"][0]["inputSchema"].update(oneOf=[]),
            lambda d: d["tools"][0]["inputSchema"].update(required=["typo"]),
            lambda d: d["tools"][0]["inputSchema"].update(additionalProperties=1),
        ):
            doc = deepcopy(self.doc)
            change(doc)
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                contract.validate(doc)

    def test_numeric_bounds_arrays_and_boolean_identity(self):
        schema = {"type": "object", "required": ["xs"], "properties": {
            "xs": {"type": "array", "minItems": 1, "maxItems": 2,
                   "items": {"type": "integer", "minimum": 0, "enum": [0, 2, 4]}}}}
        contract.check_schema(schema, "s")
        for xs in ([], [0, 0, 0], [False], [3], ["2"], [-2], [0.5]):
            with self.assertRaises(ValueError):
                contract.validate_value(schema, {"xs": xs}, "s")
        contract.validate_value(schema, {"xs": [0, 2.0]}, "s")
        self.assertFalse(contract.same({"a": [True]}, {"a": [1]}))
        self.assertTrue(contract.same([2], [2.0]))

    def test_domain_error_is_exact(self):
        self.doc["acceptance_tests"].append({
            "id": "reject", "tool": "echo", "input": {"text": ""},
            "expected_error": {"code": "tool_error", "message": "empty text"}})
        self.save()
        for statement in ('raise ValueError("empty text")', 'raise ValueError("other")',
                          'return {"text": ""}', 'return {"text": 5}'):
            self.impl.write_text('def call(tool, args):\n    if not args["text"]:\n        ' +
                                 statement + "\n    return args\n", encoding="utf-8")
            if statement == 'raise ValueError("empty text")':
                self.assertEqual(self.run_cases()["passed"], 3)
            else:
                with self.assertRaisesRegex(ValueError, "acceptance test"):
                    self.run_cases()

    def test_bad_value_or_invalid_output_fails(self):
        for result in ('{"text":"wrong"}', '{"text": False}', '{"text":"¡Hola!", "id": 0}'):
            self.impl.write_text("def call(tool, args):\n    return " + result, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "acceptance test"):
                self.run_cases(self.pin)

    def test_unresponsive_server_terminated(self):
        self.impl.write_text("def call(tool, args):\n    while True: pass\n", encoding="utf-8")
        with self.assertRaises(TimeoutError):
            self.run_cases(timeout=0.5)


if __name__ == "__main__":
    unittest.main()
