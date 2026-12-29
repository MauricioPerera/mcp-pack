"""Equivalent field types and successful coverage must agree with actual calls."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_predicate_annotations import schema
from test_schema_resources import page
import test_reference_modes


class SchemaPredicates(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_typed_aliases_do_not_delay_a_guaranteed_cycle(self):
        for dialect, _ in DIALECTS:
            for alias in (False, True):
                canonical = {"type": ["string"], "minLength": 1, "title": "alias"}
                other = {"$ref": "#/definitions/text"} if alias else canonical
                doc = schema(dialect, {"properties": {"x": other}})
                doc["definitions"] = {"text": canonical}
                with self.subTest(dialect=dialect, alias=alias):
                    self.stop(doc)

    def test_a_distinct_type_or_literal_preserves_a_safe_exit(self):
        for dialect, _ in DIALECTS:
            for first, second, value in (({"type": "string"}, {"type": ["integer"]}, 7),
                                         ({"const": {"type": "string"}}, {"const": {"type": ["string"]}},
                                          {"type": ["string"]})):
                doc = schema(dialect, {"properties": {"x": second}}, first={"properties": {"x": first}})
                with self.subTest(dialect=dialect, value=value):
                    self.assertTrue(generated.output_validator(doc, exact=True).is_valid({"x": value}))

    def test_complete_coverage_via_a_reference_in_a_composition(self):
        for dialect, _ in DIALECTS[1:]:
            for keyword, cover, value in (("unevaluatedProperties", "additionalProperties", {"k": 2}),
                                          ("unevaluatedItems", "items", [0, False])):
                for op in ("anyOf", "allOf"):
                    child = {op: [{"$ref": "#/definitions/cover"}],
                             keyword: {"$ref": "#/properties/a/" + keyword}}
                    doc = {"$schema": dialect, "type": "object", "properties": {"a": child},
                           "definitions": {"cover": {cover: True}}}
                    with self.subTest(dialect=dialect, keyword=keyword, op=op):
                        self.assertTrue(generated.output_validator(doc, exact=True).is_valid({"a": value}))
                        calls = []
                        page(dict(tools()[0], outputSchema=doc), calls)
                        self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
                        doc["definitions"]["cover"] = {}
                        self.stop(doc)
