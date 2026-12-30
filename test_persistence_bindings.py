"""A persistence query must carry the observed key and only valid companions."""
from copy import deepcopy
from decimal import Decimal
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


def conditional(dialect, dependency, page):
    fields = obj(recordId=INTEGER)
    if page:
        fields = obj(recordId=INTEGER, page={"const": 4})
    return {"$schema": dialect, "type": "object", "properties": {"recordId": INTEGER},
            "if": {"required": ["flag"]}, "else": fields,
            dependency: {"flag": {"required": ["recordId"]}}}


class PersistenceBindings(unittest.TestCase):
    def run_lookup(self, schema, keys, *, generic=False, reject=False):
        catalog = lookup_tools()
        catalog[2]["inputSchema"] = schema
        original = deepcopy(catalog)
        check = generated.validator(schema, exact=True)
        calls = []

        def handle(db, name, args, phase):
            if name == "put":
                receipt = {"id" if generic else "recordId": keys[len(db)]}
                db.append({**args, **receipt})
                return receipt
            if name == "list":
                return {"rows": db}
            self.assertEqual(name, "get")
            self.assertNotEqual(phase, 2)
            self.assertEqual(len(db), 3)
            self.assertTrue(check.is_valid(generated.schema_numbers(args)))
            calls.append((phase, args))
            return db[(len(calls) - 1) % 3]

        if reject:
            with self.assertRaisesRegex(ValueError, "Invalid persistence arguments for get"):
                sessions(catalog, handle)
            self.assertEqual(calls, [])
        else:
            sessions(catalog, handle)
            self.assertEqual([phase for phase, _ in calls], [0] * 3 + [1] * 3 + [3] * 3)
            self.assertEqual([args["recordId"] for _, args in calls], list(keys) * 3)
        self.assertEqual(catalog, original)
        return [args for _, args in calls]

    def test_active_companions_and_id_only_in_all_four_sessions(self):
        for dialect, dependency in DIALECTS:
            for page in (False, True):
                for generic in (False, True):
                    with self.subTest(dialect=dialect, page=page, generic=generic):
                        rule = conditional(dialect, dependency, page)
                        calls = self.run_lookup(rule, (101, 102, 103), generic=generic)
                        for args in calls:
                            if page:
                                self.assertTrue(args.get("page") == 4 or "flag" in args)
                            else:
                                self.assertEqual(set(args), {"recordId"})

    def test_companions_required_in_every_branch_remain_bound(self):
        keys = [Decimal("9007199254740993.0"), 102, 103]
        for field in ("page", "limit"):
            rule = obj(recordId=INTEGER, **{field: {"const": 4}})
            with self.subTest(field=field):
                calls = self.run_lookup(rule, keys)
                self.assertEqual(calls, [{"recordId": int(key), field: 4} for key in keys] * 3)

    def test_queries_are_generated_for_each_actual_id(self):
        schema = {"type": "object", "required": ["recordId"], "properties": {"recordId": INTEGER},
                  "if": {"properties": {"recordId": {"const": 102}}},
                  "then": obj(page={"const": 7}), "else": obj(page={"const": 4})}
        values = self.run_lookup(schema, [101, 102, 103])
        self.assertEqual([arg["page"] for arg in values], [4, 7, 4] * 3)

    def test_fallback_samples_and_equal_looking_json_types_never_replace_the_key(self):
        for wrong in (True, 101, "1"):
            with self.subTest(value=wrong):
                self.run_lookup(obj(recordId={"const": 1}), [wrong, 102, 103], reject=True)

    def test_no_call_when_companions_exceed_the_field_budget(self):
        for fields in (39, 40):
            rule = obj(recordId=INTEGER, **{f"p{i}": {"const": i} for i in range(fields)})
            with self.subTest(fields=fields):
                self.run_lookup(rule, [101, 102, 103], reject=fields == 40)
