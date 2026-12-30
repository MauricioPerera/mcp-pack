"""A storage plan needs one safe writer for all three generated markers."""
import unittest
from unittest.mock import patch

from automation.records import Records
from test_parent_identities import sessions
from test_persistence import tools


class SharedWriter(unittest.TestCase):
    def exercise(self, first, *, alternative=False, unsafe=False):
        catalog = tools()
        catalog[0]["inputSchema"]["properties"]["data"]["pattern"] = "^(sample|probe[0-9][0-9a-f]{19})$"
        if alternative:
            other = dict(tools()[0], name="other")
            other["annotations"]["destructiveHint"] = unsafe
            catalog.insert(1, other)
        marks, called = iter(first), []

        def token(size):
            return next(marks) + "0" * 19 if size == 10 else "a" * (size * 2)

        def handle(db, name, args, phase):
            if name != "list":
                called.append(name)
                db.append(args)
                return {"ok": True}
            return {"rows": db}

        with patch("automation.persistence.secrets.token_hex", side_effect=token):
            if "a" in first and (not alternative or unsafe):
                self.assertIsNone(Records(catalog).plan)
                return
            probe, db = sessions(catalog, handle)
        expected = "other" if "a" in first else "put"
        self.assertEqual(called, [expected] * 3)
        self.assertEqual([row["data"] for row in db], [item.token for item in probe.items])
        self.assertEqual([item.plan[0][0]["name"] for item in probe.items], called)

    def test_a_missing_plan_at_any_index_skips_the_probe(self):
        for first in ("a13", "1a3", "12a"):
            with self.subTest(first=first):
                self.exercise(first)
                self.exercise(first, alternative=True, unsafe=True)

    def test_a_shared_writer_beats_three_independent_choices(self):
        for first in ("123", "a13", "1a3", "12a"):
            with self.subTest(first=first):
                self.exercise(first, alternative=True)
