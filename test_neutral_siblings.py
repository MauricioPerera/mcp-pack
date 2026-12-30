"""Neutral allOf siblings preserve the scope and polarity of the remaining test."""
import unittest

from automation import generated
from test_dependency_guards import CURRENT, DIALECTS, DRAFT7
import test_reference_modes
from test_review_predicates import paired


CLOSED = {"additionalProperties": False}
DEFINITIONS = {"closed": CLOSED, "yes": True}


def rules(dialect):
    yield {"not": CLOSED}, {"k": 1}
    if dialect != DRAFT7:
        yield {"$ref": "#/definitions/closed"}, {}
    if dialect == CURRENT:
        yield {"$dynamicRef": "#/definitions/closed"}, {}


class NeutralSiblings(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_neutral_siblings_leave_no_exit_before_a_write(self):
        for dialect, _ in DIALECTS:
            for rule, _ in rules(dialect):
                for terms in ([True], [{}, {"$ref": "#/definitions/yes"}], [{"allOf": [True, {}]}]):
                    with self.subTest(dialect=dialect, rule=rule, terms=terms):
                        other = {**rule, "allOf": terms}
                        doc = paired(dialect, rule, other)
                        doc["definitions"] = DEFINITIONS
                        checks = [generated.validator({"$schema": dialect, "definitions": DEFINITIONS, **part})
                                  for part in (rule, other)]
                        for sample in ({}, {"k": 1}, True, "x", [1]):
                            self.assertEqual(checks[0].is_valid(sample), checks[1].is_valid(sample))
                        self.stop(doc)

    def test_a_real_sibling_constraint_keeps_the_exit(self):
        for dialect, _ in DIALECTS:
            for rule, witness in rules(dialect):
                with self.subTest(dialect=dialect, rule=rule):
                    narrower = {"allOf": [True, {"type": "number"}], **rule}
                    doc = paired(dialect, narrower, rule)
                    doc["definitions"] = DEFINITIONS
                    self.assertTrue(generated.output_validator(doc).is_valid({"x": witness}))

    def test_draft_seven_still_ignores_alias_siblings(self):
        alias = {"$ref": "#/definitions/closed"}
        doc = paired(DRAFT7, alias, {**alias, "allOf": [False]})
        doc["definitions"] = DEFINITIONS
        self.stop(doc)
