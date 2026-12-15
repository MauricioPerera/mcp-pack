import hashlib
import json
import unittest
from unittest.mock import patch

from automation import catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.meta = dict(source="https://github.com/example/example", revision="a"*40,
                         transport="stdio", architectures=["amd64", "arm64"],
                         generator="mcp-pack/0.3.0", adapter="python")
        self.commit = {"sha": "b"*40, "commit": {"message":
                       f"Publish verified stdio bundle for {self.meta['source']} at {self.meta['revision']}"}}
        self.files = {"manifest.json": json.dumps(self.meta).encode(),
                      "catalog.json": b'[{"name":"list_notes","description":"List notes."}]'}
        self.files["SHA256SUMS"] = "".join(hashlib.sha256(v).hexdigest() + "  " + k + "\n"
                                          for k, v in self.files.items()).encode()

    def read(self, path, raw):
        self.assertTrue(raw)
        self.assertTrue(path.endswith("?ref=" + self.commit["sha"]))
        return self.files[path.split("?")[0].split("/")[-1]]

    def test_verified_metadata(self):
        with patch.object(catalog, "github", self.read):
            entry = catalog.card("example-dot", self.commit)
            self.assertIn("List notes.", entry["description"])
            self.assertIn("list_notes", entry["task"])
            self.assertEqual(entry["url"], "https://github.com/MauricioPerera/example-dot")
            self.files["catalog.json"] += b" "
            with self.assertRaises(ValueError):
                catalog.card("example-dot", self.commit)

    def test_pending(self):
        with patch.object(catalog, "github", return_value=[]):
            self.assertIsNone(catalog.latest("empty-dot"))

    def test_refresh_preserves_featured_and_monorepos(self):
        with (patch.object(catalog, "candidates", return_value=[
                "time-dot", "time-dot-b3573f3b", "other-dot"]),
              patch.object(catalog, "latest", return_value=self.commit),
              patch.object(catalog, "card", side_effect=lambda name, commit: dict(
                  slug=name, source=self.meta["source"], commit=commit["sha"],
                  subdir="other" if name == "other-dot" else "time"))):
            rows = catalog.collect([dict(slug="other-dot", commit="old")])
            self.assertEqual([r["slug"] for r in rows], ["time-dot-b3573f3b", "other-dot"])
            self.assertEqual(catalog.collect(rows), rows)

