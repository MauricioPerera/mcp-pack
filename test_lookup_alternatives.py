"""A read with a mandatory ID in every alternative needs the returned key."""
import unittest

from automation import generated
from automation.records import Records
from test_dependency_guards import DIALECTS
from test_review_lookups import INTEGER, PATTERN, exercise, fixture, obj
import test_review_lookups


class LookupAlternatives(unittest.TestCase):
    persistence = test_review_lookups.ReviewLookups.persistence

    def test_common_keys_through_choices_references_and_conjunctions(self):
        for dialect, _ in DIALECTS:
            for op in ("anyOf", "oneOf"):
                rule = {"$schema": dialect, "type": "object", "definitions": {"key": obj(recordId=INTEGER)},
                        op: [{"$ref": "#/definitions/key"}, {"allOf": [obj(recordId=PATTERN)]}]}
                catalog = fixture(rule)
                with self.subTest(op=op, dialect=dialect):
                    self.assertEqual(generated.required_fields(catalog[0]), ("recordId",))
                    self.assertIsNone(Records(catalog[:2]).plan)
                    for identifier in (101, "rec-101"):
                        self.assertEqual(exercise(catalog, {"id": identifier}),
                                         [("put", {"data": "sample"}), ("list", {}),
                                          ("get", {"recordId": identifier})])

    def test_persistence_repeats_real_lookups_after_restart_and_recovery(self):
        for op in ("oneOf", "anyOf"):
            for kind in (INTEGER, PATTERN):
                with self.subTest(op=op, kind=kind):
                    self.persistence({"type": "object", op: [obj(recordId=kind)]},
                                     ack="generic", text=kind == PATTERN)

    def test_keys_required_only_in_one_branch_are_optional(self):
        for op in ("oneOf", "anyOf"):
            for other in (True, obj(otherId=INTEGER), {"$ref": "#/missing"}):
                rule = {"type": "object", "required": ["page"], op: [obj(recordId=INTEGER), other]}
                tool = fixture(rule)[0]
                with self.subTest(op=op, other=other):
                    self.assertEqual(generated.required_fields(tool), ("page",))
                    self.assertFalse(generated.is_lookup(tool))

    def test_shared_and_recursive_branches_are_bounded(self):
        for op in ("oneOf", "anyOf"):
            sub = {"$ref": "#/definitions/record"}
            rule = {"type": "object", "definitions": {"record": obj(recordId=INTEGER)},
                    op: [sub, {"allOf": [sub, {"required": ["page"]}]}]}
            with self.subTest(op=op):
                self.assertEqual(generated.required_fields(fixture(rule)[0]), ("recordId",))
                rule[op].append({"$ref": "#"})
                self.assertFalse(generated.is_lookup(fixture(rule)[0]))
