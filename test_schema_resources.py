"""Validate compound documents per resource, through the publication path."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from types import SimpleNamespace
import unittest

from jsonschema import Draft7Validator, Draft202012Validator

from automation import generated, verify_native
from automation.tool_schemas import schema_json, schemas
from test_numeric_dialects import CURRENT, DRAFT7


def page(tool, requests, *, number="1"):
    """A second page makes the exact point of rejection observable."""
    catalog = json.dumps([tool]).replace('"NUMBER"', number)
    stream = io.StringIO()

    def replies():
        yield '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"v","capabilities":{"tools":{}}}}'
        yield '{"jsonrpc":"2.0","id":2,"result":{"tools":' + catalog + ',"nextCursor":"more"}}'
        for seq in range(3, 8):
            request = schema_json(stream.getvalue().splitlines()[-1])
            if request["id"] != seq:
                raise AssertionError(request)
            if request["method"] == "tools/list":
                answer = {"result": {"tools": []}}
            elif request["params"]["name"] == tool["name"]:
                answer = {"result": {"content": [], "structuredContent": {}}}
            else:
                answer = {"error": {"code": -32602, "message": "Unknown tool"}}
            yield json.dumps(dict(answer, jsonrpc="2.0", id=seq))

    peer = SimpleNamespace(stdin=stream, stdout=replies())
    try:
        with redirect_stdout(io.StringIO()):
            verify_native.session(peer, "v", "generated", expected=schemas(schema_json(catalog)))
    finally:
        for line in stream.getvalue().splitlines():
            req = schema_json(line)
            if req["method"] == "tools/list":
                requests.append(req["params"].get("cursor", "first"))
            elif req["method"] == "tools/call":
                requests.append(req["params"]["name"])


def compound(source, target):
    item = {"$id": "urn:example:item", "$ref": "urn:example:number", "minimum": 2}
    if target:
        item["$schema"] = target
    # A Draft 7 reference object ignores its own $id. Address it by pointer.
    ref = "urn:example:root#/$defs/item" if target == DRAFT7 else "urn:example:item"
    return {"$schema": CURRENT, "$id": "urn:example:root", "type": "object",
            "$defs": {"n": {"$schema": CURRENT, "$id": "urn:example:number", "type": "number"},
                      "item": item,
                      "source": {"$schema": source, "$id": "urn:example:source", "type": "object",
                                 "properties": {"v": {"$ref": ref}}}},
            "$ref": "urn:example:source"}


class SchemaResources(unittest.TestCase):
    def test_ref_siblings_use_the_target_dialect(self):
        classes = (Draft7Validator, Draft202012Validator)
        before = [(cls.descend, cls.evolve, dict(cls.VALIDATORS)) for cls in classes]
        for source in (DRAFT7, CURRENT):
            for target in (CURRENT, DRAFT7, None):
                schema = compound(source, target)
                original = deepcopy(schema)
                with self.subTest(source=source, target=target):
                    check = generated.validator(schema, exact=True)
                    self.assertTrue(check.is_valid({"v": 2}))
                    self.assertFalse(check.is_valid({"v": "2"}))
                    self.assertEqual(check.is_valid({"v": 1}), target == DRAFT7)
                    self.assertEqual(schema, original)
        self.assertEqual(before, [(cls.descend, cls.evolve, dict(cls.VALIDATORS)) for cls in classes])

    def test_valid_embedded_tuple_and_runtime_validation(self):
        inner = {"$schema": DRAFT7, "$id": "urn:example:tuple", "type": "array",
                 "items": [{"type": "integer"}], "additionalItems": False}
        schema = {"$schema": CURRENT, "type": "object", "$defs": {"tuple": inner},
                  "properties": {"data": {"$ref": "urn:example:tuple"}}}
        requests = []
        page({"name": "excluded", "inputSchema": schema}, requests)
        self.assertEqual(requests, ["first", "more", "mcp_pack_missing_tool"])
        check = generated.validator(schema)
        self.assertTrue(check.is_valid({"data": [1]}))
        self.assertFalse(check.is_valid({"data": [1, 2]}))
        self.assertFalse(check.is_valid({"data": ["x"]}))

    def test_invalid_embedded_resource_stops_an_excluded_tool_on_page_one(self):
        inner = {"$schema": DRAFT7, "$id": "urn:example:bad", "additionalItems": {"multipleOf": 0}}
        schema = {"$schema": CURRENT, "type": "object", "allOf": [{"$defs": {"bad": inner}}]}
        for key in ("inputSchema", "outputSchema"):
            requests = []
            tool = {"name": "excluded", "inputSchema": {"type": "object"}, key: schema}
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "Invalid " + key):
                    page(tool, requests)
                self.assertEqual(requests, ["first"])

    def test_literals_and_keyword_shaped_property_names_are_data(self):
        data = {"$schema": DRAFT7, "$id": "urn:example:data", "multipleOf": 0, "$ref": "#/missing"}
        child = {"const": data, "default": data, "examples": [data], "enum": [data]}
        schema = {"$schema": CURRENT, "type": "object", "x-metadata": data,
                  "properties": {"$schema": child, "$id": child, "$ref": child}}
        original = deepcopy(schema)
        check = generated.validator(schema)
        self.assertTrue(check.is_valid({"$schema": data, "$id": data, "$ref": data}))
        self.assertFalse(check.is_valid({"$schema": {}}))
        self.assertEqual(schema, original)
