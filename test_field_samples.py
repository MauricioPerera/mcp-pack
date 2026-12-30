"""A required field must satisfy all applicable fragments, regardless of their order."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_conjunctive_examples import conjunction
from test_dependency_guards import DIALECTS
from test_owner_identity import obj
from test_persistence import tools


class FieldSamples(unittest.TestCase):
    def check(self, catalog, expected):
        before = deepcopy(catalog)
        self.assertEqual(generated.cases(catalog[0])[0], [{"data": "sample", "kind": expected}])
        self.assertIsNotNone(Records(catalog).plan)
        self.assertEqual(catalog, before)

    def test_field_level_conjunctions_also_work_without_a_root_conjunction(self):
        for dialect, _ in DIALECTS:
            for parts in ([{}, {"const": 42}], [{"const": 42}, {}]):
                field = obj(kind={"allOf": parts})
                writer, read = tools()
                writer["inputSchema"] = {"$schema": dialect, **obj(data={"type": "string"},
                                         kind={"allOf": parts})}
                with self.subTest(dialect=dialect, parts=parts):
                    self.check(conjunction(field, **{"$schema": dialect}), 42)
                    self.check([writer, read], 42)

    def test_additional_applies_only_in_the_fragment_without_a_property_or_pattern(self):
        for dialect, _ in DIALECTS:
            for direct in ({}, {"properties": {"kind": {"const": 42}}},
                           {"patternProperties": {"^kind$": {"const": 42}}}):
                part = {"required": ["kind"], "additionalProperties": {"const": 9 if direct else 42}}
                part.update(direct)
                part.setdefault("properties", {})["data"] = {}
                with self.subTest(dialect=dialect, direct=direct):
                    self.check(conjunction(part, **{"$schema": dialect}), 42)

    def test_first_enum_is_not_lost_when_the_default_fails_another_fragment(self):
        for values in ([1, 2], [2, 1]):
            enum = obj(kind={"default": 2, "enum": values})
            bound = obj(kind={"maximum": 1})
            for parts in ((enum, bound), (bound, enum)):
                with self.subTest(parts=parts):
                    self.check(conjunction(*parts), 1)

    def test_intersected_types_apply_before_numeric_bounds(self):
        for wide in (["string", "integer"], ["string", "number"], "number"):
            for first, second in ((wide, "integer"), ("integer", wide)):
                parts = [obj(kind={"type": t}) for t in (first, second)]
                bound = obj(kind={"minimum": 41.5})
                with self.subTest(first=first, second=second):
                    self.check(conjunction(*parts, bound), 42)
                    self.check(conjunction(bound, *parts), 42)

    def test_unusable_declared_values_still_block_the_writer(self):
        for part in (obj(kind={"allOf": [{"const": 1}, {"const": 2}]}),
                     obj(kind={"allOf": [{"type": "integer"}, {"type": "string"}]}),
                     {"required": ["kind"], "properties": {"data": {}}, "additionalProperties": False}):
            catalog = conjunction(part)
            with self.subTest(part=part):
                self.assertEqual(generated.cases(catalog[0])[0], [])
                self.assertIsNone(Records(catalog).plan)

    def test_expensive_optional_branch_does_not_spend_the_minimums_budget(self):
        array = {"type": "integer"}
        for _ in range(3):
            array = {"type": "array", "minItems": 8, "items": array}
        for position in range(3):
            parts = [obj(first={"const": 1}), obj(second={"const": 2})]
            parts.insert(position, {"type": "object", "properties": {"optional": array}})
            read = tools()[1]
            read["inputSchema"] = {"type": "object", "allOf": parts}
            with self.subTest(position=position):
                self.assertEqual(generated.cases(read)[0], [{"first": 1, "second": 2}])
        self.assertEqual((generated.SAMPLE_WORK, generated.SAMPLE_DEPTH), (128, 7))
        read["inputSchema"] = obj(required_array=array)
        self.assertEqual(generated.cases(read)[0], [])
        read["inputSchema"] = {"type": "object", "allOf": [{}, *([{}] * 128), obj(a={"const": 1})]}
        self.assertEqual(generated.cases(read)[0], [])
