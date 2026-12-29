"""Truth of combinations of required keys before the first write."""
import unittest

from automation import generated
from test_numeric_dialects import CURRENT, DRAFT7
import test_reference_modes

REF = {"$ref": "#"}
X = {"required": ["x"]}
Y = {"required": ["y"]}
BOTH = {"required": ["x", "y"]}
SAMPLES = ({}, {"x": 1}, {"y": 2}, {"x": 1, "y": 2})


class KeyGuards(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_exactly_one_complement_must_match(self):
        for dialect in (DRAFT7, CURRENT):
            for rules in ([X, {"not": X}], [{"not": BOTH}, BOTH], [False, X, {"not": X}],
                          [{"allOf": [X, Y]}, {"not": BOTH}]):
                guard = {"oneOf": rules}
                with self.subTest(dialect=dialect, rules=rules):
                    self.stop({"$schema": dialect, "if": guard, "then": REF})
                    doc = {"$schema": dialect, "if": guard, "else": REF}
                    self.assertTrue(all(generated.output_validator(doc).is_valid(v) for v in SAMPLES))

    def test_subset_implications_stop_on_a_first_error(self):
        for rules in ([BOTH, {"not": X}], [{"not": Y}, BOTH], [Y, X, {"not": BOTH}]):
            doc = {"not": {"allOf": [*rules, REF]}}
            with self.subTest(rules=rules):
                check = generated.output_validator(doc)
                self.assertTrue(all(check.is_valid(v) for v in SAMPLES))
                self.stop({"anyOf": [{"allOf": [*rules, REF]}, True]})
        for rules in ([X, {"not": BOTH}], [{"not": BOTH}, Y]):
            check = generated.output_validator({"anyOf": [*rules, REF]})
            self.assertTrue(all(check.is_valid(v) for v in SAMPLES))

    def test_more_than_one_match_and_unknown_branches(self):
        guard = {"oneOf": [True, X, {"not": X}]}
        self.stop({"if": guard, "else": REF})
        check = generated.output_validator({"if": {"oneOf": [X, Y]}, "then": REF})
        self.assertTrue(check.is_valid({}))
        self.assertTrue(check.is_valid({"x": 1, "y": 2}))

    def test_indirect_containers_cannot_leak_or_hide_anchors(self):
        nested = {"$id": "sub/resource", "$defs": {"x": {"$anchor": "tag", "required": ["n"]}}}
        refs = [{"$ref": "#/custom/hop"}, {"$ref": "#/custom/parent/$defs/x"}]
        for order in (refs, refs[::-1]):
            doc = {"custom": {"parent": nested, "hop": {"$ref": "#/custom/parent"}},
                   "allOf": order}
            self.stop({**doc, "$ref": "#tag"})
            for ref in ("sub/resource#tag", "sub/resource#%74ag"):
                check = generated.output_validator({**doc, "$ref": ref})
                self.assertTrue(check.is_valid({"n": 1}))
                self.assertFalse(check.is_valid({}))
            # The same name in the root and in a nested resource is valid.
            doc["$defs"] = {"local": {"$anchor": "tag", "required": ["other"]}}
            check = generated.output_validator({**doc, "$ref": "#tag"})
            self.assertTrue(check.is_valid({"n": 1, "other": 2}))
            self.assertFalse(check.is_valid({"n": 1}))

    def test_a_static_reference_never_rebinds_a_dynamic_name(self):
        doc = {"$schema": CURRENT, "$dynamicAnchor": "node",
               "$defs": {"child": {"$id": "inner", "$dynamicAnchor": "node", "required": ["n"]}}}
        self.stop({**doc, "$dynamicRef": "inner#node"})
        check = generated.output_validator({**doc, "$ref": "inner#node"})
        self.assertTrue(check.is_valid({"n": 1}))
        self.assertFalse(check.is_valid({}))
