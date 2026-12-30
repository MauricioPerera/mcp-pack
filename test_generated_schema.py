"""Publication must exercise the same schema that was accepted on the wire."""
from contextlib import redirect_stdout
from decimal import Decimal
import io
import json
from types import SimpleNamespace
import unittest

from automation import generated, verify_native
from automation.tool_schemas import schema_json, schemas


def publish(prop, *, dialect=None, definitions=None, output=None, reply="1", number="0"):
    """Fake only the stdio peer. Keep the request, validator and JSON codecs real."""
    schema = {"type": "object", "properties": {"x": prop}, "required": ["x"]}
    if dialect:
        schema["$schema"] = dialect
    if definitions:
        schema["$defs"] = definitions
    tool = {"name": "read", "annotations": {"readOnlyHint": True}, "inputSchema": schema}
    if output:
        tool["outputSchema"] = {"type": "object", "properties": {"x": output}, "required": ["x"]}
    catalog = json.dumps([tool]).replace('"NUMBER"', number)
    messages = io.StringIO()
    calls = []

    def peer():
        yield '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}'
        yield '{"jsonrpc":"2.0","id":2,"result":{"tools":' + catalog + '}}'
        for seq in range(3, 6):
            request = schema_json(messages.getvalue().splitlines()[-1])
            if request["id"] != seq or request["method"] != "tools/call":
                raise AssertionError(request)
            if request["params"]["name"] == "mcp_pack_missing_tool":
                yield json.dumps({"jsonrpc": "2.0", "id": seq, "error": {"code": -32602, "message": "Unknown tool"}})
                return
            calls.append(request["params"]["arguments"]["x"])
            result = {"content": [{"type": "text", "text": "ok"}], "structuredContent": {"x": "REPLY"}}
            yield json.dumps({"jsonrpc": "2.0", "id": seq, "result": result}).replace('"REPLY"', reply)

    proc = SimpleNamespace(stdin=messages, stdout=peer())
    with redirect_stdout(io.StringIO()):
        verify_native.session(proc, "v", "generated", expected=schemas(schema_json(catalog)))
    return calls


class PublishedNumbers(unittest.TestCase):
    def test_exact_generated_argument(self):
        self.assertEqual(publish({"const": "NUMBER"}, number="9007199254740993.0"), [9007199254740993])
        for value in publish({"const": "NUMBER"}, number="1.0000000000000001"):
            self.assertEqual(value, Decimal("1.0000000000000001"))

    def test_exact_output_constraint_and_result(self):
        prop = {"const": "ok"}
        for minimum, reply in (("1.0000000000000001", "1"), ("1", "0.99999999999999999")):
            with self.subTest(minimum=minimum, reply=reply), self.assertRaisesRegex(ValueError, "outputSchema"):
                publish(prop, output={"minimum": "NUMBER"}, number=minimum, reply=reply)
        self.assertEqual(publish(prop, output={"minimum": "NUMBER"}, number="1.0000000000000001",
                                 reply="1.0000000000000001"), ["ok"])

    def test_integral_lengths_and_counts(self):
        for prop, expected in (({"type": "string", "minLength": 1.0, "maxLength": 3.0}, "sam"),
                               ({"type": "array", "minItems": 2.0, "items": {"const": 4}}, [4, 4])):
            with self.subTest(prop=prop):
                self.assertEqual(publish(prop), [expected])

    def test_tiny_multiple_never_rounds_to_zero(self):
        prop = {"type": "number", "multipleOf": "NUMBER", "minimum": 0}
        for value in publish(prop, number="1e-500"):
            self.assertGreaterEqual(value, 0)
        with self.assertRaises(ValueError):
            publish(prop, number="0")


class PublishedSequences(unittest.TestCase):
    def test_legacy_tuple_and_additional_items(self):
        for dialect in ("http://json-schema.org/draft-04/schema#", "http://json-schema.org/draft-06/schema#",
                        "http://json-schema.org/draft-07/schema#", "https://json-schema.org/draft/2019-09/schema"):
            prop = {"type": "array", "items": [{"enum": ["a"]}, {"enum": [7]}],
                    "minItems": 3, "additionalItems": {"enum": [True]}}
            with self.subTest(dialect=dialect):
                self.assertEqual(publish(prop, dialect=dialect), [["a", 7, True]])

    def test_modern_prefix_and_tail(self):
        prop = {"type": "array", "prefixItems": [{"const": "a"}, {"const": 7}], "minItems": 2,
                "items": False}
        self.assertEqual(publish(prop), [["a", 7]])
        self.assertEqual(publish(dict(prop, items={"const": "tail"}, minItems=3)), [["a", 7, "tail"]])
        self.assertEqual(publish(dict(prop, minItems=3)), [])
        self.assertEqual(publish({"type": "array", "maxItems": 0, "items": False}), [[]])

    def test_local_pointer_crosses_arrays_and_escaped_names(self):
        definitions = {"a/b~c": {"oneOf": [{"const": "first"}, {"const": 42}]}, "01": {"const": "key"}}
        for pointer, expected in (("#/$defs/a~1b~0c/oneOf/1", 42), ("#/$defs/01", "key")):
            with self.subTest(pointer=pointer):
                self.assertEqual(publish({"$ref": pointer}, definitions=definitions), [expected])

    def test_invalid_indices_and_recursion_are_bounded(self):
        definitions = {"choice": {"oneOf": [{"const": 1}]}}
        for index in ("-", "-1", "2", "00", "x"):
            with self.subTest(index=index):
                self.assertEqual(publish({"$ref": "#/$defs/choice/oneOf/" + index},
                                         definitions=definitions), [])
        self.assertEqual(publish({"$ref": "#/$defs/loop"}, definitions={"loop": {"$ref": "#/$defs/loop"}}), [])
        self.assertEqual(publish({"type": "array", "minItems": 9, "items": {"const": 1}}), [])

    def test_array_sampling_respects_shared_budget(self):
        schema = {"type": "array", "minItems": 3, "items": [{"const": i} for i in range(3)]}
        with self.assertRaises(ValueError):
            generated.sample(schema, schema, budget=[3])
