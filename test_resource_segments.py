"""A relative resource name must resolve to exactly its absolute counterpart."""
import unittest

from jsonschema import SchemaError

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


class ResourceSegments(unittest.TestCase):
    def document(self, dialect, ref, *, prefix="https://example.invalid/v1/", relative=False):
        base = "" if relative else prefix
        definitions = {"strict": {"$id": base + "a//b", "required": ["right"]},
                       "other": {"$id": base + "a/b", "required": ["wrong"]}}
        return {"$schema": dialect, "$id": prefix + "root", "type": "object",
                "definitions": definitions, "allOf": [{"$ref": ref}]}

    def test_active_output_uses_the_exact_resource_before_accepting_a_result(self):
        for dialect, _ in DIALECTS:
            writer = tools()[0]
            doc = self.document(dialect, "a//b")
            doc["definitions"]["other"].pop("required")
            writer["outputSchema"] = doc
            calls = []
            with self.subTest(dialect=dialect):
                with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
                    page(writer, calls)
                self.assertEqual(calls, ["first", "more", "put"])

    def test_empty_segments_survive_registration_resolution_and_dot_removal(self):
        for dialect, _ in DIALECTS:
            for prefix in ("https://example.invalid/v1/", "mcp://catalog.local/v1/"):
                for relative in (True, False):
                    for ref in ("a//b", "./a//b", "folder/../a//b", prefix + "a//b", "a/b"):
                        doc = self.document(dialect, ref, prefix=prefix, relative=relative)
                        with self.subTest(dialect=dialect, relative=relative, ref=ref, prefix=prefix):
                            check = generated.output_validator(doc, exact=True)
                            self.assertEqual(check.is_valid({"right": 1}), ref != "a/b")
                            self.assertEqual(check.is_valid({"wrong": 1}), ref == "a/b")

    def test_real_aliases_still_collide_and_wrong_targets_remain_missing(self):
        for dialect, _ in DIALECTS:
            doc = self.document(dialect, "a//b")
            del doc["definitions"]["strict"]
            with self.subTest(dialect=dialect), self.assertRaises(SchemaError):
                generated.output_validator(doc)
            doc["definitions"]["duplicate"] = {"$id": "./a/./b"}
            doc["allOf"] = [{"$ref": "a/b"}]
            with self.subTest(dialect=dialect), self.assertRaises(SchemaError):
                generated.output_validator(doc)
