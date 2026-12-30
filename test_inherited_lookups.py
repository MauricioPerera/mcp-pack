"""Required lookup keys follow the active guards and each branch's dependencies."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS, DRAFT7
from test_review_lookups import INTEGER, exercise, fixture, obj


KEY = {"required": ["recordId"]}
FLAG = {"required": ["flag"]}


class InheritedLookups(unittest.TestCase):
    def check(self, rule, **extra):
        catalog = fixture({"type": "object", **rule})
        before = deepcopy(catalog)
        self.assertCountEqual(generated.required_fields(catalog[0]), ["recordId", *extra])
        self.assertIsNone(Records(catalog[:2]).plan)
        calls = exercise(catalog, {"id": 101})
        self.assertEqual([name for name, _ in calls], ["put", "list", "get"])
        self.assertEqual(calls[-1][1]["recordId"], 101)
        self.assertTrue(generated.validator(catalog[0]["inputSchema"]).is_valid(calls[-1][1]))
        self.assertEqual(catalog, before)

    def test_true_false_and_required_guards_in_their_resource(self):
        for dialect, _ in DIALECTS:
            for guard, branch in ((True, "then"), (False, "else"), (FLAG, "then"),
                                  ({"allOf": [True, FLAG, {"type": ["array", "object"]}]}, "then"),
                                  ({"allOf": [FLAG, {"type": "array"}]}, "else")):
                ref = {"$ref": "#/definitions/guard"}
                for condition in (ref, {"allOf": [True, ref]}, {"allOf": [guard]}):
                    local = {"$id": "inner", "definitions": {"guard": guard}, "if": condition, branch: KEY}
                    with self.subTest(dialect=dialect, guard=guard, branch=branch, condition=condition):
                        self.check({"$schema": dialect, "definitions": {"guard": branch == "else"},
                                    "allOf": [local], **FLAG,
                                    "properties": {"flag": {"const": 1}, "recordId": INTEGER}}, flag=1)

    def test_root_dependencies_reach_each_alternative_before_intersection(self):
        for dialect, dependency in DIALECTS:
            names = "dependencies" if dialect == DRAFT7 else "dependentRequired"
            for op in ("anyOf", "oneOf"):
                for dep in ({names: {"a": ["recordId"], "b": ["recordId"]}},
                            {dependency: {"a": KEY, "b": {"$ref": "#/definitions/key"}}}):
                    branches = [obj(**{k: {"const": 1}, "recordId": INTEGER}) for k in "ab"]
                    for child in branches:
                        child["required"].remove("recordId")
                    for arms in (branches, [obj(recordId=INTEGER), obj(a=INTEGER)]):
                        with self.subTest(dialect=dialect, op=op, dep=dep, arms=arms):
                            self.check({"$schema": dialect, "definitions": {"key": KEY}, op: arms, **dep})

    def test_late_inherited_rules_and_local_triggers_chain_without_crossing_branches(self):
        for dialect, keyword in DIALECTS:
            branch = {"anyOf": [obj(a=INTEGER), obj(b=INTEGER)]}
            local = {keyword: {"a": KEY, "b": KEY}}
            for parts in ([branch, local], [local, branch]):
                with self.subTest(dialect=dialect, parts=parts):
                    self.check({"$schema": dialect, "allOf": parts})
            mixed = {"$schema": dialect, "anyOf": [obj(recordId=INTEGER),
                     {"allOf": [branch, {keyword: {"a": KEY}}]}]}
            self.assertFalse(generated.is_lookup(fixture(mixed)[0]))
            mixed["anyOf"][1]["allOf"][1][keyword]["b"] = KEY
            self.assertTrue(generated.is_lookup(fixture(mixed)[0]))

    def test_optional_unresolved_and_recursive_guards_remain_unproven(self):
        for dialect, dependency in DIALECTS:
            for guard in ({"$ref": "#/missing"}, {"$ref": "#/if"},
                          {"allOf": [True, FLAG]}, {"properties": {"flag": {"const": 1}}}):
                schema = {"$schema": dialect, "if": guard, "then": KEY}
                with self.subTest(dialect=dialect, guard=guard):
                    self.assertFalse(generated.is_lookup(fixture(schema)[0]))
            rule = {"$schema": dialect, dependency: {"a": KEY}, "anyOf": [obj(a=INTEGER), {}]}
            self.assertEqual(generated.required_fields(fixture(rule)[0]), ())
            wrong = "dependentSchemas" if dialect == DRAFT7 else "dependencies"
            rule = {"$schema": dialect, wrong: {"a": KEY}, "anyOf": [obj(a=INTEGER), KEY]}
            self.assertFalse(generated.is_lookup(fixture(rule)[0]))
