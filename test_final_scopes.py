"""Resolve local authorities only after discovering and validating the ancestors."""
from copy import deepcopy
import unittest

from jsonschema import SchemaError

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page
from test_scope_authorities import FILE, HTTPS


TEXT = {"type": "string"}


def optional(dialect, ref, *, root=HTTPS, parent=FILE, valid=False, direct=True):
    properties = {"a": {"$ref": "#/parent"}}
    if direct:
        properties["b"] = {"$ref": "#/parent/item"}
    return {"$schema": dialect, "$id": root, "properties": properties,
            "definitions": {"ok": {"$id": "file:///ok", **TEXT}},
            "parent": {"$id": parent, "multipleOf": int(valid), "item": {"$ref": ref}}}


def discovered(dialect, identifier, *, parent=FILE, indirect=False):
    pointer = HTTPS + ("#/hop" if indirect else "#/parent")
    item = {"$id": identifier, "allOf": [{"$ref": pointer}]}
    return {"$schema": dialect, "$id": HTTPS, "allOf": [{"$ref": "#/parent/item"}],
            "hop": {"$ref": "#/parent"},
            "parent": {"$id": parent, "item": item, "properties": {"v": TEXT}}}


class FinalScopes(unittest.TestCase):
    def rejected(self, doc, key):
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid " + key):
            page({**tools()[0], key: doc}, calls)
        self.assertEqual(calls, ["first"])

    def accepted(self, doc, key, field):
        original = deepcopy(doc)
        calls = []
        page({**tools()[0], key: doc}, calls)
        self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])
        factory = generated.validator if key == "inputSchema" else generated.output_validator
        check = factory(doc, exact=True)
        self.assertTrue(check.is_valid({field: "ok"}))
        self.assertFalse(check.is_valid({field: 1}))
        self.assertEqual(doc, original)
        return check

    def test_surviving_pointer_uses_the_base_after_dropping_an_invalid_parent(self):
        for dialect, _ in DIALECTS:
            for ref in ("///ok", "//:80/ok"):
                with self.subTest(dialect=dialect, ref=ref):
                    doc = optional(dialect, ref)
                    self.rejected(doc, "inputSchema")
                    with self.assertRaises(SchemaError):
                        generated.validator(doc)

    def test_final_file_base_accepts_a_relative_path_even_if_the_parent_was_https(self):
        for dialect, _ in DIALECTS:
            with self.subTest(dialect=dialect):
                doc = optional(dialect, "///ok", root=FILE, parent=HTTPS)
                check = self.accepted(doc, "inputSchema", "b")
                self.assertEqual(check.schema["parent"]["item"].base, FILE)
                for _ in range(2):
                    with self.assertRaises(SchemaError):
                        check.is_valid({"a": 1})
                    self.assertTrue(check.is_valid({"b": "still valid"}))

    def test_valid_parents_absolute_uris_and_inert_data_keep_their_meaning(self):
        for dialect, _ in DIALECTS:
            with self.subTest(dialect=dialect):
                self.accepted(optional(dialect, "///ok", valid=True), "inputSchema", "b")
                self.accepted(optional(dialect, "file:///ok"), "inputSchema", "b")
                self.rejected(optional(dialect, "%ZZ"), "inputSchema")
                calls = []
                page({**tools()[0], "inputSchema": optional(dialect, "%ZZ", direct=False)}, calls)
                self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])

    def test_a_provisional_id_does_not_hide_the_pointer_that_identifies_its_parent(self):
        for dialect, _ in DIALECTS:
            for key in ("inputSchema", "outputSchema"):
                for indirect in (False, True):
                    with self.subTest(dialect=dialect, key=key, indirect=indirect):
                        doc = discovered(dialect, "///entry", indirect=indirect)
                        check = self.accepted(doc, key, "v")
                        self.assertEqual(check.schema["parent"]["item"].base, "file:///entry")

    def test_authority_and_syntax_must_still_be_valid_in_the_final_scope(self):
        for dialect, _ in DIALECTS:
            for key in ("inputSchema", "outputSchema"):
                with self.subTest(dialect=dialect, key=key):
                    self.accepted(discovered(dialect, "file:///entry"), key, "v")
                    self.rejected(discovered(dialect, "///entry", parent=HTTPS + "/other"), key)
                    self.rejected(discovered(dialect, "%ZZ"), key)
