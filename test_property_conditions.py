"""A condition about an absent property constrains the current object only."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, REF, X
import test_reference_modes


class PropertyConditions(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_forbidden_property_and_dependency_cover_both_paths(self):
        for dialect, keyword in DIALECTS:
            trigger = {keyword: {"x": REF}}
            for impossible in (False, {"not": {}}, {"allOf": [True, False]}):
                absent = {"if": {"properties": {"x": impossible}}, "then": REF}
                for body in ({**trigger, **absent}, {**absent, **trigger},
                             {"allOf": [absent, {"if": X, "then": REF}]}):
                    with self.subTest(dialect=dialect, body=body):
                        self.stop({"$schema": dialect, "type": "object", **body})

    def test_multiple_keys_and_a_local_reference(self):
        for dialect, keyword in DIALECTS:
            absent = {"properties": {"x": {"$ref": "#/definitions/never"}, "y": False}}
            doc = {"$schema": dialect, "definitions": {"never": False}, "if": absent,
                   "then": REF, keyword: {"x": REF, "y": REF}}
            with self.subTest(dialect=dialect):
                self.stop(doc)
                doc[keyword] = {"x": REF}
                self.assertTrue(generated.output_validator(doc).is_valid({"y": None}))

    def test_child_keys_and_values_do_not_become_parent_conditions(self):
        for dialect, keyword in DIALECTS:
            for child, value in ((X, {}), ({"type": "integer"}, "text"),
                                 ({"properties": {"x": False}}, {"x": 1})):
                doc = {"$schema": dialect, "if": {"properties": {"child": child}},
                       "then": REF, keyword: {"x": REF}}
                with self.subTest(dialect=dialect, child=child):
                    check = generated.output_validator(doc)
                    self.assertTrue(check.is_valid({"child": value}))

    def test_absent_property_can_end_a_recursive_path(self):
        for dialect, keyword in DIALECTS:
            doc = {"$schema": dialect, "if": {"properties": {"x": False}},
                   "then": {keyword: {"x": REF}}, "else": {"properties": {"x": REF}}}
            with self.subTest(dialect=dialect):
                check = generated.output_validator(doc)
                self.assertTrue(check.is_valid({"x": {"x": {}}}))
                self.assertTrue(check.is_valid({}))
