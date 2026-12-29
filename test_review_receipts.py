"""A receipt belongs to a distinct row at a position the active schema describes."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation import generated
from automation.record_ids import returned_ids
from automation.record_layout import parent_field
from test_dependency_guards import CURRENT, DRAFT7, DRAFT2019
from test_label_positions import select
from test_owner_identity import INTEGER, TEXT, obj
from test_record_identity import lookup_tools
from test_record_paths import VALUE
import test_owner_identity


def change_list(name, value):
    if name == "list":
        for row in value["rows"]:
            row["id"] += 1000
    return value


class ReviewReceipts(unittest.TestCase):
    sessions = test_owner_identity.OwnerIdentity.sessions

    def check_receipt(self, output, ack):
        opts = dict(output=output, ack=ack, parent="parent_id")
        self.assertEqual(self.sessions(**opts), ("parent", [None, 1, 2]))
        with self.assertRaisesRegex(ValueError, "identity"):
            self.sessions(**opts, query=False, alter=change_list)

    def test_optional_metadata_cannot_hide_a_receipt(self):
        rule = obj(id=INTEGER)
        rule["properties"]["version"] = INTEGER
        for extra in ({}, {"version": 2}):
            with self.subTest(extra=extra):
                self.check_receipt(obj(data=rule), lambda r: {"data": {"id": r["id"], **extra}})

    def test_tuple_prefix_and_tail_are_position_specific(self):
        receipt = obj(id=INTEGER)
        for dialect, prefix, tail in ((CURRENT, "prefixItems", "items"),
                                      (DRAFT2019, "items", "additionalItems"),
                                      (DRAFT7, "items", "additionalItems")):
            for first in (True, False):
                array = {"type": "array", prefix: [receipt if first else TEXT],
                         tail: False if first else receipt}
                output = {"$schema": dialect, **obj(data=array)}

                def ack(row):
                    head = [] if first else ["info"]
                    return {"data": head + [{"id": row["id"]}]}

                with self.subTest(dialect=dialect, first=first):
                    self.check_receipt(output, ack)

    def test_empty_and_inactive_positions_cannot_confirm_a_parent(self):
        writer = lookup_tools()[0]
        writer["inputSchema"]["properties"]["parent_id"] = INTEGER
        for dialect, rule, reported in ((DRAFT7, {"prefixItems": [obj(id=INTEGER)]}, [{"id": 5}]),
                                        (CURRENT, {"items": obj(id=INTEGER)}, []),
                                        (CURRENT, {"prefixItems": [True, obj(id=INTEGER)]}, [{"id": 5}])):
            writer["outputSchema"] = {"$schema": dialect, **obj(data=rule)}
            with self.subTest(rule=rule):
                self.assertIsNone(parent_field(writer, {"data": "sample"}, observed={"data": reported}))

    def test_common_declarations_accompany_each_alternative(self):
        for op in ("anyOf", "oneOf"):
            choice = {op: [obj(id=INTEGER, version=t) for t in (INTEGER, TEXT)]}
            shared = obj(data=TEXT)
            for row in ({"allOf": [shared, choice]}, {**choice, **shared}):
                with self.subTest(op=op, row=row):
                    self.check_receipt(obj(data=row), lambda r: {"data": dict(r, version=2)})

    def test_original_value_selects_the_echo_branch_only(self):
        receipt = dict(obj(id=INTEGER), additionalProperties=False)
        for op in ("anyOf", "oneOf"):
            output = obj(data={op: [VALUE, receipt]})
            opts = dict(output=output, data=VALUE, parent="parent_id")
            with self.subTest(op=op):
                result = self.sessions(**opts, key=None, query=False, ack=lambda r: {"data": r["data"]})
                self.assertEqual(result, ("unavailable", [None] * 3))
                result = self.sessions(**opts, ack=lambda r: {"data": {"id": r["id"]}})
                self.assertEqual(result, ("parent", [None, 1, 2]))

    def test_missing_declared_identity_is_not_an_echo_alternative(self):
        root = {"type": "object", "properties": {"id": INTEGER}}
        for output, reply in ((root, {"ok": True}), (obj(data=root), {"data": {}})):
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, "identity"):
                self.sessions(output=output, parent="parent_id", ack=lambda r: reply, query=False)

    def test_audit_is_not_a_second_receipt_but_two_claims_are_ambiguous(self):
        self.check_receipt(obj(id=INTEGER), lambda r: {"id": r["id"], "audit": {"id": 999}})
        for field in ("other", "record"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "identity"):
                self.sessions(output=obj(id=INTEGER, **{field: obj(id=INTEGER)}),
                              ack=lambda r: {"id": r["id"], field: {"id": 999}}, query=False)

    def check_lookup(self, original, reply, expected):
        writer, _, get = lookup_tools()
        writer["inputSchema"]["properties"]["data"] = {"const": original}
        get["inputSchema"] = obj(recordId=INTEGER)
        queries = []

        def invoke(name, args):
            if name == "put":
                self.assertEqual(args, {"data": original})
                return {"content": [], "structuredContent": deepcopy(reply)}
            self.assertEqual(name, "get")
            queries.append(args["recordId"])
            return {"content": [], "structuredContent": {}}

        with redirect_stdout(io.StringIO()):
            generated.exercise([get, writer], invoke)
        self.assertEqual(returned_ids(reply, {"data": original}), expected)
        if expected:
            self.assertEqual(queries, [next(iter(expected.values()))])
        else:
            self.assertTrue(queries and set(queries) <= {1, 2})

    def test_the_complete_nested_value_outweighs_a_repeated_field(self):
        for original in ({"text": "sample"}, [{"text": "A"}, {"text": "B"}], [{}], []):
            value = dict(original, version=2) if isinstance(original, dict) else original
            row = {"text": "sample" if isinstance(original, dict) else "A", "recordId": 101, "data": value}
            for inner in (row, [row]):
                for metadata in ({}, {"audit": {"recordId": 999}}):
                    with self.subTest(original=original, inner=inner, metadata=metadata):
                        reply = {"id": 47, "data": inner, **metadata}
                        self.check_lookup(original, reply, {"recordId": 101})

    def test_changed_values_and_audits_never_supply_lookup_ids(self):
        for original, changed in (("sample", "changed"), ({"amount": 1}, {"amount": True}),
                                  ([1, 2], [2, 1]), ([], [1])):
            for data in (changed, {"recordId": 101, "data": changed}):
                with self.subTest(original=original, data=data):
                    self.check_lookup(original, {"id": 47, "data": data, "audit": {"id": 999}}, {})

    def test_distinct_acknowledgements_can_share_the_input_name(self):
        for field in ("record", "data"):
            for row in ({"recordId": 101}, [{"recordId": 101}]):
                with self.subTest(field=field, row=row):
                    self.check_lookup("sample", {"id": 47, field: row}, {"recordId": 101})
        original = {"id": 47, "text": "sample"}
        for echo in ({"id": 47}, dict(original, version=2)):
            with self.subTest(echo=echo):
                self.check_lookup(original, {"data": echo}, {})
        self.check_lookup(original, {"data": {"id": 101}}, {"id": 101})
        self.check_lookup("sample", {"data": [{"recordId": 101}, {"recordId": 102}]}, {})

    def test_unevaluated_positions_depend_on_active_annotations_and_dialect(self):
        fields = {"properties": {"data": True, "categories": True}}
        for dialect, pos in ((CURRENT, "prefixItems"), (DRAFT2019, "items")):
            arm = {**fields, "unevaluatedProperties": {pos: [True]}}
            with self.subTest(dialect=dialect):
                self.assertEqual(select(arm, dialect=dialect), "categories")
                self.assertIsNone(select(arm, dialect=dialect, fallback=False))
                self.assertEqual(select(arm, dialect=dialect, active=False), "tags")
                self.assertEqual(select(arm, dialect=DRAFT7), "tags")
            for cover in ({"patternProperties": {"^ta": True}}, {"additionalProperties": True},
                          {"allOf": [{"properties": {"tags": True}}]},
                          {"anyOf": [True, {"properties": {"tags": True}}]}):
                with self.subTest(dialect=dialect, cover=cover):
                    self.assertEqual(select({**arm, **cover}, dialect=dialect), "tags")
