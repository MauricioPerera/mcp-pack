"""Prove read keys from conditions and dependencies on the input object."""
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, exercise, fixture
import test_review_lookups


KEY = {"required": ["recordId"]}


def reader(dialect, **rules):
    return {"$schema": dialect, "type": "object", "properties": {"recordId": INTEGER}, **rules}


class ConditionalLookups(unittest.TestCase):
    persistence = test_review_lookups.ReviewLookups.persistence

    def test_each_reachable_arm_needs_the_real_id(self):
        for dialect, _ in DIALECTS:
            for condition in ({"if": True, "then": KEY}, {"if": False, "else": KEY},
                              {"if": {"required": ["other"]}, "then": KEY,
                               "else": {"$ref": "#/definitions/key"}, "definitions": {"key": KEY}}):
                rule = reader(dialect, **condition)
                catalog = fixture(rule)
                with self.subTest(dialect=dialect, condition=condition):
                    self.assertEqual(generated.required_fields(catalog[0]), ("recordId",))
                    self.assertIsNone(Records(catalog[:2]).plan)
                    self.assertEqual(exercise(catalog, {"id": 101}),
                                     [("put", {"data": "sample"}), ("list", {}), ("get", {"recordId": 101})])
                    self.persistence(rule, ack="generic")

    def test_triggered_schema_and_property_dependencies_reach_a_fixed_point(self):
        for dialect, dependency in DIALECTS:
            names = "dependencies" if dependency == "dependencies" else "dependentRequired"
            combinations = [{dependency: {"flag": KEY}}, {names: {"flag": ["recordId"]}},
                            {"allOf": [{names: {"flag": ["inner"]}}, {dependency: {"inner": KEY}}]},
                            {"if": {"required": ["flag"]}, "then": KEY}]
            for rule in combinations:
                schema = reader(dialect, required=["flag"], **rule)
                schema["properties"].update(flag={"const": 1}, inner={"const": "inside"})
                catalog = fixture(schema)
                with self.subTest(dialect=dialect, rule=rule):
                    self.assertIn("recordId", generated.required_fields(catalog[0]))
                    self.assertIsNone(Records(catalog[:2]).plan)
                    calls = exercise(catalog, {"id": 101})
                    self.assertEqual([n for n, _ in calls], ["put", "list", "get"])
                    self.assertEqual(calls[-1][1]["recordId"], 101)
                    self.assertEqual(calls[-1][1]["flag"], 1)

    def test_optional_cyclic_and_inactive_paths_do_not_invent_requirements(self):
        for dialect, dependency in DIALECTS:
            ignored = "dependentSchemas" if dependency == "dependencies" else "dependencies"
            for rule in ({"if": {"required": ["maybe"]}, "then": KEY}, {"if": False, "then": KEY},
                         {dependency: {"maybe": KEY}}, {ignored: {"flag": KEY}},
                         {dependency: {"flag": {"$ref": "#"}}},
                         {"anyOf": [{"required": ["maybe"]}, {dependency: {"maybe": KEY}}]}):
                tool = fixture(reader(dialect, required=["flag"], **rule))[0]
                with self.subTest(dialect=dialect, rule=rule):
                    self.assertEqual(generated.required_fields(tool), ("flag",))
                    self.assertFalse(generated.is_lookup(tool))
