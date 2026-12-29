"""Additional property constraints are local to the schema that declares them."""
from copy import deepcopy
import unittest

from automation.records import Records
from test_effective_labels import STRINGS
from test_persistence import tools
from test_numeric_dialects import CURRENT, DRAFT7


def select(arm, *, active=True, dialect=CURRENT, fallback=True):
    catalog = tools()
    schema = catalog[0]["inputSchema"]
    schema.update({"$schema": dialect, "if": active, "then": arm})
    schema["properties"]["tags"] = deepcopy(STRINGS)
    if fallback:
        schema["properties"]["categories"] = deepcopy(STRINGS)
    return Records(catalog).tag


class LabelPositions(unittest.TestCase):
    def test_an_active_positional_rule_prefers_the_fallback(self):
        for dialect, restriction in ((CURRENT, {"prefixItems": [True]}),
                                     (CURRENT, {"prefixItems": [{"type": "string", "minLength": 1}]}),
                                     (DRAFT7, {"items": [{"type": "string"}]})):
            arm = {"properties": {"data": True, "categories": True},
                   "additionalProperties": restriction}
            with self.subTest(dialect=dialect, restriction=restriction):
                self.assertEqual(select(arm, dialect=dialect), "categories")
                self.assertIsNone(select(arm, dialect=dialect, fallback=False))
                self.assertEqual(select(arm, active=False, dialect=dialect), "tags")

    def test_patterns_and_declared_properties_exclude_additional_properties(self):
        for arm in ({"properties": {"tags": True}},
                    {"patternProperties": {"ags$": True}},
                    {"patternProperties": {"^ta": {"type": "array"}, "tags": True}}):
            with self.subTest(arm=arm):
                arm["additionalProperties"] = {"prefixItems": [True]}
                self.assertEqual(select(arm), "tags")

    def test_nonmatching_pattern_and_referenced_rule(self):
        arm = {"properties": {"data": True, "categories": True},
               "patternProperties": {"^foo": True},
               "$defs": {"pos": {"prefixItems": [True]}},
               "additionalProperties": {"$ref": "#/then/$defs/pos"}}
        self.assertEqual(select(arm), "categories")

    def test_inactive_tuple_and_boolean_rules(self):
        for dialect, word in ((DRAFT7, {"prefixItems": [True]}), (CURRENT, True)):
            with self.subTest(dialect=dialect):
                self.assertEqual(select({"additionalProperties": word}, dialect=dialect), "tags")
