"""Resolution is local, order independent and scoped to the referenced resource."""
from copy import deepcopy
import unittest

from automation import generated
from test_numeric_dialects import DRAFT7, CURRENT
from test_persistence import tools
from test_schema_resources import page


ROOT = "https://example.invalid/v1/root"


class ResourceIdentity(unittest.TestCase):
    def reject_before_call(self, output):
        writer, _ = tools()
        writer["outputSchema"] = output
        requests = []
        with self.assertRaisesRegex(ValueError, "Invalid outputSchema"):
            page(writer, requests)
        self.assertEqual(requests, ["first"])

    def check(self, output, data, valid=True):
        writer, _ = tools()
        writer["outputSchema"] = output
        original = deepcopy(output)
        generated.check_schemas([writer])
        reply = {"content": [], "structuredContent": data}
        if valid:
            generated.check_result(writer, reply)
        else:
            with self.assertRaisesRegex(ValueError, "outputSchema"):
                generated.check_result(writer, reply)
        self.assertEqual(output, original)

    def test_resolved_ids_are_unique_in_either_order(self):
        for left, right in (("./item", "item"), ("sub/../item", "item"),
                            ("item", "https://example.invalid/v1/item")):
            defs = {"a": {"$id": left}, "b": {"$id": right, "required": ["n"]}}
            for order in (defs, dict(reversed(list(defs.items())))):
                with self.subTest(ids=(left, right), order=list(order)):
                    self.reject_before_call({"$id": ROOT, "$ref": "item", "$defs": order})
        self.reject_before_call({"$id": ROOT, "$defs": {"a": {"$id": "root"}}})

    def test_anchor_collisions_and_independent_scopes(self):
        for key in ("$anchor", "$dynamicAnchor"):
            self.reject_before_call({"$id": ROOT, "$ref": "#a",
                                      "$defs": {"x": {"$anchor": "a"}, "y": {key: "a"}}})
        doc = {"$id": ROOT, "$ref": "one#a", "$defs": {
            "x": {"$id": "one", "$anchor": "a", "required": ["n"]},
            "y": {"$id": "two", "$anchor": "a", "required": ["m"]}}}
        self.check(doc, {"n": 1})
        self.check(doc, {"m": 1}, False)
        self.check({**doc, "$ref": "two#a"}, {"m": 1})

    def test_explicit_target_retains_its_own_base_in_both_phases(self):
        inner = {"$id": "inner", "$ref": "#/$defs/t", "$defs": {"t": {"required": ["n"]}}}
        doc = {"$schema": CURRENT, "$id": ROOT, "$defs": {"t": {}},
               "$ref": "#/custom/a", "custom": {"a": inner, "note": {"$id": 7}}}
        self.check(doc, {"n": 1})
        self.check(doc, {}, False)
        del inner["$defs"]["t"]
        self.reject_before_call(doc)

    def test_malformed_explicit_target_does_not_leak_internal_errors(self):
        for target in ({"items": {"$id": 7}}, {"$id": None}, {"$ref": 0},
                       {"properties": {"x": {"$id": ["bad"]}}}):
            with self.subTest(target=target):
                self.reject_before_call({"$ref": "#/custom/a", "custom": {"a": target}})

    def test_dependency_anchors_ignore_the_order_of_draft7_lists(self):
        deps = {"a": {"$ref": "#rule"}, "b": ["x"]}
        for order in (deps, dict(reversed(list(deps.items())))):
            doc = {"$schema": DRAFT7, "dependencies": order,
                   "definitions": {"rule": {"$id": "#rule", "required": ["x"]}}}
            with self.subTest(order=list(order)):
                self.check(doc, {"a": 1, "x": 1})
                self.check(doc, {"a": 1}, False)
                self.check(doc, {"b": 1}, False)

    def test_percent_escapes_are_checked_before_decoding(self):
        for key in ("%GG", "%", "%0", "%2x"):
            with self.subTest(key=key):
                defs = {key: {"type": "object"}}
                self.reject_before_call({"$id": ROOT, "$ref": key, "$defs": {"n": {"$id": key}}})
                self.reject_before_call({"$id": ROOT, "$defs": {"n": {"$id": key}}})
                self.reject_before_call({"$ref": "#/$defs/" + key, "$defs": defs})
                self.check({"$ref": "#/$defs/%25" + key[1:], "$defs": defs}, {})
        self.check({"$defs": {"café": {}}, "$ref": "#/$defs/caf%C3%A9"}, {})
