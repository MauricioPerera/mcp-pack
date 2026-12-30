"""A rejected field candidate should not hide another compatible alternative."""
from copy import deepcopy
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS
from test_persistence import tools
from test_review_lookups import INTEGER, obj


TEXT = {"type": "string"}
NUMBER = {**INTEGER, "minimum": 3}


class FieldAlternatives(unittest.TestCase):
    def check(self, field, expected, **root):
        catalog = tools()
        schema = {**root, **obj(data=TEXT, kind=field)}
        catalog[0]["inputSchema"] = schema
        original = deepcopy(catalog)
        generated.check_schemas(catalog)
        received = generated.cases(catalog[0])[0]
        if expected is not None:
            witness = {"data": "sample", "kind": expected}
            self.assertTrue(generated.validator(schema, exact=True).is_valid(witness))
            self.assertEqual(received, [witness])
        else:
            self.assertEqual(received, [])
        self.assertEqual(bool(Records(catalog).plan), expected is not None)
        self.assertEqual(catalog, original)

    def test_later_field_alternatives_are_available_to_the_writer(self):
        for dialect, _ in DIALECTS:
            for op in ("anyOf", "oneOf"):
                for branches in ([NUMBER, {**TEXT, "minLength": 3}], [{**TEXT, "minLength": 3}, NUMBER]):
                    field = {"type": ["integer", "string"], "maximum": 2, op: branches}
                    with self.subTest(dialect=dialect, field=field):
                        self.check(field, "sample", **{"$schema": dialect})

    def test_invalid_annotations_cannot_mask_a_compatible_type_or_branch(self):
        for hint in ({"default": 2}, {"examples": [3]}, {"default": 1, "examples": [2, 3]}):
            bounds = {"type": ["integer", "string"], "minimum": 4, "maximum": 3}
            for extra in ({}, {"anyOf": [NUMBER, TEXT]}, {"oneOf": [NUMBER, {**TEXT, **hint}]}):
                with self.subTest(hint=hint, extra=extra):
                    self.check({**bounds, **hint, **extra}, "sample")

    def test_local_branch_constraints_combine_with_outer_fragments(self):
        for dialect, _ in DIALECTS:
            for op in ("anyOf", "oneOf"):
                option = {"$id": "inner", "definitions": {"option": {"allOf": [INTEGER, {"multipleOf": 3}]}},
                          op: [False, TEXT, {"$ref": "#/definitions/option"}]}
                field = {"allOf": [{**INTEGER, "minimum": 5, "maximum": 7}, option]}
                with self.subTest(dialect=dialect, op=op):
                    self.check(field, 6, **{"$schema": dialect, "definitions": {"option": {"const": 0}}})

    def test_nested_objects_are_rebuilt_inside_a_single_alternative(self):
        split = {"allOf": [obj(a={"const": 1}), obj(b={"const": 2})]}
        for op in ("anyOf", "oneOf"):
            with self.subTest(op=op):
                self.check({"type": "object", op: [INTEGER, split]}, {"a": 1, "b": 2})

    def test_invalid_ambiguous_and_over_budget_candidates_are_skipped(self):
        for field in ({"oneOf": [NUMBER, TEXT, TEXT], "maximum": 2},
                      {"anyOf": [False, NUMBER], "maximum": 2},
                      {"type": ["integer", "string"], "const": 4, "maximum": 3},
                      {"type": "string", "anyOf": [{"const": n} for n in range(128)] + [TEXT]}):
            with self.subTest(field=field):
                self.check(field, None)
