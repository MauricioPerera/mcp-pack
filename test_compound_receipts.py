"""A typed receipt may include allowed metadata beside a distinct parent identifier."""
from copy import deepcopy
import unittest

from automation.record_layout import parent_field
from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_persistence import tools


class CompoundReceipts(unittest.TestCase):
    def exercise(self, *, array=False, declared=False, fault=None):
        writer, reader = tools()
        data = obj(text=TEXT)
        shape = {"type": "array", "items": data, "minItems": 1} if array else data
        writer["inputSchema"]["properties"].update(parent_id=INTEGER, data=shape)
        receipt = obj(id=INTEGER)
        if declared:
            receipt["properties"]["version"] = INTEGER
        if fault == "forbidden":
            receipt["additionalProperties"] = False
        writer["outputSchema"] = obj(data=receipt)

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                ack = {"id": len(db), "version": 2}
                if fault == "conflict":
                    ack["recordId"] = 999
                return {"data": ack}
            rows = deepcopy(db)
            if rows and phase == 1:
                if fault == "id":
                    rows[0]["id"] += 99
                if fault == "parent":
                    rows[1].pop("parent_id", None)
            return {"rows": rows}

        probe, db = sessions([writer, reader], handle)
        self.assertEqual(probe.mode, "parent")
        self.assertEqual([r.get("parent_id") for r in db], [None, 1, 2])

    def test_extra_or_declared_version_preserves_a_typed_receipt(self):
        for array in (False, True):
            for declared in (False, True):
                with self.subTest(array=array, declared=declared):
                    self.exercise(array=array, declared=declared)

    def test_receipt_metadata_does_not_hide_a_conflict_or_bad_schema(self):
        for array in (False, True):
            for fault in ("conflict", "forbidden", "id", "parent"):
                with self.subTest(array=array, fault=fault), self.assertRaises(ValueError):
                    self.exercise(array=array, fault=fault)

    def test_projected_or_enriched_input_is_not_a_receipt(self):
        writer, _ = tools()
        writer["inputSchema"]["properties"]["parent_id"] = INTEGER
        writer["outputSchema"] = obj(data=obj(id=INTEGER))
        value = {"id": 47, "text": "probe"}
        for original in (value, [value]):
            for row in ({"id": 47, "version": 2}, dict(value, version=2),
                        {"id": 99, "text": "changed", "version": 2}):
                with self.subTest(original=original, row=row):
                    self.assertIsNone(parent_field(writer, {"data": original}, observed={"data": row}))
