"""Use deterministic temporal samples while respecting declared wire formats."""
from datetime import datetime, timezone
import unittest

from automation import generated
from test_generated import tool


class GeneratedTemporal(unittest.TestCase):
    def test_unconstrained_duration_and_timestamp_pair(self):
        fields = {key: {"type": "string"} for key in ("duration", "time", "time_a", "time_b", "time_1")}
        spec = tool(fields, name="schedule")
        examples, _ = generated.cases(spec)
        self.assertEqual(len(examples), 1)
        self.assertEqual(generated.cases(spec)[0], examples)
        self.assertRegex(examples[0]["duration"], r"^[1-9][0-9]*[hms]$")
        for key in ("time", "time_a", "time_b", "time_1"):
            value = examples[0][key]
            self.assertRegex(value, r"^\d{4}-\d{2}-\d{2}T\d\d:\d\d:\d\dZ$")
            self.assertEqual(datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo, timezone.utc)

    def test_wire_format_and_explicit_examples_take_precedence(self):
        for rule, expected in (({"format": "time"}, "12:00:00Z"),
                               ({"format": "date"}, "2024-01-15"),
                               ({"maxLength": 5}, "12:00"),
                               ({"pattern": r"^\d\d:\d\d$"}, "12:00"),
                               ({"const": "noon"}, "noon"),
                               ({"examples": ["08:15"]}, "08:15")):
            with self.subTest(rule=rule):
                spec = tool({"time": {"type": "string", **rule}})
                self.assertEqual(generated.cases(spec)[0], [{"time": expected}])
        for rule, expected in (({"format": "duration"}, "PT1H"), ({"default": "3h"}, "3h"),
                               ({"enum": ["two minutes"]}, "two minutes")):
            with self.subTest(rule=rule):
                spec = tool({"duration": {"type": "string", **rule}})
                self.assertEqual(generated.cases(spec)[0], [{"duration": expected}])

    def test_restrictions_and_unrelated_strings_are_unchanged(self):
        text = {"type": "string"}
        fields = {k: text for k in ("text", "time_zone", "time_id", "timezone")}
        self.assertEqual(generated.cases(tool(fields))[0], [
            {"text": "sample", "time_zone": "UTC", "time_id": "sample", "timezone": "UTC"}])
        self.assertFalse(generated.cases(tool({"duration": {**text, "pattern": "^Z+$"}}))[0])
        self.assertFalse(generated.cases(tool({"duration": text}, annotations={"openWorldHint": True}))[0])
        self.assertFalse(generated.cases(tool({"time": text, "token": text}))[0])
