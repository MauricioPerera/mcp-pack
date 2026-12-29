"""A validation path must reach its recursive reference on the same data."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, REF, X
import test_reference_modes


ABSENT = {"properties": {"x": False}}
TEXT = {"properties": {"x": {"type": "string"}}}


class ConditionPaths(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_complementary_value_guards_stop_before_writing(self):
        for dialect, _ in DIALECTS:
            for guard in (TEXT, {"$ref": "#/definitions/guard"}, {"minProperties": 1}):
                for inverse in (guard, {"not": guard}):
                    second = "else" if inverse == guard else "then"
                    doc = {"$schema": dialect, "type": "object", "definitions": {"guard": TEXT},
                           "allOf": [{"if": guard, "then": REF}, {"if": inverse, second: REF}]}
                    with self.subTest(dialect=dialect, guard=guard, second=second):
                        self.stop(doc)

    def test_size_and_pattern_can_cover_the_remaining_keys(self):
        for dialect, _ in DIALECTS:
            for first, second in (({"maxProperties": 0}, {"minProperties": 1}),
                                  (ABSENT, {"not": {"patternProperties": {"^x": False}}})):
                with self.subTest(dialect=dialect, first=first):
                    self.stop({"$schema": dialect, "type": "object",
                               "allOf": [{"if": first, "then": REF}, {"if": second, "then": REF}]})

    def test_distinct_values_scopes_and_patterns_can_have_an_exit(self):
        for dialect, _ in DIALECTS:
            for condition, data in (({"properties": {"y": {"type": "string"}}}, {"x": 3, "y": "ok"}),
                                    ({"properties": {"x": {"type": "integer"}}}, {"x": 3}),
                                    ({"patternProperties": {"^xy": False}}, {"x": 3})):
                doc = {"$schema": dialect, "allOf": [{"if": TEXT, "then": REF},
                                                    {"if": condition, "else": REF}]}
                with self.subTest(dialect=dialect, condition=condition):
                    self.assertTrue(generated.output_validator(doc).is_valid(data))

    def test_impossible_data_descent_is_skipped_only_on_its_path(self):
        for dialect, _ in DIALECTS:
            node = {"properties": {"x": {"allOf": [{"$ref": "#/definitions/part/properties/x"}]}}}
            base = {"$schema": dialect, "type": "object", "definitions": {"part": node}}
            use = {"$ref": "#/definitions/part"}
            with self.subTest(dialect=dialect):
                for body in ({"if": ABSENT, "then": use}, {"if": X, "else": use}):
                    check = generated.output_validator({**base, **body})
                    for data in ({}, {"x": None}, {"x": {"x": 2}}):
                        self.assertTrue(check.is_valid(data))
                check = generated.output_validator({**base, "allOf": [ABSENT, use]})
                self.assertTrue(check.is_valid({}))
                self.assertFalse(check.is_valid({"x": 1}))
                self.stop({**base, "if": X, "then": use})
                self.stop({**base, "allOf": [{"if": ABSENT, "then": use}, use]})
                self.stop({**base, "anyOf": [{"allOf": [ABSENT, use]}, True]})
