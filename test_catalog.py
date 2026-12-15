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
            self.assertEqual("1 herramienta · Enumera notas.", entry["description"])
            self.assertIn("list_notes", entry["task"])
            self.assertEqual(entry["url"], "https://github.com/MauricioPerera/example-dot")
            self.files["catalog.json"] += b" "
            with self.assertRaises(ValueError):
                catalog.card("example-dot", self.commit)

    def test_languages_and_order(self):
        for source in ["执行两个数字的加法运算", "Add two numbers", "足し算", "", None]:
            tools = [dict(name=name, description=source) for name in ("add", "multiply", "sin", "cos")]
            expected = "4 herramientas · Realiza operaciones aritméticas y cálculos trigonométricos."
            self.assertEqual(catalog.spanish_description(tools), expected)
            self.assertEqual(catalog.spanish_description(tools[::-1]), expected)

    def test_unknown_tools_use_only_schema(self):
        tool = dict(name="計算", description="任意", inputSchema={"properties": {
            "値": {"type": "integer"}, "n": {"type": "number"}, "s": {"type": "string"},
            "anything": True}})
        self.assertEqual(catalog.spanish_description([tool]),
                         "1 herramienta · Acepta texto y números como entrada.")
        self.assertIn("operaciones disponibles", catalog.spanish_description([{"name": "xyz"}]))
        self.assertNotIn("aritméticas", catalog.spanish_description([{"name": "add"}]))

    def test_regenerate_old_language_only_once(self):
        old = dict(slug="demo-dot", commit=self.commit["sha"], description="List notes.")
        with (patch.object(catalog, "candidates", return_value=["demo-dot"]),
              patch.object(catalog, "latest", return_value=self.commit),
              patch.object(catalog, "github", self.read),
              patch.object(catalog, "card", wraps=catalog.card) as generate):
            rows = catalog.collect([old])
            self.assertEqual(rows[0]["description"], "1 herramienta · Enumera notas.")
            self.assertEqual(catalog.collect(rows), rows)
            generate.assert_called_once()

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
