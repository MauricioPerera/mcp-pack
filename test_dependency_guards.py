"""Triggered schemas and key requirements share the current instance."""
import unittest

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7
import test_reference_modes


DRAFT2019 = "https://json-schema.org/draft/2019-09/schema"
DIALECTS = ((DRAFT7, "dependencies"), (DRAFT2019, "dependentSchemas"),
            (CURRENT, "dependentSchemas"))
X = {"required": ["x"]}
REF = {"$ref": "#"}


class DependencyGuards(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_trigger_and_complement_stop_before_the_first_call(self):
        for dialect, keyword in DIALECTS:
            trigger = {keyword: {"x": REF}}
            fallback = {"if": X, "else": REF}
            for body in ({**trigger, **fallback}, {**fallback, **trigger},
                         {"allOf": [trigger, fallback]}, {"allOf": [fallback, trigger]}):
                with self.subTest(dialect=dialect, body=body):
                    self.stop({"$schema": dialect, **body})

    def test_key_dependencies_can_imply_a_local_recursive_branch(self):
        for dialect, keyword in DIALECTS:
            keys = "dependencies" if dialect == DRAFT7 else "dependentRequired"
            doc = {"$schema": dialect, "definitions": {"branch": {keyword: {"y": REF}}},
                   "allOf": [X, {keys: {"x": ["y"]}}, {"$ref": "#/definitions/branch"}]}
            with self.subTest(dialect=dialect):
                self.stop(doc)
                self.stop({"$schema": dialect, "if": {keyword: {"x": False}},
                           "then": {"if": {"not": X}, "then": REF}, "else": REF})

    def test_unknown_and_unreachable_dependencies_are_safe(self):
        for dialect, keyword in DIALECTS:
            with self.subTest(dialect=dialect):
                trigger = {keyword: {"x": REF}}
                check = generated.output_validator({"$schema": dialect, **trigger})
                self.assertTrue(check.is_valid({}))
                for doc in ({"if": X, "else": trigger},
                            {"anyOf": [X, trigger]},
                            {keyword: {"x": {"if": X, "else": REF}}}):
                    check = generated.output_validator({"$schema": dialect, **doc})
                    for sample in ({}, {"x": 1}):
                        self.assertTrue(check.is_valid(sample))

    def test_dependency_keeps_the_callers_evaluation_mode(self):
        for dialect, keyword in DIALECTS:
            with self.subTest(dialect=dialect):
                branch = {"allOf": [X, {keyword: {"x": {"allOf": [False, REF]}}}]}
                self.stop({"$schema": dialect, "anyOf": [branch, {"if": X, "else": REF}]})
                check = generated.output_validator({"$schema": dialect, "anyOf": [branch, True]})
                self.assertTrue(check.is_valid({}))
                check = generated.output_validator({"$schema": dialect, "not": branch})
                self.assertTrue(check.is_valid({}))
                self.assertTrue(check.is_valid({"x": 1}))

    def test_ignored_keywords_and_descent_into_data(self):
        for dialect, keyword in DIALECTS:
            inactive = "dependentSchemas" if dialect == DRAFT7 else "dependencies"
            with self.subTest(dialect=dialect):
                doc = {"$schema": dialect, inactive: {"x": REF},
                       keyword: {"x": {"properties": {"child": REF}}}}
                check = generated.output_validator(doc)
                self.assertTrue(check.is_valid({"x": 1, "child": {"x": 2}}))
