"""Exercise task decisions and draft gates without a compiler or package manager."""
import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from authoring import autonomy, contract
import pack


def task():
    return {
        "goal": "Count the boxes required for groups of six items.",
        "kind": "local", "usage": "recurring",
        "checks": [
            {"id": "whole", "input": {"units": 6}, "expected": {"boxes": 1}},
            {"id": "part", "input": {"units": 7}, "expected": {"boxes": 2}},
            {"id": "missing", "input": {}, "expected_error": {"code": "invalid_input"}},
        ],
    }


def tool():
    def schema(field):
        return {"type": "object", "required": [field], "additionalProperties": False,
                "properties": {field: {"type": "integer", "minimum": 0}}}

    return {"name": "pack_units", "description": "Count boxes.", "inputSchema": schema("units"),
            "outputSchema": schema("boxes")}


class Routing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.opt = argparse.Namespace(action="auto", store=root / "private store", input=root / "not-read",
                                      task=root / "task.json", tool=None, candidate=[], contract_sha256=None)
        self.problem = task()
        self.build = Mock(side_effect=AssertionError("unexpected build"))

    def execute(self):
        self.opt.task.write_text(json.dumps(self.problem), encoding="utf8")
        return autonomy.run(self.opt, pack.verify_files, self.build)

    def draft(self):
        self.opt.tool = self.opt.task.with_name("tool.json")
        self.opt.tool.write_text(json.dumps(tool()), encoding="utf8")
        result = self.execute()
        self.opt.tool = None
        return result

    def test_direct_and_out_of_scope_leave_no_traces(self):
        for kind, usage, route in [("judgment", "shared", "direct"), ("external", "recurring", "defer"),
                                    ("local", "once", "direct"), ("native", "recurring", "direct")]:
            self.problem.update(kind=kind, usage=usage)
            self.assertEqual(self.execute()["decision"], route)
        self.problem.pop("checks")
        self.assertEqual(self.execute()["decision"], "direct")
        self.assertFalse(self.opt.store.exists())

    def test_no_manual_override_or_unknown_actions(self):
        for field, value in [("usage", "force"), ("goal", ""), ("decision", "create"),
                             ("kind", "any"), ("input", {"units": 8})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                autonomy.assess(dict(task(), **{field: value}))

    def test_require_substantive_distinct_examples(self):
        self.problem["checks"][1]["input"] = {"units": 6.0}
        self.assertEqual(self.execute()["status"], "needs_checks")
        self.problem.pop("checks")
        self.assertEqual(self.execute()["status"], "needs_checks")
        self.assertFalse(self.opt.store.exists())

    def test_bad_checks_are_rejected(self):
        for change in ({"tool": "fixed"}, {"input": []}, {"id": "part"},
                       {"expected_error": {"code": "unknown"}}, {"expected": []}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                item = task()
                item["checks"][0].update(change)
                autonomy.assess(item)

    def test_recurring_task_needs_no_tool_name(self):
        self.problem["usage"] = "shared"
        response = self.execute()
        self.assertEqual((response["decision"], response["status"]), ("create", "needs_tool"))
        self.assertFalse(self.opt.store.exists())

    def test_template_failure_and_repair_are_not_released(self):
        first = self.draft()
        self.assertEqual(first["status"], "implement")
        self.assertEqual(first["baseline"]["failed"], 2)
        src = Path(first["source"])
        self.assertEqual(contract.load(src)[1], first["contractSha256"])
        self.opt.contract_sha256 = first["contractSha256"]
        (src / "implementation.py").write_text("def call(tool, args): return {'boxes': 1}")
        bad = self.execute()
        self.assertEqual(bad["status"], "repair")
        self.assertEqual(bad["acceptance"]["failed"], 1)
        self.assertFalse(bad["ok"])
        self.assertFalse((self.opt.store / "packages").exists())
        self.opt.contract_sha256 = None
        self.assertEqual(self.execute()["status"], "implement")
        self.assertIn("boxes", (src / "implementation.py").read_text())

    def test_valid_checks_cannot_be_changed_by_editing_a_draft(self):
        first = self.draft()
        path = Path(first["source"]) / "capabilities.json"
        data = json.loads(path.read_bytes())
        data["acceptance_tests"][0]["expected"]["boxes"] = 500
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "frozen contract changed"):
            self.execute()

    def test_pins_protect_task_and_contract_before_execution(self):
        first = self.draft()
        self.opt.contract_sha256 = first["contractSha256"]
        self.problem["checks"][0]["expected"]["boxes"] = 4
        with self.assertRaisesRegex(ValueError, "no draft"):
            self.execute()
        self.problem = task()
        path = Path(first["source"]) / "capabilities.json"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.execute()

    def test_invalid_candidate_or_empty_store_are_never_executed(self):
        self.opt.action = "inventory"
        self.assertEqual(self.execute()["packages"], [])
        self.opt.candidate = [self.opt.task.parent / "missing"]
        with self.assertRaisesRegex(ValueError, "invalid bundle"):
            self.execute()


if __name__ == "__main__":
    unittest.main()
