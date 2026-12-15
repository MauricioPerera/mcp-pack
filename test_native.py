import io
import unittest
from pathlib import Path

import publish
from automation.verify_native import check_elf, schemas, session


class NativeTests(unittest.TestCase):
    def test_template_requires_both_jobs_and_same_artifact(self):
        workflow = publish.render("org/name", "a"*40, "", "b"*40)
        self.assertIn("native.yml@" + "b"*40, workflow)
        self.assertIn("TZ: UTC", workflow)
        self.assertIn("needs: [check, build, validate]", workflow)
        self.assertIn("needs.validate.result == 'success'", workflow)
        self.assertEqual(workflow.count("needs.build.outputs.artifact_id"), 2)
        native = (Path(__file__).parent / ".github/workflows/native.yml").read_text(encoding="utf8")
        for arch, runner in (("amd64", "ubuntu-24.04"), ("arm64", "ubuntu-24.04-arm")):
            self.assertIn(f"arch: {arch}\n            runner: {runner}\n", native)
        self.assertIn("fail-fast: false", native)
        self.assertNotIn("continue-on-error:", native)
        self.assertNotIn("contents: write", native)

    def test_elf_must_match_native_architecture(self):
        for arch, machine in (("arm64", 183), ("amd64", 62)):
            elf = b"\x7fELF\x02\x01" + bytes(12) + machine.to_bytes(2, "little")
            check_elf(io.BytesIO(elf), arch)
            with self.assertRaises(ValueError):
                check_elf(io.BytesIO(elf), "arm64" if arch == "amd64" else "amd64")

    def test_catalog_requires_unique_tools_and_schemas(self):
        item = {"name": "test", "inputSchema": {"type": "object"}}
        for tools in ([], [item, item], [dict(item, inputSchema=None)]):
            with self.assertRaises(ValueError):
                schemas(tools)
        self.assertNotEqual(schemas([item]), schemas([dict(item, inputSchema={})]))

    def test_equivalent_descriptions_and_required_order(self):
        def catalog(description, required):
            return schemas([{"name": "demo", "inputSchema": {
                "properties": {"description": {"type": "string", "description": description}},
                "required": required}}])
        self.assertEqual(catalog("one", ["a", "b"]), catalog("two", ["b", "a"]))
        self.assertNotEqual(catalog("one", ["a"]), catalog("one", ["b"]))

    def test_session_paginates_without_calling_tools(self):
        import json
        from types import SimpleNamespace
        tools = [{"name": name, "inputSchema": {}} for name in ("one", "two")]
        results = [
            {"protocolVersion": "v", "capabilities": {"tools": {}}},
            {"tools": tools[:1], "nextCursor": "next"},
            {"tools": tools[1:]},
        ]
        lines = [json.dumps(dict(jsonrpc="2.0", id=i, result=result))
                 for i, result in enumerate(results, 1)]
        proc = SimpleNamespace(stdout=iter(lines), stdin=io.StringIO())
        self.assertEqual(session(proc, "v"), schemas(tools))
        requests = [json.loads(line) for line in proc.stdin.getvalue().splitlines()]
        self.assertEqual([r["method"] for r in requests],
                         ["initialize", "notifications/initialized", "tools/list", "tools/list"])
        self.assertEqual(requests[-1]["params"], {"cursor": "next"})


if __name__ == "__main__":
    unittest.main()
