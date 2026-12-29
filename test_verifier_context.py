"""Independent regressions for catalogues that are ambiguous until validation or a write."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_owner_identity import INTEGER, obj
from test_record_paths import VALUE
import test_owner_identity
import test_reference_modes


def shape(item, array):
    return {"type": "array", "items": item} if array else item


class VerifierContext(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop
    sessions = test_owner_identity.OwnerIdentity.sessions

    def test_type_errors_do_not_skip_reachable_descendants(self):
        for dialect, _ in DIALECTS:
            for exhaustive in (True, False):
                prefix = "/anyOf/0" if exhaustive else ""
                loop = {"$ref": "#" + prefix + "/properties/a/properties/x"}
                for early in (True, False):
                    child = {"properties": {"x": loop}}
                    child = {"type": "string", **child} if early else {**child, "type": "string"}
                    body = {"properties": {"a": child}}
                    doc = {"$schema": dialect, **({"anyOf": [body, True]} if exhaustive else body)}
                    with self.subTest(dialect=dialect, exhaustive=exhaustive, early=early):
                        if exhaustive or not early:
                            self.stop(doc)
                        else:
                            check = generated.output_validator(doc)
                            self.assertTrue(check.is_valid({"a": "ok"}))
                            self.assertFalse(check.is_valid({"a": {"x": 1}}))

    def test_contains_descends_only_if_its_ancestors_are_reachable(self):
        for dialect, _ in DIALECTS:
            branch = {"contains": {"$ref": "#/definitions/value/contains"}}
            base = {"$schema": dialect, "definitions": {"value": branch}}
            use = {"properties": {"x": {"$ref": "#/definitions/value"}}}
            with self.subTest(dialect=dialect):
                check = generated.output_validator({**base, "if": {"required": ["x"]}, "else": use})
                for sample in ({}, {"x": []}, {"x": [1]}):
                    self.assertTrue(check.is_valid(sample))
                self.stop({**base, **use})

    def test_full_objects_leave_no_room_for_another_key(self):
        for dialect, _ in DIALECTS:
            for key in ("patternProperties", "additionalProperties"):
                doc = {"$schema": dialect, "maxProperties": 1, "required": ["x"], "properties": {"x": True}}
                if key == "patternProperties":
                    doc[key] = {"y": {"$ref": "#/patternProperties/y"}}
                else:
                    doc[key] = {"$ref": "#/additionalProperties"}
                with self.subTest(dialect=dialect, key=key):
                    self.assertTrue(generated.output_validator(doc).is_valid({"x": 1}))
                    self.stop({**doc, "maxProperties": 2})

    def test_unevaluated_items_start_after_the_evaluated_prefix(self):
        for (dialect, _), prefix in ((DIALECTS[1], "items"), (DIALECTS[2], "prefixItems")):
            child = {"type": "array", "maxItems": 1, prefix: [True],
                     "unevaluatedItems": {"$ref": "#/properties/a/unevaluatedItems"}}
            doc = {"$schema": dialect, "properties": {"a": child}}
            with self.subTest(dialect=dialect):
                self.assertTrue(generated.output_validator(doc).is_valid({"a": [1]}))
                child["maxItems"] = 2
                self.stop(doc)

    def test_same_schema_can_echo_a_value_or_acknowledge_an_external_id(self):
        for array in (False, True):
            opts = dict(data=shape(VALUE, array), parent="parent_id", output=obj(data=shape(obj(id=INTEGER), array)))

            def receipt(row):
                data = {"id": row["id"]}
                return {"data": [data] if array else data}

            with self.subTest(array=array):
                self.assertEqual(self.sessions(**opts, query=False, key=None), ("unavailable", [None] * 3))
                for query in (True, False):
                    self.assertEqual(self.sessions(**opts, query=query, ack=receipt), ("parent", [None, 1, 2]))

    def test_audit_metadata_cannot_replace_the_declared_id(self):
        def receipt(row):
            return {"id": row["id"], "audit": {"recordId": row["id"] + 100}}

        def change(name, data):
            if name == "list":
                for row in data["rows"]:
                    row["recordId"] = row["id"] + 100
                    row["id"] += 10
            return data

        opts = dict(query=False, output=obj(id=INTEGER), ack=receipt)
        self.sessions(**opts)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.sessions(**opts, alter=change)

    def test_specific_nested_receipt_wins_over_an_envelope_id(self):
        for key in ("record_id", "recordId"):
            for wrapper in ("data", "record"):
                def receipt(row):
                    return {"id": 47, wrapper: {key: row[key]}}

                output = obj(**{wrapper: obj(**{key: INTEGER})})
                with self.subTest(alias=key, wrapper=wrapper):
                    for query in (False, True):
                        self.sessions(query=query, key=key, output=output, ack=receipt)
