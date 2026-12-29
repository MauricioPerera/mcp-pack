"""Equivalent conditions must stop a writer before the catalog advances."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_predicate_annotations import schema
import test_reference_modes


TEXT = {"type": "string"}


def field(rule):
    return {"properties": {"x": rule}}


def paired(dialect, first, second):
    return schema(dialect, field(second), first=field(first))


class ReviewPredicates(unittest.TestCase):
    # Checks the first page, generated invocations and the persistence probe.
    stop = test_reference_modes.ReferenceModes.stop

    def test_type_required_and_enum_are_sets_only_in_schema_positions(self):
        for dialect, _ in DIALECTS:
            for a, b in (
                    (TEXT, {"type": ["string"]}),
                    ({"type": ["null", "string"]}, {"type": ["string", "null"]}),
                    ({"required": ["a", "b"]}, {"required": ["b", "a"]}),
                    ({"enum": [True, 1, "x"]}, {"enum": ["x", 1, True]}),
                    ({"const": {"title": "x"}}, {"enum": [{"title": "x"}]})):
                with self.subTest(dialect=dialect, condition=a):
                    self.stop(paired(dialect, a, b))

    def test_indexing_a_map_does_not_turn_its_names_into_keywords(self):
        for dialect, _ in DIALECTS:
            for name in ("const", "title", "description", "ordinary"):
                def nested(label):
                    return {"properties": {name: dict(TEXT, title=label)}}

                doc = paired(dialect, nested("left"), nested("right"))
                if name in ("const", "ordinary"):
                    doc["definitions"] = {"map": {"$ref": "#/allOf/0/if/properties/x/properties"}}
                with self.subTest(dialect=dialect, name=name):
                    self.stop(doc)

    def test_literal_lists_names_and_boolean_values_are_significant(self):
        for dialect, _ in DIALECTS:
            for a, b, sample in (
                    ({"const": {"type": ["a", "b"]}}, {"const": {"type": ["b", "a"]}},
                     {"type": ["b", "a"]}),
                    ({"enum": [{"required": ["a", "b"]}]}, {"enum": [{"required": ["b", "a"]}]},
                     {"required": ["b", "a"]}),
                    ({"const": True}, {"enum": [1]}, 1),
                    ({"properties": {"title": TEXT}}, {"properties": {"description": TEXT}},
                     {"title": 1, "description": "x"})):
                with self.subTest(dialect=dialect, condition=a):
                    check = generated.output_validator(paired(dialect, a, b))
                    self.assertTrue(check.is_valid({"x": sample}))

    def test_unused_dynamic_reference_does_not_split_static_aliases(self):
        for marker in ({"$dynamicRef": "#/$defs/value"}, {"$dynamicRef": "#n"}):
            for keyword in ("$ref", "$dynamicRef"):
                doc = paired(DIALECTS[-1][0], TEXT, {keyword: "#/$defs/value"})
                doc["$defs"] = {"value": TEXT, "unused": marker, "decl": {"$dynamicAnchor": "n"}}
                with self.subTest(keyword=keyword, marker=marker):
                    self.stop(doc)

    def test_the_same_dynamic_reference_can_select_two_different_targets(self):
        def caller(name, kind):
            return {"$id": name, "$ref": "leaf",
                    "$defs": {"bound": {"$dynamicAnchor": "value", "type": kind}}}

        doc = paired(DIALECTS[-1][0], {"$ref": "left"}, {"$ref": "right"})
        doc["$defs"] = {"left": caller("left", "string"), "right": caller("right", "integer"),
                        "leaf": {"$id": "leaf", "$dynamicRef": "#value",
                                 "$defs": {"fallback": {"$dynamicAnchor": "value"}}}}
        self.assertTrue(generated.output_validator(doc).is_valid({"x": 4}))

    def test_only_the_empty_object_passes_both_conditions(self):
        empty = {"maxProperties": 0}
        for dialect, _ in DIALECTS:
            rules = [{"propertyNames": False}, {"propertyNames": {"type": "number"}},
                     {"additionalProperties": False}, {"const": {}}, {"enum": [{}]}]
            if dialect != DIALECTS[0][0]:
                rules.append({"unevaluatedProperties": False})
            for rule in rules:
                with self.subTest(dialect=dialect, condition=rule):
                    self.stop(schema(dialect, rule, first=empty))
                    self.stop(schema(dialect, empty, first=rule))

    def test_allowed_names_and_evaluated_fields_still_offer_an_exit(self):
        for dialect, _ in DIALECTS:
            rules = [{"properties": {"x": True}, "additionalProperties": False},
                     {"patternProperties": {"^x": True}, "additionalProperties": False},
                     {"propertyNames": {"enum": ["x"]}}]
            if dialect != DIALECTS[0][0]:
                rules.append({"allOf": [{"properties": {"x": True}}], "unevaluatedProperties": False})
            for rule in rules:
                with self.subTest(dialect=dialect, condition=rule):
                    doc = schema(dialect, rule, first={"maxProperties": 0})
                    self.assertTrue(generated.output_validator(doc).is_valid({"x": 1}))
