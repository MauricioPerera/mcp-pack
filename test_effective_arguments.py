"""Effect hints and the final JSON message must both authorize a probe."""
from copy import deepcopy
import unittest

from automation import generated, persistence
from automation.records import Records
from test_persistence import tools
from test_review_lookups import PATTERN, exercise, fixture, obj


class EffectiveArguments(unittest.TestCase):
    def test_non_boolean_hints_cannot_authorize_reads_or_writes(self):
        for key in ("readOnlyHint", "openWorldHint", "destructiveHint", "idempotentHint"):
            for invalid in (1, 0, "false", None, []):
                for index in (0, 1):
                    catalog = tools()
                    tool = catalog[index]
                    tool["annotations"].update({"destructiveHint": False, "openWorldHint": False,
                                                key: invalid})
                    with self.subTest(key=key, invalid=invalid, tool=tool["name"]):
                        self.assertEqual(generated.cases(tool)[0], [])
                        self.assertIsNone(persistence.Probe(catalog).plan)
                        self.assertNotIn(tool["name"], [k for k, _ in exercise(catalog, {})])

    def test_bad_hint_container_never_authorizes_a_call(self):
        for hints in (None, 3, [True], "read"):
            writer, reader = tools()
            writer["annotations"] = hints
            with self.subTest(hints=hints):
                self.assertEqual(generated.cases(writer)[0], [])
                self.assertIsNone(persistence.Probe([writer, reader]).plan)
                self.assertEqual(exercise([writer, reader], {}), [("list", {})])

    def test_bound_or_persistent_lookup_also_checks_effects(self):
        for key in ("destructiveHint", "openWorldHint"):
            for value in (True, 1, "true", False):
                catalog = fixture(obj(recordId=PATTERN))
                catalog[0]["annotations"] = {"readOnlyHint": True, key: value}
                with self.subTest(key=key, value=value):
                    calls = exercise(catalog, {"id": "rec-101"})
                    self.assertEqual(("get", {"recordId": "rec-101"}) in calls, value is False)
                    self.assertEqual(bool(Records(catalog).lookup), value is False)

    def test_required_only_pattern_and_nested_arguments_never_travel(self):
        for key in ("token", "Password", "SECRET", "api_key", "api-key", "apiKey", "authorization"):
            required = {"type": "object", "required": [key]}
            for rule in (required, {**required, "patternProperties": {"^" + key + "$": {"type": "string"}}},
                         obj(meta=required), obj(items={"type": "array", "items": required})):
                writer, reader = tools()
                writer["inputSchema"] = {"type": "object", "allOf": [
                    {"properties": {"parent_id": {"type": "integer"}}}, writer["inputSchema"], rule]}
                with self.subTest(key=key, rule=rule):
                    self.assertEqual(generated.cases(writer)[0], [])
                    self.assertIsNone(Records([writer, reader]).plan)
                    self.assertEqual(exercise([writer, reader], {}), [("list", {})])

    def test_sensitive_optional_examples_are_local_and_values_are_not_names(self):
        tool = tools()[1]
        optional = {"type": "object", "required": ["token"]}
        tool["inputSchema"]["properties"] = {"filters": {"type": "array", "items": optional}}
        self.assertEqual(generated.cases(tool)[0], [{}])
        self.assertEqual(exercise([tool], {}), [("list", {})])
        tool["inputSchema"] = obj(tokenCount={"const": "token"})
        self.assertEqual(generated.cases(tool)[0], [{"tokenCount": "token"}])

    def test_persistence_checks_final_message_after_binding(self):
        tool = tools()[0]
        message = {"data": "sample", "envelope": [{"API-KEY": "sample"}]}
        original = deepcopy(message)
        calls = []
        with self.assertRaisesRegex(ValueError, "Invalid persistence arguments"):
            persistence.checked_call(tool, message, lambda *args: calls.append(args))
        self.assertEqual(calls, [])
        self.assertEqual(message, original)
