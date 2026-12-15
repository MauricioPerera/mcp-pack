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

    def test_group_capabilities_without_server_metadata(self):
        tools = [{"name": name} for name in (
            "v2.convertLength", "convert_weight", "convert-temperature", "list_units")]
        expected = "4 herramientas · Convierte unidades de longitud, peso y temperatura."
        self.assertEqual(catalog.spanish_description(tools), expected)
        self.assertEqual(catalog.spanish_description(tools[::-1]), expected)

    def test_schema_supports_opaque_names(self):
        for concept, expected in [("Currency", "divisas"), ("Unit", "unidades"),
                                  ("Timezone", "horarios entre zonas horarias")]:
            props = {"source" + concept: {}, "target" + concept: {}, "amount": {}}
            self.assertEqual(catalog.purpose([dict(name="op", inputSchema={"properties": props})]),
                             "Convierte " + expected)

    def test_schema_enum_and_unknown_labels(self):
        props = {"from_unit": {}, "to_unit": {}, "value": {},
                 "category": {"enum": ["speed", "pressure", "unknown"]}}
        self.assertEqual(catalog.purpose([dict(name="x", inputSchema={"properties": props})]),
                         "Convierte unidades de velocidad y presión")

    def test_independent_actions_and_objects(self):
        for names, expected in [
                (["resizeImage", "listFiles"], "Enumera archivos"),
                (["findDocuments", "searchMessages", "readFiles"], "Busca documentos y mensajes"),
                (["exportImages"], "Exporta imágenes"),
                (["validarArchivo"], "Valida archivos")]:
            self.assertEqual(catalog.purpose([dict(name=name) for name in names]), expected)
        self.assertEqual(catalog.purpose([dict(name="get", inputSchema={
            "properties": {"contactId": {}}})]), "Consulta contactos")

    def test_avoid_cross_tool_and_unrelated_field_matches(self):
        self.assertIsNone(catalog.purpose([
            dict(name="a", inputSchema={"properties": {"from_unit": {}, "value": {}}}),
            dict(name="b", inputSchema={"properties": {"to_unit": {}, "value": {}}})]))
        self.assertIsNone(catalog.purpose([dict(name="op", inputSchema={
            "properties": {"sourceCurrency": {}, "targetUnit": {}, "value": {}}})]))
        self.assertFalse(catalog.paired_concepts([{"from", "to", "unit"}]))
        self.assertIsNone(catalog.purpose([dict(name="get_length"), dict(name="convert")]))
        self.assertEqual(catalog.purpose([dict(name="convert_image", inputSchema={
            "properties": {"maxLength": {}}})]), "Convierte imágenes")

    def test_comparison_operands(self):
        for name, keys, expected in [
                ("getDifference", ["string_a", "string_b"], "Compara dos textos"),
                ("diff", ["leftFile", "rightFile"], "Compara archivos"),
                ("compare", ["old_document", "new_document"], "Compara documentos"),
                ("compare", ["before_text", "after_text"], "Compara dos textos"),
                ("get", ["string_a", "string_b"], None),
                ("compare", ["string_a", "other_b"], None),
                ("diff", ["url", "token"], None)]:
            with self.subTest(name=name, keys=keys):
                props = {key: {"type": "string"} for key in keys}
                self.assertEqual(catalog.purpose([dict(name=name, inputSchema={"properties": props})]),
                                 expected)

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
