"""A field need not occur in properties to reach an outbound argument."""
import unittest

from automation import generated
from automation.persistence import checked_call
from automation.records import Records
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_schema_resources import page


class SensitiveArguments(unittest.TestCase):
    def test_required_only_fields_never_reach_the_generated_session(self):
        for dialect, _ in DIALECTS:
            for key in ("password", "SECRET", "token", "api_key", "api-key", "apiKey", "Authorization"):
                for form in ("direct", "allOf"):
                    writer, reader = tools()
                    schema = writer["inputSchema"]
                    schema["$schema"] = dialect
                    if form == "direct":
                        schema["required"].append(key)
                    else:
                        schema["allOf"] = [{"required": [key]}]
                    calls = []
                    with self.subTest(dialect=dialect, key=key, form=form):
                        page(writer, calls)
                        self.assertEqual(calls, ["first", "more", "mcp_pack_missing_tool"])
                        self.assertIsNone(Records([writer, reader]).plan)

    def test_sensitive_keys_inside_nested_read_arguments_are_filtered(self):
        reader = tools()[1]
        nested = {"type": "object", "required": ["token"]}
        reader["inputSchema"] = {"type": "object", "required": ["batch"],
                                 "properties": {"batch": {"type": "array", "items": nested}}}
        self.assertEqual(generated.cases(reader)[0], [])

    def test_final_arguments_are_checked_before_invoke(self):
        reader = tools()[1]
        for args in ({"token": "sample"}, {"records": [{"API_KEY": "sample"}]}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                checked_call(reader, args, lambda *_: self.fail("unexpected call"))

    def test_regular_values_and_partial_names_remain_available(self):
        writer = tools()[0]
        body = writer["inputSchema"]
        body["properties"]["data"] = {"const": "password"}
        body["required"].extend(["token_count", "authorizationMode"])
        self.assertEqual(generated.cases(writer)[0],
                         [{"data": "password", "token_count": "sample", "authorizationMode": "sample"}])
