"""A changed nested record is not a receipt for the enclosing operation."""
import unittest

import test_nested_lookups


class EnvelopeFallback(unittest.TestCase):
    exercise = test_nested_lookups.NestedLookups.exercise

    def test_incomplete_nested_payload_never_falls_back_to_the_outer_key(self):
        for compound in (False, True):
            for count in (1, 2):
                for alias in ("record_id", "recordId"):
                    def reply(args):
                        changed = dict(args["data"], text="changed") if compound else "changed"
                        items = [{alias: 101 + i, "data": changed} for i in range(count)]
                        return {"id": 73, "result": {"rows": items if count > 1 else items[0]}}

                    with self.subTest(compound=compound, count=count, alias=alias):
                        self.assertEqual(self.exercise(alias, reply, compound=compound), [1, 2])

    def test_only_a_matching_record_or_unambiguous_receipt_can_bind(self):
        for compound in (False, True):
            def reply(args):
                return {"id": 73, "result": {"rows": [{**args, "recordId": 101}]}}

            with self.subTest(compound=compound):
                self.assertEqual(self.exercise("recordId", reply, compound=compound), [101])
                self.assertEqual(self.exercise("recordId", lambda _: {"id": 73}, compound=compound), [73])
