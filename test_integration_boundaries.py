"""Integration regressions found when exercising the independent assignments together."""
from decimal import Decimal
import sys
import unittest
from unittest.mock import patch

from automation import generated
from test_dependency_guards import DIALECTS
from test_numeric_dialects import DRAFT7
from test_owner_identity import INTEGER, TEXT, obj
from test_reference_semantics import dynamic
from test_schema_resources import page
from test_wire_examples import lookups
import test_owner_identity
import test_reference_modes


class IntegrationBoundaries(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def test_complementary_cardinalities_cover_every_annotation_path(self):
        cycle = {"anyOf": [True, {"$ref": "#/properties/a"}]}
        cases = (("array", "Items", [], [0]), ("object", "Properties", {}, {"x": 0}))
        for dialect, _ in DIALECTS[1:]:
            for kind, suffix, empty, filled in cases:
                for op, limit, safe in (("min", 1, empty), ("max", 0, filled)):
                    guard = {op + suffix: limit}
                    rules = [{"if": guard, "then": cycle}, {"if": guard, "else": cycle}]
                    child = {"type": kind, "allOf": rules, "unevaluated" + suffix: True}
                    doc = {"$schema": dialect, "required": ["a"], "properties": {"a": child}}
                    with self.subTest(dialect=dialect, kind=kind, guard=guard):
                        test_reference_modes.ReferenceModes.stop(self, doc)
                        partial = dict(child, allOf=rules[:1])
                        check = generated.output_validator(dict(doc, properties={"a": partial}))
                        self.assertTrue(check.is_valid({"a": safe}))

    def test_prohibited_properties_complement_active_dependencies(self):
        cycle = {"anyOf": [True, {"$ref": "#"}]}
        for dialect, _ in DIALECTS[1:]:
            for guard in (False, {"not": True}):
                doc = {"$schema": dialect, "if": {"properties": {"x": guard}}, "then": cycle,
                       "dependentSchemas": {"x": cycle}, "unevaluatedProperties": True}
                with self.subTest(dialect=dialect, rule=guard):
                    test_reference_modes.ReferenceModes.stop(self, doc)
                    del doc["dependentSchemas"]
                    self.assertTrue(generated.output_validator(doc).is_valid({"x": 1}))

    def test_equal_condition_outcomes_stay_correlated_only_in_one_scope(self):
        cycle = {"anyOf": [True, {"$ref": "#"}]}
        guards = ({"const": {}}, {"enum": [{"a": 1}, {"a": 2}]},
                  {"properties": {"x": {"type": "integer"}}})
        for dialect, _ in DIALECTS[1:]:
            for guard in guards:
                rules = [{"if": guard, "then": cycle}, {"if": dict(guard), "else": cycle}]
                doc = {"$schema": dialect, "allOf": rules, "unevaluatedProperties": True}
                with self.subTest(dialect=dialect, rule=guard):
                    test_reference_modes.ReferenceModes.stop(self, doc)
            # Booleans and integers compare equal in Python but differ in JSON.
            rules = [{"if": {"const": {"x": True}}, "then": cycle},
                     {"if": {"const": {"x": 1}}, "else": cycle}]
            doc = {"$schema": dialect, "allOf": rules, "unevaluatedProperties": True}
            self.assertTrue(generated.output_validator(doc).is_valid({"x": 1}))

    def test_distinct_typed_acknowledgement_survives_a_shared_field_name(self):
        payload = obj(id={"const": "local"}, text=TEXT)
        output = obj(data=dict(obj(id=INTEGER), additionalProperties=False))

        def ack(row):
            return {"data": {"id": row["id"]}}

        def corrupt(method, value):
            if method == "list":
                for row in value["rows"]:
                    row["id"] += 100
            return value

        for shape in (payload, {"type": "array", "items": payload}):
            options = dict(data=shape, output=output, ack=ack)
            with self.subTest(shape=shape):
                self.assertEqual(self.sessions(**options, parent="parent_id"), ("parent", [None, 1, 2]))
                self.sessions(**options)
                with self.assertRaisesRegex(ValueError, "identity"):
                    self.sessions(**options, query=False, alter=corrupt)

    def test_partial_array_claim_is_independent_of_position(self):
        for phase in ("put", "list", "get"):
            for item in (TEXT, obj(text=TEXT)):
                for conflict in (False, True):
                    def alter(name, value):
                        if name != phase:
                            return value
                        rows = value["rows"] if name == "list" else [value]
                        extras = []
                        for row in rows:
                            marker = row["data"][0]
                            moved = marker if conflict else {"metadata": marker}
                            extras.append({"id": row["id"] + 100, "data": ["other", moved]})
                        return {"rows": rows + extras}

                    opts = dict(data={"type": "array", "items": item}, title=True, alter=alter)
                    with self.subTest(phase=phase, item=item, conflict=conflict):
                        if conflict:
                            with self.assertRaisesRegex(ValueError, "identity"):
                                self.sessions(**opts)
                        else:
                            self.sessions(**opts)

    def test_specific_acknowledgement_survives_an_optional_generic_id(self):
        for keys in (("record_id", "id"), ("id", "record_id")):
            props = dict.fromkeys(keys, INTEGER)
            wrapper = {"type": "object", "properties": props, "required": ["record_id"],
                       "additionalProperties": False}
            opts = dict(key="record_id", parent="parent_record_id", output=obj(data=wrapper),
                        ack=lambda row: {"data": {"record_id": row["record_id"]}})
            with self.subTest(keys=keys):
                self.assertEqual(self.sessions(query=False, **opts), ("parent", [None, 1, 2]))
                self.assertEqual(self.sessions(**opts), ("parent", [None, 1, 2]))

    def test_active_uris_belong_to_the_final_resource(self):
        for direct in (False, True):
            for reverse in (False, True):
                for bad in (False, True):
                    refs = [{"$ref": "#/x" if direct else "#/y"}, {"$ref": "#/x/properties/p"}]
                    invalid = {"$ref": "#/%GG"}
                    valid = {"type": "object"}
                    inner = {"$id": "x", "properties": {"p": {"$ref": "#/z"}},
                             "z": invalid if bad else valid}
                    schema = {"type": "object", "allOf": refs[::-1] if reverse else refs,
                              "y": {"$ref": "#/x"}, "x": inner, "z": valid if bad else invalid}
                    calls = []
                    tool = {"name": "excluded", "inputSchema": schema}
                    with self.subTest(direct=direct, reverse=reverse, bad=bad):
                        if bad:
                            with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                                page(tool, calls)
                            self.assertEqual(calls, ["first"])
                        else:
                            page(tool, calls)
                            self.assertEqual(calls, ["first", "more", "mcp_pack_missing_tool"])

    def test_invalid_optional_schema_cannot_conceal_an_active_uri(self):
        for dialect, _ in DIALECTS:
            for invalid in ({"type": "nonsense"}, {"multipleOf": 0}):
                for bad in (False, True):
                    inner = {"$ref": "#/y", **invalid}
                    last = {"$ref": "#/%GG"} if bad else {"type": "string"}
                    schema = {"$schema": dialect, "type": "object", "$ref": "#/x",
                              "x": inner, "y": last, "z": {"$ref": "#/%GG"}}
                    tool = {"name": "excluded", "inputSchema": schema}
                    calls = []
                    with self.subTest(dialect=dialect, invalid=invalid, bad=bad):
                        if bad:
                            with self.assertRaisesRegex(ValueError, "Invalid inputSchema"):
                                page(tool, calls)
                            self.assertEqual(calls, ["first"])
                        else:
                            page(tool, calls)
                            self.assertEqual(calls, ["first", "more", "mcp_pack_missing_tool"])

    def test_uri_keyword_inactive_in_its_final_dialect(self):
        inner = {"$id": "x", "$schema": DRAFT7, "properties": {"p": {"$dynamicRef": "#/%GG"}}}
        schema = {"type": "object", "allOf": [{"$ref": "#/y"}, {"$ref": "#/x/properties/p"}],
                  "y": {"$ref": "#/x"}, "x": inner}
        calls = []
        page({"name": "excluded", "inputSchema": schema}, calls)
        self.assertEqual(calls, ["first", "more", "mcp_pack_missing_tool"])

    def test_conditional_reference_on_child_preserves_annotation_scope(self):
        for array in (False, True):
            for reorder in (False, True):
                schema = dynamic("$dynamicRef", array)
                inner = schema["$defs"]["inner"]
                inner.update({"if": True, "then": {"$dynamicRef": inner.pop("$dynamicRef")}})
                key = "unevaluatedItems" if array else "unevaluatedProperties"
                if reorder:
                    inner[key] = inner.pop(key)
                with self.subTest(array=array, reorder=reorder):
                    check = generated.output_validator(schema)
                    self.assertTrue(check.is_valid({"child": [1] if array else {"x": 1}}))
                    self.assertFalse(check.is_valid({"child": [1, 2] if array else {"y": 1}}))

    def test_validation_keeps_integers_above_the_active_formatting_limit_compact(self):
        for sign in ("", "-"):
            for n in (640, 641, 4096, 4097, 5001):
                raw = sign + "9" * n
                with self.subTest(sign=sign, digits=n):
                    with patch.object(sys, "get_int_max_str_digits", return_value=640, create=True):
                        value = generated.schema_numbers(Decimal(raw))
                        self.assertEqual(value, Decimal(raw))
                        self.assertIs(type(value), int if n == 640 else Decimal)
                        rule = {"anyOf": [{"const": Decimal(raw)}, {"const": 1}]}
                        self.assertTrue(generated.validator(rule).is_valid(1))
                        self.assertFalse(generated.validator(rule).is_valid(2))

    def test_an_unencodable_binding_preserves_valid_fallback_calls(self):
        encode = generated.wire_arguments
        for error in (ValueError, OverflowError):
            def limited(args):
                if args.get("record_id") == 918:
                    raise error("integer conversion limit")
                return encode(args)

            with self.subTest(error=error), patch.object(generated, "wire_arguments", limited):
                self.assertEqual(lookups("918"), [1, 2])
                self.assertEqual(lookups("917"), [917])
