"""Check Node CLI preparation without running a third-party script."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import adapters


class NodeSourceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name)
        self.config = {"name": "example", "bin": {"start": "dist/index.js"},
                       "scripts": {"build": "tsc"}}
        self.write_config()

    def write_config(self):
        (self.src / "package.json").write_text(json.dumps(self.config), encoding="utf-8")

    @patch("adapters.subprocess.run")
    def test_existing_js_is_not_rebuilt(self, run):
        (self.src / "dist").mkdir()
        (self.src / "dist/index.js").touch()
        adapters.prepare_node_source(self.src, None)
        run.assert_not_called()

    @patch("adapters.shutil.which", return_value="npm")
    @patch("adapters.subprocess.run")
    def test_builds_locked_package_once(self, run, _which):
        (self.src / "package-lock.json").touch()

        def build(cmd, cwd, check):
            self.assertTrue(check)
            self.assertEqual(cwd, self.src)
            if cmd[-2:] == ["run", "build"]:
                (cwd / "dist").mkdir()
                (cwd / "dist/index.js").touch()

        run.side_effect = build
        adapters.prepare_node_source(self.src, None)
        adapters.prepare_node_source(self.src, None)
        self.assertEqual(run.call_count, 2)
        self.assertIn("ci", run.call_args_list[0].args[0])
        self.assertIn("--ignore-scripts", run.call_args_list[0].args[0])

    @patch("adapters.subprocess.run")
    def test_missing_build_command(self, run):
        self.config.pop("scripts")
        self.write_config()
        with self.assertRaisesRegex(ValueError, "no build script"):
            adapters.prepare_node_source(self.src, None)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
