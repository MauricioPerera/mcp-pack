"""Label evidence must come from active keywords in one usable schema branch."""
import json
import unittest

from test_numeric_dialects import DRAFT7, CURRENT
from test_persistence import tools
from test_probe_schemas import simulate


STRINGS = {"type": "array", "items": {"type": "string"}}
OPEN = {"$ref": "#/definitions/open"}


def labels(dialect, field, fallback=False):
    writer, reader = tools()
    schema = writer["inputSchema"]
    schema.update({"$schema": dialect, "definitions": {"open": True, "strings": STRINGS,
                   "text": {"type": "string"}, "loop": {"$ref": "#/definitions/loop"}}})
    schema["properties"]["tags"] = field
    if fallback:
        schema["properties"]["categories"] = STRINGS
    return simulate(json.dumps([writer, reader]))


class EffectiveLabels(unittest.TestCase):
    def test_ignored_reference_siblings_cannot_prove_a_string_array(self):
        for field in ({**STRINGS, **OPEN}, {**STRINGS, "items": {**OPEN, "type": "string"}},
                      {"anyOf": [True, {**STRINGS, **OPEN}]},
                      {**OPEN, "oneOf": [STRINGS]}):
            with self.subTest(field=field):
                self.assertIsNone(labels(DRAFT7, field).tag)
                self.assertEqual(labels(CURRENT, field).tag, "tags")

    def test_array_prefix_only_counts_when_active(self):
        field = dict(STRINGS, prefixItems=[{"type": "integer"}])
        self.assertEqual(labels(DRAFT7, field).tag, "tags")
        self.assertIsNone(labels(CURRENT, field).tag)

    def test_resolvable_field_and_element_references(self):
        for dialect in (DRAFT7, CURRENT):
            for field in ({"$ref": "#/definitions/strings"},
                          {"type": "array", "items": {"$ref": "#/definitions/text"}}):
                with self.subTest(dialect=dialect, field=field):
                    self.assertEqual(labels(dialect, field).tag, "tags")

    def test_ignored_keywords_inside_an_embedded_legacy_resource(self):
        field = {"$id": "urn:test:tags", "$schema": DRAFT7,
                 "definitions": {"open": True}, "anyOf": [True, {**STRINGS, **OPEN}]}
        self.assertIsNone(labels(CURRENT, field).tag)

    def test_circular_optional_branch_does_not_hide_other_labels(self):
        loop = {"$ref": "#/definitions/loop"}
        bad = {"type": "array", "items": {"type": "string", "allOf": [loop]}}
        for dialect in (DRAFT7, CURRENT):
            for rule in (loop, {"anyOf": [True, bad]}, {"anyOf": [loop, STRINGS]}):
                with self.subTest(rule=rule, dialect=dialect):
                    probe = labels(dialect, rule, fallback=True)
                    self.assertEqual(probe.tag, "categories")
                    self.assertEqual(len(probe.snapshots), 3)
            self.assertEqual(labels(dialect, {"anyOf": [True, bad, STRINGS]}).tag, "tags")
