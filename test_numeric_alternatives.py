"""Another number in the same interval may satisfy exactly one alternative."""
from copy import deepcopy
from decimal import Decimal
import json
import unittest

from automation import generated
from automation.records import Records
from automation.tool_schemas import schema_json
from test_condition_equivalence import DRAFT4
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_review_lookups import INTEGER, obj


NUMBER = {"type": "number"}
HALF = Decimal("0.5")
DRAFTS = (DRAFT4, "http://json-schema.org/draft-06/schema#", *(d for d, _ in DIALECTS))


class NumericAlternatives(unittest.TestCase):
    def check(self, dialect, field, *, possible=True):
        catalog = tools()
        schema = {"$schema": dialect, **obj(data={"type": "string"}, amount=field)}
        catalog[0]["inputSchema"] = schema
        before = deepcopy(catalog)
        generated.check_schemas(catalog)
        samples = generated.cases(catalog[0])[0]
        self.assertEqual(len(samples), int(possible))
        self.assertEqual(bool(Records(catalog).plan), possible)
        self.assertEqual(catalog, before)
        if possible:
            wire = schema_json(json.dumps(samples[0], allow_nan=False))
            self.assertTrue(generated.validator(schema, exact=True).is_valid(wire))
            return wire["amount"]

    def test_only_fractional_numbers_satisfy_the_exclusive_choice(self):
        for dialect in DRAFTS:
            for choices in ([NUMBER, INTEGER], [INTEGER, NUMBER]):
                for bounds in ({"minimum": HALF, "maximum": 1}, {"minimum": -1, "maximum": -HALF},
                               {"minimum": 1, "maximum": 3}, {},
                               {"minimum": 1, "maximum": Decimal("1.5"), "multipleOf": HALF}):
                    rule = {**NUMBER, "oneOf": choices, **bounds}
                    with self.subTest(dialect=dialect, rule=rule):
                        value = self.check(dialect, rule)
                        self.assertNotEqual(value, int(value))

    def test_an_inclusive_choice_preserves_the_first_sample(self):
        for dialect in DRAFTS:
            rule = {**NUMBER, "minimum": HALF, "maximum": 1, "anyOf": [INTEGER, NUMBER]}
            with self.subTest(dialect=dialect):
                self.assertEqual(self.check(dialect, rule), 1)

    def test_no_alternative_can_break_the_original_constraints(self):
        for rule in ({"type": "integer"}, {"multipleOf": 1}, {"minimum": 1, "maximum": 1},
                     {"oneOf": [NUMBER, NUMBER]}):
            with self.subTest(rule=rule):
                self.check(DRAFTS[-1], {**NUMBER, "oneOf": [NUMBER, INTEGER], **rule}, possible=False)
