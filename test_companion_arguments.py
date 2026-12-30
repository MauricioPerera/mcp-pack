"""Bind real IDs only with valid, bounded companion arguments from active schemas."""
from copy import deepcopy
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, exercise, fixture, obj


class CompanionArguments(unittest.TestCase):
    def test_active_conditions_dependencies_and_resource_scopes(self):
        for dialect, keyword in DIALECTS:
            fields = obj(recordId=INTEGER, page={"const": 4})
            other = obj(recordId=INTEGER, page={"const": 9})
            dep = {"$id": "child", "definitions": {"page": {"const": 4}},
                   **obj(page={"$ref": "#/definitions/page"})}
            for active in ({"if": True, "then": fields, "else": other},
                           {"if": False, "then": other, "else": fields},
                           {"required": ["recordId"], "if": {"required": ["recordId"]}, "then": fields},
                           {"required": ["recordId"], keyword: {"recordId": dep, "unused": other}}):
                catalog = fixture({"$schema": dialect, "type": "object", **active,
                                   "definitions": {"page": {"const": 9}}})
                original = deepcopy(catalog)
                with self.subTest(dialect=dialect, active=active):
                    self.assertEqual(exercise(catalog, {"id": 101}), [
                        ("put", {"data": "sample"}), ("list", {}), ("get", {"recordId": 101, "page": 4})])
                    self.assertEqual(catalog, original)

    def test_conflicting_or_sensitive_companions_stay_out_of_calls(self):
        for companion in (obj(token={"const": 4}), obj(page={"allOf": [{"const": 4}, {"const": 9}]})):
            catalog = fixture({"type": "object", "required": ["recordId"],
                               "dependentSchemas": {"recordId": companion}})
            with self.subTest(companion=companion):
                self.assertEqual(exercise(catalog, {"id": 101}), [("put", {"data": "sample"}), ("list", {})])

    def test_bound_and_unbound_calls_share_the_forty_field_limit(self):
        for size in (39, 40, 41, 42):
            ids = {f"k{i}Id": i for i in range(size)}
            catalog = fixture({"type": "object", "required": list(ids)})
            with self.subTest(size=size):
                self.assertEqual(generated.SAMPLE_FIELDS, 40)
                bound = [args for name, args in exercise(catalog, ids) if name == "get"]
                unbound = [args for name, args in exercise(catalog, {}) if name == "get"]
                self.assertEqual(bound, [ids] if size <= 40 else [])
                self.assertEqual([len(args) for args in unbound], [size] if size <= 40 else [])

    def test_combined_arguments_also_fit_the_limit(self):
        for size in (39, 40):
            ids = {f"k{i}Id": i for i in range(size)}
            rule = {"type": "object", "allOf": [{"required": list(ids)}, obj(page={"const": 4})]}
            with self.subTest(size=size):
                calls = exercise(fixture(rule), ids)
                self.assertEqual([args for name, args in calls if name == "get"],
                                 [{**ids, "page": 4}] if size == 39 else [])
