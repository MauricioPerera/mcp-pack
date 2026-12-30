"""A stored scalar cannot repair a changed input field in its enclosing row."""
import unittest

from test_parent_identities import sessions
from test_persistence import tools


class DisplacedScalars(unittest.TestCase):
    def exercise(self, key, *, displaced=False, grouped=False, nested=False):
        def handle(db, name, args, phase):
            if name == "put":
                db.append(args["data"])
                return {"ok": True}
            self.assertEqual(name, "list")
            if grouped:
                return {"groups": [{key: 42, "items": db}]}
            rows = []
            for index, token in enumerate(db, 1):
                owner = {key: index} if key else {}
                marker = token if displaced else token + "-other"
                extra = {"values": [marker]} if nested else [marker]
                rows.append(dict(owner, data="lost" if displaced else token, meta=extra))
            return {"rows": rows}

        probe, _ = sessions(tools(), handle)
        self.assertEqual(len(probe.snapshots), 3)

    def test_metadata_cannot_replace_lost_data(self):
        for key in ("id", "recordId", "record_id", None):
            for nested in (False, True):
                with self.subTest(key=key, nested=nested), self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(key, displaced=True, nested=nested)

    def test_intact_rows_and_identified_scalar_groups(self):
        for key in ("id", "recordId", "record_id"):
            with self.subTest(key=key):
                self.exercise(key, grouped=True)
                self.exercise(key, nested=True)
