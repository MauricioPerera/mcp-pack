"""Compose only declarations that constrain one external row together."""
import unittest

from automation.record_layout import parent_field
from test_owner_identity import INTEGER, TEXT, obj
from test_persistence import tools
import test_owner_identity


class ParentComposition(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def exercise(self, variant, *, array=False, missing=False):
        identity, content = obj(id=INTEGER), obj(data=TEXT)
        node = {"type": "object", "allOf": [identity, content]}
        if variant == "reverse":
            node["allOf"].reverse()
        if variant == "mixed":
            node = {**content, "allOf": [identity]}
        if variant == "ref":
            node = {"allOf": [{"$ref": "#/$defs/header"}, {"allOf": [content]}]}
        if variant == "sibling":
            node = {"$ref": "#/$defs/header", **content}
        output = obj(data={"type": "array", "items": node} if array else node)
        output["$defs"] = {"header": identity}

        def ack(row):
            return {"data": [row] if array else row}

        def alter(name, value):
            if name == "list" and missing:
                for row in value["rows"]:
                    row.pop("parent_id", None)
            return value

        return self.sessions(query=False, parent="parent_id", output=output, ack=ack, alter=alter)

    def test_split_declarations_have_the_same_parent_chain(self):
        for variant in ("plain", "reverse", "mixed", "ref", "sibling"):
            for array in (False, True):
                with self.subTest(variant=variant, array=array):
                    self.assertEqual(self.exercise(variant, array=array), ("parent", [None, 1, 2]))

    def test_a_split_parent_reference_cannot_disappear(self):
        for variant in ("plain", "mixed", "ref"):
            with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, "parent"):
                self.exercise(variant, missing=True)

    def test_separate_alternatives_cannot_lend_each_other_a_parent(self):
        writer, _ = tools()
        writer["inputSchema"]["properties"]["parent_id"] = INTEGER
        for op in ("oneOf", "anyOf"):
            node = {op: [obj(id=INTEGER, audit=TEXT), obj(data=TEXT)]}
            writer["outputSchema"] = obj(data=node)
            with self.subTest(op=op):
                self.assertIsNone(parent_field(writer, {"data": "sample"}))
