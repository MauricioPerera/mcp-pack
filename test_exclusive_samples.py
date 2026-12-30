"""Draft 4 boolean switches apply to the bound before rounding to a step."""
from decimal import Decimal
import unittest

from automation import generated
from test_condition_equivalence import DRAFT4
from test_numeric_dialects import CURRENT
from test_owner_identity import obj
from test_persistence import tools


class ExclusiveSamples(unittest.TestCase):
    def check(self, field, expected, *, embedded=False):
        writer = tools()[0]
        if embedded:
            field = {"$id": "child", "id": "child", "$schema": DRAFT4, **field}
        writer["inputSchema"] = {"$schema": CURRENT if embedded else DRAFT4, **obj(data=field)}
        generated.check_schemas([writer])
        actual = generated.cases(writer)[0]
        self.assertEqual(actual, [] if expected is None else [{"data": expected}])
        if actual:
            self.assertTrue(generated.validator(writer["inputSchema"], exact=True).is_valid(
                generated.schema_numbers(actual[0])))

    def test_positive_and_negative_limits_respect_inclusive_switches(self):
        for embedded in (True, False):
            for exclusive in (True, False):
                for key, sign in (("minimum", 1), ("maximum", -1)):
                    field = {"type": "integer", key: 5 * sign, "exclusive" + key.capitalize(): exclusive}
                    with self.subTest(field=field, embedded=embedded):
                        self.check(field, (5 + int(exclusive)) * sign, embedded=embedded)

    def test_multiple_of_and_exact_large_integers(self):
        self.check({"type": "number", "minimum": Decimal("2.5"), "exclusiveMinimum": True,
                    "multipleOf": Decimal("0.25")}, 2.75)
        self.check({"type": "integer", "maximum": -8, "exclusiveMaximum": True, "multipleOf": 4}, -12)
        self.check({"type": "integer", "minimum": 9007199254740993, "exclusiveMinimum": True},
                   9007199254740994)

    def test_impossible_window_and_newer_numeric_bound(self):
        self.check({"type": "integer", "minimum": 5, "exclusiveMinimum": True, "maximum": 5}, None)
        writer = tools()[0]
        writer["inputSchema"] = {"$schema": CURRENT, **obj(data={"type": "integer", "exclusiveMinimum": 5})}
        self.assertEqual(generated.cases(writer)[0], [{"data": 6}])
