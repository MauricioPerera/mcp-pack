"""Exercise change detection against a real local Git origin."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import base64

import publish
from automation.upstream import git, head, relevant, resolve


class Updates(unittest.TestCase):
    def test_monorepo(self):
        with tempfile.TemporaryDirectory() as root:
            git(root, "init", "-q", "-b", "main")
            git(root, "config", "uploadpack.allowFilter", "true")
            url = Path(root).as_uri()

            def change(name):
                file = Path(root) / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("changed")
                git(root, "add", name)
                git(root, "-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "-qm", "test")
                return git(root, "rev-parse", "HEAD")

            old = change("src/time/main.py")
            git(root, "branch", "stable")
            manifest = Path(root) / "manifest.json"
            self.assertEqual(resolve(manifest, url, old, "", "src/time"), ("", old, True))
            manifest.write_text(json.dumps(dict(source=url, revision=old, subdir="src/time")))
            self.assertEqual(resolve(manifest, url, old, "", "src/time"), (old, old, False))
            unrelated = change("src/other/file")
            self.assertEqual(head(url, "stable"), old)
            self.assertEqual(resolve(manifest, url, old, "", "src/time"), (old, unrelated, False))
            self.assertTrue(relevant(url, old, unrelated, ""))
            lock = change("uv.lock")
            self.assertTrue(relevant(url, old, lock, "src/time"))
            new = change("src/time/lib.py")
            self.assertTrue(relevant(url, lock, new, "src/time"))
            with self.assertRaises(ValueError):
                resolve(manifest, url, old, "", "src/other")

    @patch("publish.api")
    def test_upgrade_only_updates_existing_workflow(self, api):
        def content(data):
            return dict(content=base64.b64encode(data.encode()).decode(), sha="previous")

        wf = publish.render("org/demo", "a"*40, "", "b"*40, "stable")
        manifest = dict(source="https://github.com/org/demo", revision="c"*40, transport="stdio")
        api.side_effect = [content(wf), content(json.dumps(manifest)), dict(sha="d"*40), {}]
        with patch("builtins.print"):
            publish.enable_updates("me/demo-dot")
        path, payload = api.call_args.args
        self.assertEqual(path, "repos/me/demo-dot/contents/.github/workflows/bundle.yml")
        self.assertEqual(payload["sha"], "previous")
        updated = base64.b64decode(payload["content"]).decode()
        self.assertIn("BRANCH: 'stable'", updated)
        self.assertIn("schedule:", updated)
        self.assertIn("needs.check.outputs.changed == 'true'", updated)
        self.assertIn("needs.check.outputs.previous", updated)
        self.assertNotIn("user/repos", updated)
        self.assertNotIn("--force", updated)
