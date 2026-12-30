"""Optional malformed ancestors cannot erase independent schema destinations."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation import generated, verify_native
from automation.tool_schemas import schemas
from test_dependency_guards import DRAFT7
import test_review
from test_review7 import sent, server


def catalog(key, description, *, kind="string", data="same", direct=True, invalid=True):
    parent = {"type": "invalid" if invalid else "object", "note": data,
              "child": {"type": kind, "description": description}}
    path = "#/" + key + "/0"
    properties = {"a": {"$ref": path}}
    if direct:
        properties["b"] = {"$ref": path + "/child"}
    return [{"name": "read", "inputSchema": {"$schema": DRAFT7, key: [parent], "properties": properties}}]


class ExtensionDescendants(unittest.TestCase):
    setUp = test_review.SchemaChecks.setUp
    verify = test_review.SchemaChecks.verify

    def compare(self, left, right, same):
        original = deepcopy((left, right))
        peer = server({"tools": right})

        def native():
            with redirect_stdout(io.StringIO()):
                verify_native.session(peer, "v", "persistence", expected=schemas(left), probe=lambda *args: None)

        for verifier in (lambda: self.verify(left, right), native):
            if same:
                verifier()
            else:
                with self.assertRaisesRegex(ValueError, "schemas differ"):
                    verifier()
        self.assertFalse(sent(peer, "tools/call"))
        self.assertEqual((left, right), original)

    def test_independent_descendant_is_a_schema_in_both_catalog_readers(self):
        for key in ("extension", "prefixItems"):
            for invalid in (False, True):
                with self.subTest(key=key, invalid=invalid):
                    a, b = (catalog(key, label, invalid=invalid) for label in ("A", "B"))
                    for tool in (a[0], b[0]):
                        check = generated.validator(tool["inputSchema"])
                        self.assertTrue(check.is_valid({"b": "ok"}))
                        self.assertFalse(check.is_valid({"b": 1}))
                    self.compare(a, b, True)

    def test_nested_pointer_keeps_schema_sets_but_never_sorts_neighboring_data(self):
        def wrapped(order, neighbor):
            tools = catalog("extension", "A")
            doc = tools[0]["inputSchema"]
            doc["extension"][0]["child"] = [{"type": "invalid", "required": neighbor,
                                                "part/a": {"required": order}}]
            doc["properties"]["b"] = {"$ref": "#/extension/0/child/0"}
            doc["properties"]["c"] = {"$ref": "#/extension/0/child/0/part~1a"}
            return tools

        keys = ["x", "y"]
        initial = wrapped(keys, keys)
        self.compare(initial, wrapped(keys[::-1], keys), True)
        self.compare(initial, wrapped(keys, keys[::-1]), False)
        self.compare(initial, wrapped(["z"], keys), False)

    def test_schema_constraints_literal_siblings_and_unselected_descriptions_are_data(self):
        for key in ("extension", "prefixItems"):
            with self.subTest(key=key):
                initial = catalog(key, "A")
                self.compare(initial, catalog(key, "A", kind="number"), False)
                self.compare(initial, catalog(key, "A", data="changed"), False)
                self.compare(catalog(key, "A", data={"description": True}),
                             catalog(key, "A", data={"description": 1}), False)
                self.compare(catalog(key, "A", direct=False), catalog(key, "B", direct=False), False)
