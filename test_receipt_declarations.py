"""Follow effective schema declarations along a concrete acknowledgement path."""
import unittest

from test_numeric_dialects import DRAFT7
from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class ReceiptDeclarations(unittest.TestCase):
    def exercise(self, mode, *, conflict=False, declared=True):
        tools = lookup_tools()
        parent = obj(record=obj(id=INTEGER, data=TEXT), history=obj(id=INTEGER))
        if mode == "required":
            parent["required"].append("id")
        elif mode == "matching":
            parent["patternProperties"] = {"^i[d]$": INTEGER}
        elif mode in ("additionalProperties", "unevaluatedProperties"):
            parent[mode] = INTEGER
        else:
            parent["properties"]["id"] = INTEGER
        route = obj(result=parent)
        if mode == "path":
            route = {"patternProperties": {"^res": parent}}
        elif mode == "additional path":
            route = {"additionalProperties": parent}
        elif mode == "unevaluated path":
            route = {"unevaluatedProperties": parent}
        elif mode == "ref":
            route = {"$defs": {"body": parent}, "patternProperties": {"ult$": {"$ref": "#/$defs/body"}}}
        elif mode.startswith("array"):
            sequence = {"type": "array", "prefixItems": [True], "unevaluatedItems": parent}
            if mode == "array evaluated":
                sequence["allOf"] = [{"prefixItems": [True, True]}]
            route = obj(result=sequence)
        elif mode == "evaluated":
            route = {"allOf": [{"properties": {"result": True}}], "unevaluatedProperties": parent}
        elif mode == "legacy":
            route = {"$schema": DRAFT7, "unevaluatedProperties": parent}
        tools[0]["outputSchema"] = route
        calls = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                reply = dict(id=len(db) + 20 * conflict, record=db[-1], history={"id": 990})
                return {"result": [None, reply] if mode.startswith("array") else reply}
            if name == "get":
                calls.append(args["id"])
                return db[args["id"] - 1]
            self.assertEqual(name, "list")
            return {"rows": db}

        if conflict and declared:
            with self.assertRaisesRegex(ValueError, "identity"):
                sessions(tools, handle)
            self.assertEqual(calls, [])
        else:
            sessions(tools, handle)
            self.assertEqual(calls, [1, 2, 3] * 3)

    def test_declarations_of_the_key_or_its_parent(self):
        for mode in ("literal", "required", "matching", "additionalProperties", "unevaluatedProperties",
                     "path", "ref", "additional path", "unevaluated path", "array tail"):
            for conflict in (False, True):
                with self.subTest(mode=mode, conflict=conflict):
                    self.exercise(mode, conflict=conflict)

    def test_unevaluated_rules_cannot_reclaim_an_evaluated_or_inactive_position(self):
        for mode in ("legacy", "evaluated", "array evaluated"):
            with self.subTest(mode=mode):
                self.exercise(mode, conflict=True, declared=False)
