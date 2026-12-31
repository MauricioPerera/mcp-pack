"""Only feasible branches contribute to an ID requirement on the input object."""
from copy import deepcopy
from itertools import permutations, product
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, exercise, fixture


FIRST, SECOND, ID = ({"required": [k]} for k in ("left", "right", "itemId"))


class ExclusiveObligations(unittest.TestCase):
    def check(self, dialect, parts, *, lookup, **extras):
        fields = dict.fromkeys(("left", "right", "itemId"), INTEGER)
        schema = {"$schema": dialect, "type": "object", "properties": fields,
                  "allOf": list(parts), **extras}
        catalog = fixture(schema)
        before = deepcopy(catalog)
        check = generated.validator(schema, exact=True)
        candidates = [{k: v for k, v in zip(fields, values) if v is not None}
                      for values in product((None, 1, 2), repeat=len(fields))]
        valid = [args for args in candidates if check.is_valid(args)]
        self.assertTrue(valid)
        common = set.intersection(*(set(args) for args in valid))
        self.assertEqual("itemId" in common, lookup)
        self.assertCountEqual(generated.required_fields(catalog[0]), common)
        self.assertEqual(Records(catalog[:2]).plan is None, lookup)
        calls = exercise(catalog, {"id": 407})
        if lookup:
            self.assertEqual([k for k, _ in calls], ["put", "list", "get"])
            self.assertEqual(calls[-1][1]["itemId"], 407)
            self.assertTrue(check.is_valid(calls[-1][1]))
        self.assertEqual(catalog, before)

    def test_exclusive_and_inclusive_siblings_in_either_order(self):
        for dialect, _ in DIALECTS:
            for op in ("oneOf", "anyOf"):
                for branches in ([FIRST, SECOND], [SECOND, FIRST]):
                    gate = {"if": FIRST, "then": SECOND, "else": ID}
                    for parts in permutations([{op: branches}, gate]):
                        with self.subTest(dialect=dialect, parts=parts):
                            self.check(dialect, parts, lookup=op == "oneOf")

    def test_impossible_arms_keep_their_own_scope(self):
        for dialect, _ in DIALECTS:
            for never in (False, {"allOf": [True, False]}, {"$ref": "#/definitions/never"}):
                gate = {"$id": "gate", "definitions": {"never": False},
                        "if": FIRST, "then": ID, "else": never}
                for parts in permutations([{"anyOf": [FIRST, SECOND]}, gate]):
                    with self.subTest(dialect=dialect, parts=parts):
                        self.check(dialect, parts, lookup=True, definitions={"never": True})

    def test_value_sensitive_or_unproven_exclusions_leave_a_valid_route(self):
        guarded = {**FIRST, "properties": {"left": {"const": 2}}}
        for dialect, _ in DIALECTS:
            for parts in permutations([{"oneOf": [guarded, SECOND]}, {"if": FIRST, "then": SECOND, "else": ID}]):
                with self.subTest(dialect=dialect, parts=parts):
                    self.check(dialect, parts, lookup=False)
