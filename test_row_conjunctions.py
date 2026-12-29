"""Conjunctive fields keep their schema scopes across object and array descent."""
import unittest

from automation.record_layout import parent_field
from test_owner_identity import INTEGER, TEXT, obj
from test_persistence import tools
import test_owner_identity


def wrapped(part, array):
    return obj(data={"type": "array", "items": part} if array else part)


class RowConjunctions(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def test_separate_envelopes_can_constrain_the_same_row(self):
        for array in (False, True):
            for via_ref in (False, True):
                identity = {"properties": {"id": INTEGER}}
                data = {"properties": {"data": TEXT}}
                parts = [wrapped(identity, array), wrapped(data, array)]
                if via_ref:
                    for i, part in enumerate(parts):
                        part["$id"] = "part-" + str(i)
                        prop = "data" if i else "id"
                        row = part["properties"]["data"]
                        fields = (row["items"] if array else row)["properties"]
                        part["$defs"] = {"kind": fields[prop]}
                        fields[prop] = {"$ref": "#/$defs/kind"}
                output = {"type": "object", "allOf": parts}

                def ack(row):
                    return {"data": [row] if array else row}

                with self.subTest(array=array, via_ref=via_ref):
                    result = self.sessions(query=False, parent="parent_id", output=output, ack=ack)
                    self.assertEqual(result, ("parent", [None, 1, 2]))

    def test_all_restrictions_apply_at_the_enclosed_path(self):
        writer, _ = tools()
        writer["inputSchema"]["properties"]["parent_id"] = INTEGER
        for array in (False, True):
            for incompatible in (INTEGER, False):
                parts = [wrapped(obj(id=INTEGER, data=TEXT), array), wrapped(obj(data=incompatible), array)]
                writer["outputSchema"] = {"type": "object", "allOf": parts}
                with self.subTest(array=array, incompatible=incompatible):
                    self.assertIsNone(parent_field(writer, {"data": "probe"}))

    def test_legacy_reference_siblings_cannot_supply_the_other_half(self):
        writer, _ = tools()
        writer["inputSchema"]["properties"]["parent_id"] = INTEGER
        schema = obj(data={"$ref": "#/definitions/content", "properties": {"id": INTEGER}})
        schema["definitions"] = {"content": {"properties": {"data": TEXT}}}
        writer["outputSchema"] = schema
        self.assertEqual(parent_field(writer, {"data": "probe"}), ("parent_id", "id"))
        schema["$schema"] = "http://json-schema.org/draft-07/schema#"
        self.assertIsNone(parent_field(writer, {"data": "probe"}))
