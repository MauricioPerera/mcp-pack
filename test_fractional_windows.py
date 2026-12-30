"""Unconstrained number steps must not round away every point in a fractional interval."""
from copy import deepcopy
from decimal import Decimal
from itertools import permutations
import unittest

from automation import generated
from automation.records import Records
from test_condition_equivalence import DRAFT4
from test_dependency_guards import DIALECTS
from test_generated_numbers import exercise
from test_persistence import tools
from test_review_lookups import obj


NUMBER = {"type": "number"}


class FractionalWindows(unittest.TestCase):
    def check(self, kind, *, dialect=DIALECTS[-1][0], possible=True):
        catalog = tools()
        schema = {"$schema": dialect, **obj(data={"type": "string"}, kind=kind)}
        catalog[0]["inputSchema"] = schema
        before = deepcopy(catalog)
        generated.check_schemas(catalog)
        examples = generated.cases(catalog[0])[0]
        self.assertEqual(len(examples), int(possible))
        self.assertEqual(bool(Records(catalog).plan), possible)
        self.assertEqual(catalog, before)
        if possible:
            self.assertTrue(generated.validator(schema, exact=True).is_valid(generated.schema_numbers(examples[0])))
            self.assertEqual(examples[0]["data"], "sample")
            return generated.schema_numbers(examples[0]["kind"])

    def test_singletons_in_every_fragment_order(self):
        for dialect, _ in DIALECTS:
            for value in (Decimal("0.5"), Decimal("-2.25")):
                for parts in permutations([NUMBER, {"minimum": value}, {"maximum": value}]):
                    with self.subTest(dialect=dialect, parts=parts):
                        self.assertEqual(self.check({"allOf": list(parts)}, dialect=dialect), value)

    def test_wire_examples_never_lose_decimal_digits(self):
        for literal in ("0.1", "-0.75", "1e-30", "2.0000000000000004"):
            rule = '{"type":"number","minimum":%s,"maximum":%s}' % (literal, literal)
            with self.subTest(literal=literal):
                self.assertEqual(exercise(rule)[0], [Decimal(literal)])
        for literal in ("0.10000000000000000001", "1e-500", "1e-50000000"):
            rule = '{"type":"number","minimum":%s,"maximum":%s}' % (literal, literal)
            with self.subTest(literal=literal):
                self.assertEqual(exercise(rule)[0], [])

    def test_open_and_half_open_windows_keep_both_exclusions(self):
        for dialect in (DRAFT4, *(d for d, _ in DIALECTS)):
            for left, right in ((True, False), (False, True), (True, True)):
                low, high = Decimal("0.1"), Decimal("0.2")
                if dialect == DRAFT4:
                    field = {**NUMBER, "minimum": low, "exclusiveMinimum": left,
                             "maximum": high, "exclusiveMaximum": right}
                else:
                    field = {**NUMBER, "exclusiveMinimum" if left else "minimum": low,
                             "exclusiveMaximum" if right else "maximum": high}
                with self.subTest(dialect=dialect, field=field):
                    value = self.check(field, dialect=dialect)
                    self.assertTrue(low <= value <= high)
                    if left:
                        self.assertGreater(value, low)
                    if right:
                        self.assertLess(value, high)

    def test_integer_steps_closed_windows_and_unrepresentable_points_stay_excluded(self):
        base = {**NUMBER, "minimum": 0.5, "maximum": 0.5}
        self.assertEqual(self.check({**base, "multipleOf": 0.5}), Decimal("0.5"))
        for extra in ({"type": "integer"}, {"multipleOf": 0.3}, {"exclusiveMinimum": 0.5},
                      {"exclusiveMaximum": 0.5}, {"maximum": 0.4}):
            with self.subTest(extra=extra):
                self.check({**base, **extra}, possible=False)
