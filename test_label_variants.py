"""Only a usable string-array alternative can establish a group."""
import json
import unittest

from test_numeric_dialects import CURRENT, DRAFT7
from test_persistence import tools
from test_probe_schemas import simulate


class LabelVariants(unittest.TestCase):
    def test_optional_variant_keeps_local_reference_scope(self):
        for dialect in (DRAFT7, CURRENT):
            for pattern, expected in (("^group", "shared-labels"), ("^other", "unavailable"),
                                      (None, "unavailable")):
                with self.subTest(dialect=dialect, pattern=pattern):
                    writer, reader = tools()
                    root = writer["inputSchema"]
                    root["$schema"] = dialect
                    root["definitions"] = {"name": {"pattern": "^other"}}
                    items = {"type": "string", "allOf": [{"$ref": "#/definitions/name"}]}
                    field = {"$id": "https://example.invalid/labels",
                             "anyOf": [True, {"type": "array", "items": items}]}
                    if pattern:
                        field["definitions"] = {"name": {"pattern": pattern}}
                    root["properties"]["labels"] = field
                    probe = simulate(json.dumps([writer, reader]))
                    self.assertEqual(probe.mode, expected)
                    self.assertEqual(len(probe.snapshots), 3)

    def test_unrelated_optional_field_cannot_block_a_usable_one(self):
        writer, reader = tools()
        fields = writer["inputSchema"]["properties"]
        fields["tags"] = {"$ref": "#/definitions/absent"}
        fields["categories"] = {"type": "array", "items": {"type": "string"}}
        probe = simulate(json.dumps([writer, reader]))
        self.assertEqual(probe.tag, "categories")
        self.assertEqual(len(probe.snapshots), 3)
