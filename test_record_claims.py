"""A second row can claim a submitted field even without its own identifier."""
import unittest

import test_record_ownership


class RecordClaims(unittest.TestCase):
    exercise = test_record_ownership.RecordOwnership.exercise

    def test_a_second_partial_claim_is_not_an_envelope(self):
        for ids in (False, True):
            for field in ("data", "title"):
                def split(row):
                    return {"rows": [row, {field: row[field]}]}

                for source in (("put", "list", "get") if ids else ("put", "list")):
                    with self.subTest(ids=ids, field=field, source=source):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(ids=ids, two=True, source=source, alter=split)

    def test_unchanged_values_and_unrelated_rows_can_share_a_field_name(self):
        def wrap(row):
            return {"data": [row, {"title": "other"}, {"data": {"text": "other"}}]}

        for ids in (False, True):
            with self.subTest(ids=ids):
                self.exercise(ids=ids, two=True, source="put", alter=wrap)

    def test_a_marker_in_a_different_record_is_still_a_claim(self):
        def renamed(row):
            return {"rows": [row, {"id": row["id"] + 100, "text": row["title"]}]}

        for source in ("put", "list", "get"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(two=True, source=source, alter=renamed)
