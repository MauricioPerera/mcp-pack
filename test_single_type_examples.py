"""Single-type fields can supply a later valid, bounded example."""
from copy import deepcopy
from decimal import Decimal
import json
import unittest

from automation import generated
from automation.records import Records
from automation.tool_schemas import schema_json
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_review_lookups import obj


HALF = Decimal("0.5")
TEXT = {"type": "string", "pattern": "^válido$"}
DRAFTS = ("http://json-schema.org/draft-06/schema#", *(d for d, _ in DIALECTS))


class SingleTypeExamples(unittest.TestCase):
    def check(self, dialect, field, expected, **extra):
        catalog = tools()
        schema = {"$schema": dialect, **extra, **obj(data={"type": "string"}, kind=field)}
        catalog[0]["inputSchema"] = schema
        original = deepcopy(catalog)
        generated.check_schemas(catalog)
        samples = generated.cases(catalog[0])[0]
        self.assertEqual(len(samples), int(expected is not None))
        self.assertEqual(bool(Records(catalog).plan), expected is not None)
        for args in samples:
            wire = schema_json(json.dumps(args, allow_nan=False))
            self.assertTrue(generated.validator(schema, exact=True).is_valid(wire))
            self.assertEqual(wire, {"data": "sample", "kind": expected})
        self.assertEqual(catalog, original)

    def test_later_literals_with_and_without_another_branch(self):
        ratio = {"type": "number", "minimum": HALF, "maximum": HALF}
        for dialect in DRAFTS:
            for rule, wanted in ((TEXT, "válido"), (ratio, HALF)):
                for extra in ({}, {"anyOf": [True]}, {"default": 12}):
                    for examples in ([2, wanted], [wanted, 2], [2, 3, 4, wanted]):
                        with self.subTest(dialect=dialect, rule=rule, extra=extra, examples=examples):
                            self.check(dialect, {**rule, **extra, "examples": examples}, wanted)

    def test_local_and_nested_examples_keep_their_scope(self):
        for dialect in DRAFTS:
            kind = {"$id": "child", "definitions": {"value": {**TEXT, "examples": ["x", "válido"]}},
                    **obj(label={"$ref": "#/definitions/value"})}
            with self.subTest(dialect=dialect):
                self.check(dialect, kind, {"label": "válido"}, definitions={"value": False})

    def test_budget_constants_and_incompatible_hints_still_block_the_sample(self):
        for extra in ({"examples": ["x"] * generated.SAMPLE_WORK + ["válido"]},
                      {"examples": ["x", "válido"], "const": "incompatible"},
                      {"examples": ["x", "incorrecto"]}):
            with self.subTest(extra=extra):
                self.check(DRAFTS[-1], {**TEXT, **extra}, None)
