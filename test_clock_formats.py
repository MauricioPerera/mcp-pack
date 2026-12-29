"""A declared full time must survive validation with and without optional extras."""
import unittest

from jsonschema import Draft202012Validator, FormatChecker

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7


class ClockFormats(unittest.TestCase):
    def test_time_format_is_checked_locally_and_on_the_wire(self):
        old = (dict(FormatChecker.checkers), dict(Draft202012Validator.FORMAT_CHECKER.checkers))
        rule = {"type": "string", "format": "time"}
        for dialect in (DRAFT7, "https://json-schema.org/draft/2019-09/schema", CURRENT):
            schema = {"$schema": dialect, "type": "object", "required": ["at"],
                      "properties": {"at": rule}}
            tool = {"name": "read", "inputSchema": schema, "outputSchema": schema,
                    "annotations": {"readOnlyHint": True}}
            with self.subTest(dialect=dialect):
                self.assertEqual(generated.cases(tool)[0], [{"at": "12:00:00Z"}])
                for value in ("12:00:00Z", "15:23:21.125+03:30", "23:59:59-07:00", "00:00:00z"):
                    generated.check_result(tool, {"content": [], "structuredContent": {"at": value}})
        self.assertEqual(old, (FormatChecker.checkers, Draft202012Validator.FORMAT_CHECKER.checkers))

    def test_bad_time_is_not_accepted_to_make_the_fixture_pass(self):
        rule = {"type": "string", "format": "time"}
        for value in ("bad", "12:00", "12:00:00", "24:01:00Z", "01:60:00Z", "01:00:10+25:00",
                      "12:00:00Ztail", "01:02:03+00:90"):
            tool = {"outputSchema": {"properties": {"at": rule}}}
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "outputSchema"):
                generated.check_result(tool, {"content": [], "structuredContent": {"at": value}})
