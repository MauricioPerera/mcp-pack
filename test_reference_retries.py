"""Repeated lookups retain valid resources and the right reference scope."""
import unittest

from jsonschema import Draft201909Validator, SchemaError
from referencing import Registry

from automation import generated
from test_dependency_guards import DIALECTS, DRAFT2019
from test_persistence import tools
from test_schema_resources import page


def extension_tool(dialect, read, multiple):
    tool = tools()[int(read)]
    key = "filter" if read else "data"
    field = {"properties": {key: {"$ref": "#/extension"}}, "required": [key]}
    extension = {"type": "string", "properties": {"nested": {"$id": "bad", "multipleOf": multiple}}}
    tool["inputSchema"] = {"$schema": dialect, "type": "object", "extension": extension,
                           **(field if read else {"allOf": [field]})}
    return tool, {key: "sample"}


def tree():
    branch = {"$id": "d", "$recursiveAnchor": True, "properties": {"inner": {"$recursiveRef": "#"}}}
    bridge = {"$id": "c", "$ref": "b"}
    return {"$schema": DRAFT2019, "$id": "https://example.invalid/b", "$recursiveAnchor": True,
            "required": ["b"], "properties": {"child": {"$ref": "c"}, "branch": {"$ref": "d"}},
            "$defs": {"bridge": bridge, "branch": branch}}


class ReferenceRetries(unittest.TestCase):
    def test_each_attempt_rejects_the_same_invalid_extension(self):
        for dialect, _ in DIALECTS:
            for read in (True, False):
                tool, args = extension_tool(dialect, read, 0)
                check = generated.validator(tool["inputSchema"], exact=True)
                for attempt in range(3):
                    with self.subTest(dialect=dialect, read=read, attempt=attempt):
                        with self.assertRaises(SchemaError):
                            check.is_valid(args)

    def test_invalid_extensions_do_not_generate_calls_but_valid_ones_do(self):
        for dialect, _ in DIALECTS:
            for read in (True, False):
                for multiple in (0, 1):
                    tool, args = extension_tool(dialect, read, multiple)
                    with self.subTest(dialect=dialect, read=read, multiple=multiple):
                        calls = []
                        page(tool, calls)
                        action = [tool["name"]] if multiple else []
                        self.assertEqual(calls, ["first", "more", *action, "mcp_pack_missing_tool"])
                        self.assertEqual(generated.cases(tool)[0], [args] if multiple else [])

    def test_a_failed_promotion_does_not_replace_or_poison_other_resources(self):
        for invalid in ({"$id": "known"}, {"$id": "broken", "properties": {
                "bad": {"$id": "inner", "multipleOf": 0}}}):
            doc = {"$defs": {"valid": {"$id": "known", "type": "integer"}},
                   "extension": invalid, "later": {"$id": "later", "type": "string"},
                   "properties": {"n": {"$ref": "known"}}}
            check = generated.validator(doc, exact=True)
            scope = check._resolver
            with self.subTest(invalid=invalid):
                for _ in range(2):
                    with self.assertRaises(SchemaError):
                        scope.lookup("#/extension")
                    self.assertTrue(check.is_valid({"n": 1}))
                    self.assertFalse(check.is_valid({"n": "1"}))
                    self.assertIs(scope.lookup("#/later").contents, scope.lookup("later").contents)

    def test_recursive_scope_restarts_after_a_non_recursive_bridge(self):
        doc = tree()
        check = generated.output_validator(doc, exact=True)
        reference = Draft201909Validator(doc, registry=Registry())
        for depth in (0, 1, 4):
            for valid in (False, True):
                data = {"b": 1, "branch": {"inner": {"b": 0} if valid else {}}}
                for _ in range(depth):
                    data = {"b": 1, "child": data}
                with self.subTest(depth=depth, valid=valid):
                    self.assertEqual(reference.is_valid(data), valid)
                    self.assertEqual(check.is_valid(data), valid)
                    if not valid:
                        with self.assertRaisesRegex(ValueError, "outputSchema mismatch"):
                            generated.check_result({"outputSchema": doc}, {"content": [], "structuredContent": data})

    def test_a_bridge_blocks_recursive_but_not_dynamic_rebinding(self):
        doc = tree()
        doc["$defs"]["bridge"]["$ref"] = "d"
        sample = {"b": 1, "child": {"inner": {}}}
        self.assertTrue(generated.output_validator(doc).is_valid(sample))
        doc["$schema"] = DIALECTS[-1][0]
        for node in (doc, doc["$defs"]["branch"]):
            del node["$recursiveAnchor"]
            node["$dynamicAnchor"] = "node"
        doc["$defs"]["branch"]["properties"]["inner"] = {"$dynamicRef": "#node"}
        check = generated.output_validator(doc)
        self.assertFalse(check.is_valid(sample))
        sample["child"]["inner"]["b"] = 2
        self.assertTrue(check.is_valid(sample))
