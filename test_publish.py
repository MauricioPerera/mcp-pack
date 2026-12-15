"""Exercise URL parsing and publication without creating any repositories."""
import json
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import publish
from automation.stage import stage
from pack import checksums


class LaunchTests(unittest.TestCase):
    def test_tree(self):
        self.assertEqual(publish.parse_url("https://github.com/org/example.git/"),
                         ("org/example", None, ""))
        self.assertEqual(publish.parse_url("https://github.com/org/example/tree/v1/src/time"),
                         ("org/example", "v1", "src/time"))

    def test_invalid(self):
        for url in ["http://github.com/org/name", "https://github.com/org/name/issues",
                    "https://github.com/org/name/tree/main/../other",
                    "https://example.com/org/name", "https://github.com/org/name%0A"]:
            with self.assertRaises(ValueError):
                publish.parse_url(url)

    @patch("publish.api", return_value={"visibility": "private"})
    def test_no_private_publication(self, api):
        with self.assertRaises(ValueError):
            publish.launch("https://github.com/org/name")
        api.assert_called_once_with("repos/org/name")

    @patch.dict("os.environ", {"MCP_PACK_REVISION": "b"*40})
    @patch("publish.api")
    def test_collision_creates_new_target(self, api):
        api.side_effect = [{"visibility": "public", "default_branch": "main"},
                           {"sha": "a"*40},
                           subprocess.CalledProcessError(1, "gh", output=b"name already exists"),
                           {"full_name": "me/fresh", "html_url": "https://github.com/me/fresh"}, {}]
        with patch("builtins.print"):
            publish.launch("https://github.com/org/project")
        self.assertEqual(api.call_args_list[2].args[1]["name"], "project-dot")
        self.assertRegex(api.call_args_list[3].args[1]["name"], "^project-dot-[0-9a-f]{8}$")
        self.assertTrue(api.call_args.args[0].startswith("repos/me/fresh/contents/"))

    def test_permissions_and_pinning(self):
        text = publish.render("org/name", "a"*40, "src/sub", "b"*40)
        first, second = text.split("  publish:\n")
        self.assertNotIn("contents: write", first)
        self.assertIn("contents: write", second)
        self.assertNotIn("MCP_PACK_PUBLISH_TOKEN", text)
        self.assertIn("a"*40, text)
        self.assertIn("b"*40, text)
        self.assertNotIn("@SUBDIR@", text)


class StageTests(unittest.TestCase):
    def test_modes_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dest = Path(tmp) / "in", Path(tmp) / "out"
            src.mkdir()
            dest.mkdir()
            for sub in ("bin", "tools", "licenses"):
                (src / sub).mkdir()
            for name in ("mcp", "licenses/LICENSE", "bin/client-amd64", "tools/hello", "README.md", "AGENTS.md"):
                (src / name).write_bytes(b"example")
            (src / "catalog.json").write_text('[{"name":"hello"}]')
            (src / "manifest.json").write_text(json.dumps(
                dict(transport="stdio", source="test", revision="123")))
            (src / ".gitattributes").write_bytes(b"* -text\nbin/* binary\n")
            (src / "SHA256SUMS").write_text("".join(
                f"{v}  {k}\n" for k, v in checksums(src).items()))
            with self.assertRaises(ValueError):
                stage(src, dest, "other", "123")
            (src / "mcp").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                stage(src, dest, "test", "123")
            (src / "mcp").write_bytes(b"example")
            stage(src, dest, "test", "123")
            self.assertEqual((dest / "tools/hello").read_bytes(), b"example")
            with self.assertRaises(ValueError):
                stage(src, dest, "test", "123")
            (dest / ".github").mkdir()
            (dest / "notes").write_bytes(b"keep")
            (src / "tools/hello").rename(src / "tools/new")
            (src / "manifest.json").write_text(json.dumps(
                dict(transport="stdio", source="test", revision="456")))
            (src / "SHA256SUMS").unlink()
            (src / "SHA256SUMS").write_text("".join(
                f"{v}  {k}\n" for k, v in checksums(src).items()))
            (dest / "mcp").write_bytes(b"manual edit")
            with self.assertRaisesRegex(ValueError, "integrity"):
                stage(src, dest, "test", "456", "123", "")
            self.assertTrue((dest / "tools/hello").exists())
            (dest / "mcp").write_bytes(b"example")
            with self.assertRaisesRegex(ValueError, "provenance"):
                stage(src, dest, "test", "456", "stale", "")
            stage(src, dest, "test", "456", "123", "")
            self.assertFalse((dest / "tools/hello").exists())
            self.assertTrue((dest / "tools/new").exists())
            self.assertTrue((dest / ".github").exists())
            self.assertEqual((dest / "notes").read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
