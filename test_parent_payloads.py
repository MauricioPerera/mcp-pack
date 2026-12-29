"""Permissive object members are not evidence of a parent record."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, TEXT, obj
import test_owner_identity


VALUE = obj(id={"const": 47}, data={"type": "object"}, text=TEXT)


class ParentPayloads(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def test_generic_inner_object_does_not_export_an_id(self):
        for array in (False, True):
            for variant in ("plain", "metadata", "allOf", "ref"):
                sent = deepcopy(VALUE)
                output = deepcopy(VALUE)
                if variant == "metadata":
                    output["properties"]["version"] = INTEGER
                elif variant == "allOf":
                    output = {"allOf": [output]}
                elif variant == "ref":
                    output = {"$ref": "#/$defs/item"}
                if array:
                    sent = {"type": "array", "items": sent}
                    output = {"type": "array", "items": output}
                schema = obj(data=output)
                if variant == "ref":
                    schema["$defs"] = {"item": VALUE}
                with self.subTest(array=array, variant=variant):
                    result = self.sessions(query=False, parent="parent_id", data=sent, output=schema, key=None)
                    self.assertEqual(result, ("unavailable", [None] * 3))

    def test_a_true_external_id_is_preserved(self):
        for wrapper in (True, False):
            def ack(row):
                return {"data": row} if wrapper else row

            output = obj(data=obj(id=INTEGER, data={"type": "object"})) if wrapper else obj(id=INTEGER, data=VALUE)
            with self.subTest(wrapper=wrapper):
                result = self.sessions(data=VALUE, parent="parent_id", output=output, ack=ack)
                self.assertEqual(result, ("parent", [None, 1, 2]))

    def test_metadata_can_extend_an_echo_without_creating_an_external_node(self):
        def ack(row):
            return {"data": dict(row["data"], version=2)}

        output = obj(data=obj(id=INTEGER, data={"type": "object"}, text=TEXT))
        result = self.sessions(query=False, data=VALUE, parent="parent_id", output=output, ack=ack, key=None)
        self.assertEqual(result, ("unavailable", [None] * 3))
