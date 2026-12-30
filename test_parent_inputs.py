"""The order of object fragments must not hide a safe record writer."""
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS
from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


class ParentInputs(unittest.TestCase):
    def test_parent_fragment_before_payload_or_beside_the_root(self):
        parent = {"properties": {"parent_id": INTEGER}}
        fields = {"properties": {"data": {"type": "string"}}}
        body = obj(data={"type": "string"})
        for dialect, _ in DIALECTS:
            for schema in ({"allOf": [parent, body]}, {**body, "allOf": [parent]},
                           {"allOf": [parent, fields, {"required": ["data"]}]},
                           {"definitions": {"body": body}, "allOf": [parent, {"$ref": "#/definitions/body"}]}):
                writer, reader = tools()
                writer["inputSchema"] = {"type": "object", "$schema": dialect, **schema}
                writer["outputSchema"] = obj(id=INTEGER)

                def handle(db, name, args, phase):
                    if name == "put":
                        db.append(dict(args, id=len(db) + 1))
                        return {"id": len(db)}
                    self.assertEqual(name, "list")
                    return {"rows": db}

                with self.subTest(dialect=dialect, schema=schema):
                    self.assertEqual(generated.cases(writer)[0], [{"data": "sample"}])
                    probe, db = sessions([writer, reader], handle)
                    self.assertEqual(probe.mode, "parent")
                    self.assertEqual([row.get("parent_id") for row in db], [None, 1, 2])

    def test_combining_fields_uses_the_resource_that_declared_each_one(self):
        writer = tools()[0]
        writer["inputSchema"] = {
            "type": "object", "$defs": {"v": {"const": "outside"}},
            "allOf": [{"properties": {"parent_id": INTEGER}}, {"required": ["data", "kind"]},
                      {"properties": {"data": {"type": "string"}}},
                      {"$id": "inside", "$defs": {"v": {"const": "inside"}},
                       "properties": {"kind": {"$ref": "#/$defs/v"}}}]}
        self.assertEqual(generated.cases(writer)[0], [{"data": "sample", "kind": "inside"}])

    def test_limits_conflicts_and_unsafe_effects_still_prevent_writes(self):
        for mode in ("fields", "work", "invalid", "effects", "secret", "cycle"):
            writer, reader = tools()
            body = writer["inputSchema"]
            rules = [{"properties": {"parent_id": INTEGER}}, body]
            schema = {"type": "object", "allOf": rules}
            if mode == "fields":
                rules.append({"required": ["p" + str(i) for i in range(40)]})
            if mode == "work":
                rules.extend({"properties": {}} for _ in range(128))
            if mode == "invalid":
                rules.append({"not": {"required": ["data"]}})
            if mode == "effects":
                writer["annotations"]["openWorldHint"] = True
            if mode == "secret":
                rules.append({"properties": {"secret": {"type": "string"}}})
            if mode == "cycle":
                rules.append({"$ref": "#"})
            writer["inputSchema"] = schema
            with self.subTest(mode=mode):
                self.assertEqual(generated.cases(writer)[0], [])
                self.assertIsNone(Records([writer, reader]).plan)
