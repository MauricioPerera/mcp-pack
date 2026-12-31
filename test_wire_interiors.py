"""A narrow interval can have a JSON witness next to the rounded midpoint."""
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
from test_review_lookups import obj


DRAFTS = (DRAFT4, "http://json-schema.org/draft-06/schema#", *(d for d, _ in DIALECTS))
LOW = Decimal("0.09999999999999999")
HIGH = Decimal("0.100000000000000001")
WITNESS = Decimal("0.1")


def window(dialect, low, high):
    if dialect == DRAFT4:
        return ({"minimum": low, "exclusiveMinimum": True}, {"maximum": high, "exclusiveMaximum": True})
    return ({"exclusiveMinimum": low}, {"exclusiveMaximum": high})


class WireInteriors(unittest.TestCase):
    def check(self, dialect, rule, expected):
        catalog = tools()
        schema = {"$schema": dialect, **obj(data={"type": "string"}, ratio=rule)}
        catalog[0]["inputSchema"] = schema
        before = deepcopy(catalog)
        generated.check_schemas(catalog)
        calls = generated.cases(catalog[0])[0]
        self.assertEqual(len(calls), int(expected is not None))
        self.assertEqual(bool(Records(catalog).plan), expected is not None)
        for args in calls:
            wire = json.dumps(args, allow_nan=False)
            self.assertLessEqual(len(wire), 4096)
            sent = schema_json(wire)
            self.assertEqual(sent, {"data": "sample", "ratio": expected})
            self.assertTrue(generated.validator(schema, exact=True).is_valid(sent))
        self.assertEqual(catalog, before)

    def test_adjacent_wire_number_in_both_directions_and_split_bounds(self):
        self.assertEqual(Decimal(str(float((LOW + HIGH) / 2))), LOW)
        for dialect in DRAFTS:
            for a, b, expected in ((LOW, HIGH, WITNESS), (-HIGH, -LOW, -WITNESS)):
                left, right = window(dialect, a, b)
                for part in ({**left, **right}, {"allOf": [left, right]}, {"allOf": [right, left]}):
                    with self.subTest(dialect=dialect, part=part):
                        self.check(dialect, {"type": "number", **part}, expected)

    def test_an_empty_wire_window_or_a_forbidden_step_still_has_no_sample(self):
        for dialect in DRAFTS:
            for a, b, extra in ((LOW, WITNESS, {}), (WITNESS, HIGH, {}),
                                (LOW, HIGH, {"multipleOf": Decimal("0.03")}),
                                (LOW, HIGH, {"type": "integer"})):
                left, right = window(dialect, a, b)
                with self.subTest(dialect=dialect, a=a, b=b, extra=extra):
                    self.check(dialect, {"type": "number", **left, **right, **extra}, None)
