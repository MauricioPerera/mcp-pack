"""One applicable alternative must cover all three sets of labels."""
import unittest

from automation.record_labels import tag_field
from test_dependency_guards import DIALECTS
from test_effective_labels import STRINGS
from test_persistence import tools


GROUPS = [({"data": name}, group) for name, group in
          (("first", ["red"]), ("middle", ["red", "blue"]), ("last", ["blue"]))]


def choose(dialect, field, *, fallback=True, outer=None):
    writer = tools()[0]
    schema = writer["inputSchema"]
    schema["$schema"] = dialect
    schema["properties"]["tags"] = field
    if fallback:
        schema["properties"]["categories"] = STRINGS
    if outer:
        schema.update(outer)
    return tag_field(writer, GROUPS)


class LabelAlternatives(unittest.TestCase):
    def test_a_shared_items_type_is_not_a_shared_variant(self):
        for dialect, _ in DIALECTS:
            for op in ("anyOf", "oneOf"):
                split = {op: [{"maxItems": 1}, {"minItems": 2}]}
                for field in ({**STRINGS, **split}, {"allOf": [STRINGS, split]}):
                    with self.subTest(dialect=dialect, op=op, field=field):
                        self.assertEqual(choose(dialect, field), "categories")
                        self.assertIsNone(choose(dialect, field, fallback=False))

    def test_an_outer_choice_also_constrains_the_field(self):
        for op in ("anyOf", "oneOf"):
            choice = {op: [{"properties": {"tags": rule}} for rule in ({"maxItems": 1}, {"minItems": 2})]}
            # Without tags the fallback must satisfy exactly the first branch.
            choice[op][1]["required"] = ["tags"]
            with self.subTest(op=op):
                self.assertEqual(choose(DIALECTS[-1][0], STRINGS, outer=choice), "categories")

    def test_all_elements_must_share_the_item_alternative(self):
        for op in ("anyOf", "oneOf"):
            colors = {"type": "string", op: [{"const": "red"}, {"const": "blue"}]}
            with self.subTest(op=op):
                self.assertEqual(choose(DIALECTS[-1][0], {"type": "array", "items": colors}), "categories")

    def test_a_complete_alternative_may_follow_partial_or_positional_ones(self):
        for dialect, _ in DIALECTS:
            for field in (dict(STRINGS, anyOf=[{"maxItems": 1}, {"minItems": 2}, {"maxItems": 2}]),
                          dict(STRINGS, oneOf=[{"maxItems": 0}, {"minItems": 1}]),
                          {"anyOf": [True, {"allOf": [STRINGS, {"minItems": 1}]}]}):
                with self.subTest(dialect=dialect, field=field):
                    self.assertEqual(choose(dialect, field), "tags")

    def test_independent_choices_must_each_have_a_common_branch(self):
        split = {"anyOf": [{"maxItems": 1}, {"minItems": 2}]}
        rule = {"allOf": [{"anyOf": [STRINGS, False]}, split]}
        self.assertEqual(choose(DIALECTS[-1][0], rule), "categories")
