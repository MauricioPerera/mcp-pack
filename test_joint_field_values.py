"""Nested objects, type unions and numeric intersections use one sampling budget."""
from copy import deepcopy
from decimal import Decimal
from itertools import permutations
import unittest

from automation import generated
from automation.records import Records
from test_condition_equivalence import DRAFT4
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_review_lookups import INTEGER, obj


TEXT = {"type": "string"}


class JointFieldValues(unittest.TestCase):
    def check(self, schema, expected):
        catalog = tools()
        writer = catalog[0]
        writer["inputSchema"] = schema
        original = deepcopy(catalog)
        generated.check_schemas(catalog)
        if expected:
            self.assertTrue(generated.validator(schema, exact=True).is_valid(generated.schema_numbers(expected)))
        actual = generated.cases(writer)[0]
        self.assertEqual(actual, [expected] if expected else [])
        if expected:
            self.assertTrue(generated.validator(schema, exact=True).is_valid(generated.schema_numbers(actual[0])))
        self.assertEqual(bool(Records(catalog).plan), bool(expected))
        self.assertEqual(catalog, original)

    def test_remaining_union_types_when_the_first_kind_fails(self):
        for types in (["integer", "string"], ["string", "integer"]):
            for limit in ({"minimum": 4, "maximum": 3}, {"not": INTEGER}):
                kind = {"type": types, **limit}
                for parts in permutations([obj(kind=kind), obj(data=TEXT)]):
                    with self.subTest(parts=parts):
                        self.check({"type": "object", "allOf": list(parts)}, {"data": "sample", "kind": "sample"})

    def test_other_types_still_obey_the_intersection_and_all_constraints(self):
        for remaining, expected in (("boolean", False), ("null", None), ("object", {})):
            kind = {"allOf": [{"type": ["integer", remaining, "string"]},
                              {"type": [remaining, "number"]}, {"not": INTEGER}]}
            with self.subTest(remaining=remaining):
                self.check(obj(data=TEXT, kind=kind), {"data": "sample", "kind": expected})
        self.check(obj(data=TEXT, kind={"type": ["integer", "string"], "not": {"type": ["number", "string"]}}), None)

    def test_a_single_object_can_need_reconstruction_in_its_own_resource(self):
        for dialect, _ in DIALECTS:
            for parts in ([{}, {"const": 42}], [{"const": 42}, {}]):
                child = {"allOf": parts}
                local = {"$id": "local", "definitions": {"kind": child},
                         **obj(options=obj(kind={"$ref": "#/definitions/kind"}))}
                with self.subTest(dialect=dialect, parts=parts):
                    self.check({"$schema": dialect, **obj(data=TEXT, options=obj(kind=child))},
                               {"data": "sample", "options": {"kind": 42}})
                    self.check({"$schema": dialect, "definitions": {"kind": {"const": 9}},
                                **obj(data=TEXT, body=local)},
                               {"data": "sample", "body": {"options": {"kind": 42}}})

    def test_split_bounds_and_step_in_every_order(self):
        for parts in permutations([INTEGER, {"minimum": 5}, {"multipleOf": 3}]):
            with self.subTest(parts=parts):
                self.check(obj(data=TEXT, kind={"allOf": list(parts)}), {"data": "sample", "kind": 6})

    def test_exact_steps_exclusions_and_negative_maxima(self):
        for pieces, value in (([INTEGER, {"maximum": -5}, {"multipleOf": 3}], -6),
                              ([INTEGER, {"minimum": 10}, {"multipleOf": 3}, {"multipleOf": 4}], 12),
                              ([INTEGER, {"exclusiveMinimum": 9007199254740993}, {"multipleOf": 5}],
                               9007199254740995),
                              ([{"type": "number"}, {"exclusiveMinimum": Decimal("0.6")},
                                {"multipleOf": Decimal("0.15")}, {"multipleOf": Decimal("0.2")}], 1.2)):
            for parts in (pieces, pieces[::-1]):
                with self.subTest(parts=parts):
                    self.check(obj(data=TEXT, kind={"allOf": parts}), {"data": "sample", "kind": value})
        old = [INTEGER, {"minimum": 6, "exclusiveMinimum": True}, {"multipleOf": 3}]
        self.check({"$schema": DRAFT4, **obj(data=TEXT, kind={"allOf": old})}, {"data": "sample", "kind": 9})

    def test_impossible_windows_and_inexact_literals_remain_unsampled(self):
        for parts in ([INTEGER, {"minimum": 5}, {"maximum": 5}, {"multipleOf": 3}],
                      [{"type": "number"}, {"multipleOf": Decimal("0.1")}, {"minimum": Decimal("0.300000000000001")},
                       {"maximum": Decimal("0.399999999999999")}],
                      [{"type": "number"}, {"const": Decimal("1.000000000000000000001")}]):
            with self.subTest(parts=parts):
                self.check(obj(data=TEXT, kind={"allOf": parts}), None)

    def test_nested_limits_conflicts_and_exhausted_budget_remain_closed(self):
        deep = {"allOf": [{}, {"const": 42}]}
        for _ in range(7):
            deep = obj(child=deep)
        self.assertEqual((generated.SAMPLE_WORK, generated.SAMPLE_DEPTH, generated.SAMPLE_FIELDS), (128, 7, 40))
        for kind in (obj(kind={"allOf": [{"const": 1}, {"const": 42}]}), deep,
                     obj(**{f"k{i}": INTEGER for i in range(41)}),
                     {"allOf": [{}] * 128 + [{"type": ["integer", "string"]}, {"not": INTEGER}]}):
            with self.subTest(kind=kind):
                self.check(obj(data=TEXT, kind=kind), None)
