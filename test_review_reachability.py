"""Match preflight to the actual data locations reached by each applicator."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_persistence import tools
import test_reference_modes
from test_schema_resources import page


def covered(dialect, keyword, body):
    prefix = "#/properties/a/"
    rule = {**body, keyword: {"$ref": prefix + keyword}}
    return {"$schema": dialect, "properties": {"a": rule}}


def conditional(dialect, rule, arm, arrays=False):
    base = "#/" + arm + "/properties/x/"
    child = ({"items": {"$ref": base + "items"}} if arrays else
             {"properties": {"y": {"$ref": base + "properties/y"}}})
    return {"$schema": dialect, "if": {"properties": {"x": rule}},
            arm: {"properties": {"x": child}}}


class ReviewReachability(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def accepted(self, doc, samples):
        for factory in (generated.validator, generated.output_validator):
            check = factory(doc, exact=True)
            for value in samples:
                self.assertTrue(check.is_valid(value), value)
        calls = []
        page(dict(tools()[0], outputSchema=doc), calls)
        self.assertEqual(calls, ["first", "more", "put", "mcp_pack_missing_tool"])

    def test_array_coverage_by_contains_and_successful_adjacent_rules(self):
        for dialect, _ in DIALECTS[1:]:
            for body in ({"contains": True}, {"allOf": [{"items": True}]},
                         {"anyOf": [True, {"items": True}]},
                         {"if": {"type": "array"}, "then": {"items": True}},
                         {"$ref": "#/definitions/full"}):
                with self.subTest(dialect=dialect, body=body):
                    doc = covered(dialect, "unevaluatedItems", body)
                    doc["definitions"] = {"full": {"items": True}}
                    self.accepted(doc, [{}, {"a": [1, "two"]}])

    def test_object_coverage_from_nested_applicators_and_references(self):
        full = {"additionalProperties": True}
        for dialect, _ in DIALECTS[1:]:
            for body in ({"allOf": [full]}, {"anyOf": [True, full]},
                         {"allOf": [{"unevaluatedProperties": True}]},
                         {"$ref": "#/definitions/full"}):
                with self.subTest(dialect=dialect, body=body):
                    doc = covered(dialect, "unevaluatedProperties", body)
                    doc["definitions"] = {"full": full}
                    self.accepted(doc, [{}, {"a": {}}, {"a": {"x": 1, "y": 2}}])

    def test_coverage_does_not_suppress_annotation_collection_or_remaining_slots(self):
        for dialect, _ in DIALECTS[1:]:
            for keyword, body in (
                    ("unevaluatedItems", {"contains": {"type": "integer"}}),
                    ("unevaluatedItems", {"anyOf": [True, {"type": "string", "items": True}]}),
                    ("unevaluatedProperties", {"allOf": [{"properties": {"x": True}}]}),
                    ("unevaluatedProperties", {"anyOf": [True, {"required": ["x"],
                                                               "additionalProperties": True}]})):
                with self.subTest(dialect=dialect, body=body):
                    self.stop(covered(dialect, keyword, body))
            self.stop({"$schema": dialect, "anyOf": [{"additionalProperties": True}, {"$ref": "#"}],
                       "unevaluatedProperties": True})

    def test_field_type_can_exclude_the_entire_descent(self):
        values = [{}, {"x": "ok"}, {"x": {"y": 1}}, {"x": [0]}]
        for dialect, _ in DIALECTS:
            for arrays, kind in ((False, "object"), (True, "array")):
                for rule, arm in (({"type": "string"}, "then"), ({"type": kind}, "else"),
                                  ({"type": ["null", "string"]}, "then"),
                                  ({"$ref": "#/definitions/text"}, "then")):
                    with self.subTest(dialect=dialect, rule=rule, arm=arm, arrays=arrays):
                        doc = conditional(dialect, rule, arm, arrays)
                        doc["definitions"] = {"text": {"type": "string"}}
                        self.accepted(doc, values)

    def test_reachable_children_remain_checked_in_both_arms(self):
        for dialect, _ in DIALECTS:
            for arrays, kind in ((False, "object"), (True, "array")):
                for rule, arm in (({"type": ["string", kind]}, "then"), ({"type": "string"}, "else")):
                    with self.subTest(dialect=dialect, rule=rule, arm=arm, arrays=arrays):
                        self.stop(conditional(dialect, rule, arm, arrays))
