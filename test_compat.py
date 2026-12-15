import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import compat


ERROR = "ImportError: cannot import name 'McpError' from 'mcp.shared.exceptions'"
NODE_ERROR = ("Error [ERR_PACKAGE_PATH_NOT_EXPORTED]: Package subpath './package.json' "
              'is not defined by "exports" in /tmp/runtime/node_modules/chalk/package.json')


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.opts = SimpleNamespace(retries=2, arch=["amd64"], require=[])
        self.meta = {}
        self.calls = []

    def build(self, work, constraints):
        self.calls.append(dict(constraints))
        version = "1.30.0" if constraints else "2.3.0"
        info = work / "deps-amd64" / "deps" / f"mcp-{version}.dist-info"
        info.mkdir(parents=True)
        module = info.parent / "mcp/shared/exceptions.py"
        module.parent.mkdir(parents=True)
        module.touch()
        (info / "METADATA").write_text(f"Name: mcp\nVersion: {version}\n")
        (info / "RECORD").write_text("mcp/shared/exceptions.py,,\n")

    def resolve(self, *results):
        return compat.resolve(self.opts, self.root, self.root, self.meta, "python",
                              self.build, Mock(side_effect=results))

    def error(self, message=ERROR):
        return subprocess.CalledProcessError(1, ["sh", "mcp"], stderr=message)

    @patch("compat.uv_pin", return_value="1.0.0")
    def test_prefers_lock_major_then_exact(self, _pin):
        self.assertEqual(self.resolve(self.error(), self.error(), ["ok"]), ["ok"])
        self.assertEqual(self.calls, [{}, {"mcp": ">=1.0.0,<2"}, {"mcp": "==1.0.0"}])
        self.assertEqual(self.meta["resolution"]["attempts"], 3)

    @patch("compat.uv_pin", return_value="1.2.0")
    def test_server_handler_from_locked_sdk(self, _pin):
        error = self.error("AttributeError: 'Server' object has no attribute 'list_tools'")
        self.resolve(error, ["ok"])
        self.assertEqual(self.calls, [{}, {"mcp": ">=1.2.0,<2"}])

    def test_missing_handler_without_lock(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.resolve(self.error("AttributeError: 'Server' object has no attribute 'list_tools'"))
        self.assertEqual(self.calls, [{}])

    def test_missing_lock(self):
        self.resolve(self.error(), ["ok"])
        self.assertEqual(self.calls, [{}, {"mcp": ">=1,<2"}])

    def test_clean_build(self):
        self.resolve(["ok"])
        self.assertEqual(self.calls, [{}])
        self.assertNotIn("resolution", self.meta)

    def test_explicit_constraint_wins(self):
        self.opts.require = ["MCP==2.3.0"]
        with self.assertRaises(subprocess.CalledProcessError):
            self.resolve(self.error())
        self.assertEqual(self.calls, [{}])

    def test_no_unrelated_retries(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.resolve(self.error("server closed stdout during initialize"))
        self.assertEqual(self.calls, [{}])

    def test_retry_limit(self):
        self.opts.retries = 1
        with self.assertRaises(subprocess.CalledProcessError):
            self.resolve(self.error(), self.error())
        self.assertEqual(len(self.calls), 2)
        self.assertNotIn("resolution", self.meta)

    def test_disabled(self):
        self.opts.retries = 0
        with self.assertRaises(subprocess.CalledProcessError):
            self.resolve(self.error())
        self.assertEqual(self.calls, [{}])

    def test_node_package_lock(self):
        deps = {"node_modules/chalk": "5.6.2"}
        self.assertIsNone(compat.node_change(NODE_ERROR, self.root, deps, {}))
        lock = {"packages": {"node_modules/chalk": {"version": "4.1.2"}}}
        (self.root / "package-lock.json").write_text(json.dumps(lock))
        plan = compat.node_change(NODE_ERROR, self.root, deps, {})
        self.assertEqual(plan.constraint, "4.1.2")
        self.assertIsNone(compat.node_change(NODE_ERROR, self.root, deps, {"chalk": "4.1.2"}))


if __name__ == "__main__":
    unittest.main()
