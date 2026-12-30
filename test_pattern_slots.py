"""A closed object cannot use a pattern with no possible property type."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_predicate_annotations import schema
import test_reference_modes


TEXT = {"type": "string"}
NUMBER = {"type": "number"}
EMPTY = {"maxProperties": 0}


def closed(patterns, **names):
    return {"patternProperties": patterns, "properties": names, "additionalProperties": False}


class PatternSlots(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_conflicting_covering_rules_exclude_every_pattern(self):
        limited = closed({"^x": TEXT, "^y": TEXT})
        for dialect, _ in DIALECTS:
            for covering in ({"patternProperties": {"^": NUMBER}},
                             {"patternProperties": {".*": NUMBER}},
                             {"additionalProperties": NUMBER}):
                for parts in ([limited, covering], [covering, limited]):
                    condition = {"allOf": parts}
                    with self.subTest(dialect=dialect, parts=parts):
                        self.stop(schema(dialect, condition, first=EMPTY))
                        self.stop(schema(dialect, EMPTY, first=condition))

    def test_impossible_patterns_leave_only_the_named_slots(self):
        limit = {"maxProperties": 1}
        for dialect, _ in DIALECTS:
            small = {"allOf": [closed({"^x": TEXT}, n=True),
                               {"patternProperties": {"$": NUMBER}}]}
            with self.subTest(dialect=dialect):
                self.stop(schema(dialect, small, first=limit))
                check = generated.output_validator(schema(dialect, small, first=EMPTY))
                self.assertTrue(check.is_valid({"n": 1}))

    def test_compatible_names_or_partial_coverage_allow_nonempty_exits(self):
        for dialect, _ in DIALECTS:
            for patterns, other, sample in (
                    ({"^x": TEXT}, {"^": TEXT}, {"x": "ok"}),
                    ({"^x": {"type": "integer"}}, {"^": NUMBER}, {"x": 1}),
                    ({"^x": TEXT}, {"^xy": NUMBER}, {"x": "ok"}),
                    ({"^x": TEXT, "^y": NUMBER}, {"^": NUMBER}, {"y": 2})):
                combined = {"allOf": [closed(patterns), {"patternProperties": other}]}
                with self.subTest(dialect=dialect, condition=combined):
                    check = generated.output_validator(schema(dialect, combined, first=EMPTY))
                    self.assertTrue(check.is_valid(sample))
