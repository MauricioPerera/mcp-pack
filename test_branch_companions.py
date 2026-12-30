"""Re-evaluate guards as a lookup grows and keep alternatives independent."""
from copy import deepcopy
from itertools import permutations
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, exercise, fixture, obj


BOUND = {"if": {"properties": {"recordId": {"const": 101}}}, "then": obj(flag={"const": 1})}


def choice(dialect, keyword, op, reverse=False):
    parts = [obj(flag={"const": 1}), obj(cursor={"const": 2})]
    deps = {"flag": obj(recordId=INTEGER, page={"const": 4}),
            "cursor": obj(recordId=INTEGER, page={"const": 9})}
    return {"$schema": dialect, "type": "object", keyword: deps, op: parts[::-1] if reverse else parts}


class BranchCompanions(unittest.TestCase):
    def check(self, schema, expected, identifier=101):
        catalog = fixture(schema)
        original = deepcopy(catalog)
        generated.check_schemas(catalog)
        check = generated.validator(schema, exact=True)
        calls = [("put", {"data": "sample"}), ("list", {})]
        if expected:
            self.assertTrue(generated.is_lookup(catalog[0]))
            self.assertTrue(all(check.is_valid(args) and args["recordId"] == identifier for args in expected))
            calls.append(("get", expected[0]))
        observed = exercise(catalog, {"id": identifier})
        self.assertEqual([name for name, _ in observed], [name for name, _ in calls])
        self.assertEqual(observed[:2], calls[:2])
        if expected:
            self.assertIn(observed[-1][1], expected)
        self.assertEqual(catalog, original)

    def test_later_condition_or_dependency_activates_earlier_guard(self):
        for dialect, keyword in DIALECTS:
            then = obj(page={"const": 4})
            for child in ({"if": {"required": ["flag"]}, "then": then}, {keyword: {"flag": then}}):
                for parts in permutations([child, BOUND]):
                    schema = {"$schema": dialect, **obj(recordId=INTEGER), "allOf": list(parts)}
                    with self.subTest(dialect=dialect, parts=parts):
                        self.check(schema, [{"recordId": 101, "flag": 1, "page": 4}])
                        self.check(schema, [{"recordId": 102}], identifier=102)

    def test_replacing_a_stale_arm_drops_its_incompatible_declarations(self):
        for dialect, _ in DIALECTS:
            for guard in ({"required": ["flag"]}, {"required": ["flag"], "properties": {"flag": {"const": 1}}}):
                child = {"if": guard, "then": obj(page={"const": 4}), "else": obj(page={"const": 9})}
                for parts in permutations([BOUND, child]):
                    schema = {"$schema": dialect, **obj(recordId=INTEGER), "allOf": list(parts)}
                    with self.subTest(dialect=dialect, parts=parts):
                        self.check(schema, [{"recordId": 101, "flag": 1, "page": 4}])
                        self.check(schema, [{"recordId": 102, "page": 9}], identifier=102)

    def test_each_choice_gets_its_own_dependencies_and_full_validation(self):
        for dialect, keyword in DIALECTS:
            for op in ("anyOf", "oneOf"):
                for reverse in (True, False):
                    schema = choice(dialect, keyword, op, reverse)
                    flag = {"recordId": 101, "flag": 1, "page": 4}
                    cursor = {"recordId": 101, "cursor": 2, "page": 9}
                    with self.subTest(dialect=dialect, op=op, reverse=reverse):
                        self.assertCountEqual(generated.required_fields(fixture(schema)[0]), ["page", "recordId"])
                        self.check(schema, [flag, cursor])
                        self.check({**schema, "not": {"required": ["flag"]}}, [cursor])
                        self.check({**schema, "not": {"required": ["cursor"]}}, [flag])

    def test_local_choice_and_dependency_supply_a_further_trigger(self):
        for dialect, keyword in DIALECTS:
            inner = {"$id": "resource", "definitions": {"key": {"const": 4}},
                     "anyOf": [obj(flag={"const": 1}), obj(cursor=INTEGER)],
                     keyword: {"flag": obj(page={"$ref": "#/definitions/key"}), "cursor": False}}
            outer = {"$schema": dialect, "definitions": {"key": {"const": 9}}, **obj(recordId=INTEGER),
                     "allOf": [inner, {"if": {"required": ["page"]}, "then": obj(mode={"const": "A"})}]}
            with self.subTest(dialect=dialect):
                self.check(outer, [{"recordId": 101, "flag": 1, "page": 4, "mode": "A"}])

    def test_ambiguous_exclusive_choice_oversize_and_contradictions_are_skipped(self):
        for dialect, keyword in DIALECTS:
            base = choice(dialect, keyword, "oneOf")
            for extra in ({"oneOf": base["oneOf"] * 2}, {"properties": {"page": False}},
                          {"required": [f"k{i}" for i in range(38)]}, {"allOf": [{}] * 128}):
                with self.subTest(dialect=dialect, extra=list(extra)):
                    self.check({**base, **extra}, [])
