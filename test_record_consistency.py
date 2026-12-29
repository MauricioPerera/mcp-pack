"""The write receipt and every read must identify a single complete record."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_persistence import tools
import test_record_ownership


class RecordConsistency(unittest.TestCase):
    exercise = test_record_ownership.RecordOwnership.exercise

    def sessions(self, key, receipt, change=None, phase=0):
        writer, reader = tools()
        if receipt != "ok":
            writer["outputSchema"] = {"type": "object", "required": [key],
                                      "properties": {key: {"type": "integer"}}}
        probe = Records([writer, reader])
        self.assertIsNone(probe.lookup)
        stores = {"original": [], "empty": []}

        def invoke(name, args):
            if name == "put":
                row = {**args, key: len(db) + 1}
                db.append(row)
                result = {"ok": True} if receipt == "ok" else {key: row[key]}
                if receipt == "full":
                    result = dict(row)
            else:
                self.assertEqual(name, "list")
                rows = deepcopy(db)
                if change and (phase is None or index == phase):
                    rows = [item for row in rows for item in change(row, key)]
                result = {"rows": rows}
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for index, (step, folder) in enumerate(probe.sessions()):
                db = stores[folder]
                probe.check_live(deepcopy([writer, reader]))
                step(invoke)
        self.assertEqual(len(probe.snapshots), 3)
        self.assertEqual(stores["empty"], [])
        return [item.created for item in probe.items]

    def test_two_owners_even_without_an_id_in_the_receipt(self):
        def duplicate(row, key):
            return [row, {**row, key: row[key] + 100}]

        for key in ("id", "record_id", "recordId"):
            for phase in (None, 1, 3):
                with self.subTest(key=key, phase=phase), self.assertRaisesRegex(ValueError, "identity"):
                    self.sessions(key, "ok", duplicate, phase)

    def test_a_partial_second_owner_cannot_hide_behind_a_complete_row(self):
        for shape in (test_record_ownership.TEXT, test_record_ownership.OBJECT):
            for field in ("title", "data"):
                def partial(row):
                    return {"rows": [row, {"id": row["id"] + 100, field: row[field]}]}

                for source, phase in (("put", 0), ("list", 0), ("get", 0), ("get", 1), ("list", 3)):
                    with self.subTest(shape=shape, field=field, source=source, phase=phase):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(two=True, source=source, phase=phase, alter=partial, shape=shape)

    def test_aliases_do_not_require_a_lookup_to_detect_corruption(self):
        def changed(row, key):
            return [{**row, key: row[key] + 100}]

        def split(row, key):
            return [{key: row[key], "data": "other"}, {"data": row["data"]}]

        for key in ("record_id", "recordId"):
            for receipt in ("full", "id"):
                for phase in (None, 1, 3):
                    for change in (changed, split):
                        with self.subTest(key=key, receipt=receipt, phase=phase, change=change):
                            with self.assertRaisesRegex(ValueError, "identity"):
                                self.sessions(key, receipt, change, phase)

    def test_valid_receipts_and_independent_siblings(self):
        def unrelated(row):
            return {"rows": [row, {"id": row["id"] + 100, "data": "other"}]}

        self.exercise(two=True, source="put", alter=unrelated)
        for key in ("id", "record_id", "recordId"):
            for receipt in ("full", "id"):
                with self.subTest(key=key, receipt=receipt):
                    self.assertEqual(self.sessions(key, receipt), [{key: i} for i in (1, 2, 3)])
            self.assertEqual(self.sessions(key, "ok"), [{}, {}, {}])
