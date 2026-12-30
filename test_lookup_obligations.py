"""Only a provably mandatory lookup key rules out a baseline reader."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS, DRAFT7
from test_review_lookups import INTEGER, exercise, fixture


ID = {"required": ["recordId"]}
PAGE = {"required": ["page"]}


def catalog(dialect, **rules):
    fields = {"recordId": INTEGER, "page": {"const": 4}}
    return fixture({"$schema": dialect, "type": "object", "properties": fields, **rules})


class LookupObligations(unittest.TestCase):
    def check_bound(self, tools, **extra):
        original = deepcopy(tools)
        expected = {"recordId": 101, **extra}
        self.assertCountEqual(generated.required_fields(tools[0]), expected)
        self.assertIsNone(Records(tools[:2]).plan)
        self.assertEqual(exercise(tools, {"id": 101}), [
            ("put", {"data": "sample"}), ("list", {}), ("get", expected)])
        self.assertEqual(tools, original)

    def test_unconditional_and_common_arms_wait_for_a_real_id(self):
        for dialect, _ in DIALECTS:
            for rule in ({"if": True, "then": ID}, {"if": False, "else": ID},
                         {"if": {}, "then": ID},
                         {"if": PAGE, "then": ID, "else": {"allOf": [ID]}}):
                with self.subTest(dialect=dialect, rule=rule):
                    self.check_bound(catalog(dialect, **rule))

    def test_dependency_or_condition_triggered_by_a_required_page(self):
        for dialect, keyword in DIALECTS:
            names = "dependencies" if dialect == DRAFT7 else "dependentRequired"
            for dep in ({keyword: {"page": ID}}, {names: {"page": ["recordId"]}},
                        {"if": PAGE, "then": ID}):
                for rules in ({**PAGE, **dep}, {"allOf": [dep, PAGE]}):
                    with self.subTest(dialect=dialect, rules=rules):
                        self.check_bound(catalog(dialect, **rules), page=4)

    def test_transitive_dependencies_and_reference_scope(self):
        for dialect, keyword in DIALECTS:
            names = "dependencies" if dialect == DRAFT7 else "dependentRequired"
            rule = {"allOf": [PAGE, {names: {"page": ["cursor"]}},
                              {keyword: {"cursor": {"$ref": "#/definitions/real"}}}],
                    "definitions": {"real": ID}, "$id": "inner"}
            tools = catalog(dialect, definitions={"real": PAGE}, allOf=[rule])
            with self.subTest(dialect=dialect):
                self.assertCountEqual(generated.required_fields(tools[0]), ("page", "cursor", "recordId"))
                self.assertIsNone(Records(tools[:2]).plan)

    def test_inactive_or_unknown_conditions_do_not_force_lookup(self):
        for dialect, keyword in DIALECTS:
            inactive = "dependentSchemas" if dialect == DRAFT7 else "dependencies"
            for rule in ({"if": False, "then": ID}, {"if": True, "else": ID},
                         {"if": PAGE, "then": ID}, {keyword: {"page": ID}},
                         {**PAGE, inactive: {"page": ID}}, {keyword: {"recordId": ID}},
                         {"if": PAGE, "then": ID, "else": {"$ref": "#/missing"}}):
                tools = catalog(dialect, **rule)
                with self.subTest(dialect=dialect, rule=rule):
                    self.assertFalse(generated.is_lookup(tools[0]))
                    self.assertNotIn("recordId", generated.required_fields(tools[0]))

    def test_legacy_ref_siblings_and_unsupported_if_are_not_requirements(self):
        for dialect in (DRAFT7, "http://json-schema.org/draft-06/schema#"):
            rule = {"if": True, "then": ID}
            if dialect == DRAFT7:
                rule.update({"$ref": "#/definitions/read", "definitions": {"read": {}}})
            with self.subTest(dialect=dialect):
                self.assertFalse(generated.is_lookup(catalog(dialect, **rule)[0]))
