"""The same safe record key must be used in generated and persistence sessions."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation import generated
from automation.records import Records
from automation.tool_schemas import schemas
from test_numeric_dialects import DRAFT7
from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


PATTERN = {"type": "string", "pattern": "^rec-[0-9]+$"}


def catalogs(rule):
    direct = obj(recordId=rule)
    yield direct
    yield {"type": "object", "allOf": [direct]}
    yield {"type": "object", "properties": direct["properties"], "allOf": [{"required": ["recordId"]}]}
    yield {"type": "object", "$ref": "#/$defs/params", "$defs": {"params": direct}}
    yield {"type": "object", "allOf": [{"$ref": "#/$defs/params"}], "$defs": {"params": direct}}
    yield {"type": "object", "$schema": DRAFT7, "$ref": "#/definitions/params",
           "definitions": {"params": direct}, "required": ["ignoredId"]}
    yield {"type": "object", "allOf": [{"$id": "embedded", "$ref": "#/$defs/params",
                                      "$defs": {"params": direct}}]}


def fixture(schema):
    writer, reader, get = lookup_tools()
    get["inputSchema"] = schema
    return [get, writer, reader]


def exercise(tools, receipt):
    calls = []

    def invoke(name, args):
        calls.append((name, args))
        return {"content": [], "structuredContent": receipt if name == "put" else {}}

    with redirect_stdout(io.StringIO()):
        generated.exercise(tools, invoke)
    return calls


class ReviewLookups(unittest.TestCase):
    def test_effective_required_and_pattern_in_generated_calls(self):
        for value, rule in ((101, INTEGER), ("rec-101", PATTERN)):
            for schema in catalogs(rule):
                catalog = fixture(schema)
                before = deepcopy(catalog)
                with self.subTest(schema=schema):
                    calls = exercise(catalog, {"id": value})
                    self.assertEqual([k for k, _ in calls], ["put", "list", "get"])
                    self.assertEqual(calls[-1][1], {"recordId": value})
                    self.assertEqual(catalog, before)

    def test_bound_key_preserves_other_required_arguments(self):
        rule = obj(recordId=PATTERN, page={"const": 4})
        calls = exercise(fixture(rule), {"recordId": "rec-39"})
        self.assertEqual(calls[-1], ("get", {"recordId": "rec-39", "page": 4}))

    def test_an_id_is_not_an_absence_check_when_no_reader_exists(self):
        for schema in catalogs(INTEGER):
            with self.subTest(schema=schema):
                self.assertIsNone(Records(fixture(schema)[:2]).plan)

    def test_constraints_and_effect_filters_apply_to_bound_keys(self):
        for mode in ("open", "sensitive", "unsafe", "unspecified", "incompatible", "oversize"):
            catalog = fixture(obj(recordId=PATTERN))
            read, value = catalog[0], "rec-101"
            if mode == "open":
                read["annotations"] = {"readOnlyHint": True, "openWorldHint": True}
            if mode == "sensitive":
                read["inputSchema"]["properties"]["api_key"] = {"type": "string"}
            if mode == "unsafe":
                read["annotations"] = {"readOnlyHint": True, "destructiveHint": True}
            if mode == "unspecified":
                read["annotations"] = {}
            if mode == "incompatible":
                value = "bad-key"
            if mode == "oversize":
                value = "rec-" + "8" * 4100
            with self.subTest(mode=mode):
                self.assertNotIn("get", [name for name, _ in exercise(catalog, {"id": value})])
                if mode not in ("incompatible", "oversize"):
                    self.assertIsNone(Records(catalog).lookup)

    def persistence(self, schema, *, ack, text=False, change=False, broken=False):
        calls = []

        def handle(db, name, args, phase):
            if name == "put":
                index = len(db) + 1
                value = "rec-" + str(index + 100) if text else index + 100
                db.append(dict(args, id=index, recordId=value))
                if ack == "none":
                    return {"ok": True}
                return {"id": index} if ack == "generic" else {"recordId": value}
            if name == "get":
                calls.append(args["recordId"])
                if broken:
                    raise ValueError("failed actual lookup")
                return next((row for row in db if row["recordId"] == args["recordId"]), {})
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if change and phase and rows:
                rows[0]["recordId"] = 500
            return {"rows": rows}

        probe, _ = sessions(fixture(schema), handle)
        self.assertIsNotNone(probe.lookup)
        expected = ["rec-101", "rec-102", "rec-103"] if text else [101, 102, 103]
        self.assertEqual(calls, expected * 3)

    def test_effective_keys_and_pattern_in_all_four_sessions(self):
        for text, rule in ((False, INTEGER), (True, PATTERN)):
            for schema in catalogs(rule):
                with self.subTest(schema=schema):
                    self.persistence(schema, ack="specific", text=text)

    def test_first_observation_supplies_a_specific_key_after_partial_receipts(self):
        for receipt in ("none", "generic"):
            for rule in (INTEGER, PATTERN):
                with self.subTest(receipt=receipt, rule=rule):
                    self.persistence(obj(recordId=rule), ack=receipt, text=rule == PATTERN)

    def test_confirmed_lookup_must_run_and_remain_stable(self):
        with self.assertRaisesRegex(ValueError, "failed actual lookup"):
            self.persistence(obj(recordId=PATTERN), ack="specific", text=True, broken=True)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.persistence(obj(recordId=INTEGER), ack="none", change=True)

    def test_equivalent_signature_allows_documentation_and_required_order(self):
        catalog = fixture(obj(recordId=INTEGER))
        connect = dict(catalog[1], name="connect", inputSchema=obj(sourceId=INTEGER, targetId=INTEGER))
        catalog.append(connect)
        probe = Records(catalog)
        self.assertEqual(probe.mode, "directed")
        for target in (0, -1):
            live = deepcopy(catalog)
            rule = live[target]["inputSchema"]
            if target == 0:
                rule["properties"]["recordId"]["description"] = "Server key"
            else:
                rule["required"].reverse()
            with self.subTest(target=target):
                self.assertEqual(schemas(catalog), schemas(live))
                probe.check_live(live)

    def test_real_constraint_and_literal_changes_still_stop_before_calls(self):
        catalog = fixture(obj(recordId=INTEGER))
        catalog[0]["inputSchema"]["properties"]["extra"] = {"const": {"description": "old"}}
        probe = Records(catalog)
        for target in ("constraint", "literal", "effects"):
            live = deepcopy(catalog)
            fields = live[0]["inputSchema"]["properties"]
            if target == "constraint":
                fields["recordId"]["minimum"] = 2
            elif target == "literal":
                fields["extra"]["const"]["description"] = "new"
            else:
                live[0]["annotations"]["readOnlyHint"] = 1
            with self.subTest(target=target), self.assertRaises(ValueError):
                probe.check_live(live)
