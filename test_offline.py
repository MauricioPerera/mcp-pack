import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from automation.dot_cases import history
from automation.verify_native import session
import publish


class OfflineTests(unittest.TestCase):
    def test_isolation_and_gate(self):
        native = Path(".github/workflows/native.yml").read_text(encoding="utf8")
        for text in ("--network=none", "--pull=never", "--read-only", "--cap-drop=ALL",
                     "bash /pack/automation/offline.sh", "profile=time", "profile=node"):
            self.assertIn(text, native)
        workflow = publish.render("org/demo", "a"*40, "", "b"*40)
        gate = workflow.split("  publish:", 1)[1]
        self.assertIn("needs.validate.result == 'success'", gate)
        self.assertIn("needs.check.outputs.changed == 'true'", gate)

    def test_wrong_history(self):
        with self.assertRaises(ValueError):
            history(lambda *args, **kwargs: {"thoughtHistoryLength": 1}, False)
        with self.assertRaises(ValueError):
            history(lambda *args, **kwargs: {"thoughtHistoryLength": 6}, True)

    def test_two_sessions(self):
        for restart, letters in [(False, "ABCDE"), (True, "F")]:
            results = [{"protocolVersion": "v", "capabilities": {"tools": {}}},
                       {"tools": [{"name": "sequentialthinking", "inputSchema": {}}]}]
            for i in range(1, len(letters) + 1):
                body = json.dumps({"thoughtHistoryLength": i})
                results.append({"content": [{"text": body}], "isError": False})
            def process():
                lines = (json.dumps(dict(jsonrpc="2.0", id=i, result=result))
                         for i, result in enumerate(results, 1))
                return SimpleNamespace(stdout=lines, stdin=io.StringIO())
            proc = process()
            session(proc, "v", "node", restart)
            calls = [json.loads(line) for line in proc.stdin.getvalue().splitlines()][3:]
            self.assertEqual([c["params"]["arguments"]["thought"] for c in calls],
                             ["Registro " + letter for letter in letters])
            results[-1]["isError"] = True
            with self.assertRaisesRegex(ValueError, "Tool error"):
                session(process(), "v", "node", restart)
