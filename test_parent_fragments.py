"""An allOf fragment need not repeat the enclosing object's type."""
import unittest

from automation.record_layout import parent_field
from test_owner_identity import INTEGER, TEXT, obj
from test_persistence import tools
import test_owner_identity


class ParentFragments(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def exercise(self, variant, *, missing=False):
        identity = {"properties": {"id": INTEGER}, "required": ["id"]}
        content = {"properties": {"data": TEXT}, "required": ["data"]}
        row = {"type": "object", "allOf": [identity, content]}
        if variant == "mixed":
            row = {"type": "object", **content, "allOf": [identity]}
        elif variant == "nested":
            row["allOf"] = [content, {"allOf": [{"$ref": "#/$defs/head"}]}]
        elif variant == "ref":
            row = {"type": "object", "$ref": "#/$defs/head", **content}
        elif variant == "extra":
            identity["properties"]["version"] = INTEGER
        output = obj(data=row)
        output["$defs"] = {"head": identity}

        def alter(method, value):
            if missing and method == "list":
                for item in value["rows"]:
                    item.pop("parent_id", None)
            return value

        return self.sessions(query=False, parent="parent_id", output=output,
                             ack=lambda item: {"data": item}, alter=alter)

    def test_members_of_an_object_share_the_type_of_the_envelope(self):
        for variant in ("plain", "mixed", "ref", "nested", "extra"):
            with self.subTest(variant=variant):
                self.assertEqual(self.exercise(variant), ("parent", [None, 1, 2]))

    def test_loss_of_a_parent_is_visible_even_with_untyped_fragments(self):
        for variant in ("plain", "nested"):
            with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, "parent"):
                self.exercise(variant, missing=True)

    def test_an_incompatible_member_cannot_expose_a_caller_owned_id(self):
        writer, _ = tools()
        writer["inputSchema"]["properties"]["parent_id"] = INTEGER
        node = {"allOf": [{"properties": {"data": {"type": "object"}}},
                          {"properties": {"id": INTEGER, "data": {"maxProperties": 0}}}]}
        writer["outputSchema"] = obj(data=node)
        self.assertIsNone(parent_field(writer, {"data": {"id": 47, "data": {}, "text": "probe"}}))
