"""An exact marker can have only one scalar or object row in a response."""
import unittest

from test_parent_identities import sessions
from test_persistence import tools


class ScalarMultiplicity(unittest.TestCase):
    def exercise(self, extra=None, *, grouped=False, source="list"):
        def handle(db, name, args, phase):
            if name == "put":
                db.append(args["data"])
                if source != name:
                    return {"ok": True}
            else:
                self.assertEqual(name, "list")
            rows = db[-1:] if name == "put" else list(db)
            if name == source and rows:
                first = rows[0]
                rows.extend({"copy": [first], "object": [{"data": first}],
                             "prefix": [first + "-other"], None: []}[extra])
            return {"groups": [{"id": 1, "rows": rows}]} if grouped else {"items": rows}

        probe, _ = sessions(tools(), handle)
        self.assertEqual(len(probe.snapshots), 3)

    def test_one_extra_exact_scalar_or_object_is_ambiguous(self):
        for source in ("put", "list"):
            for extra in ("copy", "object"):
                for grouped in (False, True):
                    with self.subTest(source=source, extra=extra, grouped=grouped):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.exercise(extra, grouped=grouped, source=source)

    def test_unrelated_scalar_with_same_prefix_does_not_claim_the_record(self):
        for grouped in (False, True):
            for extra in (None, "prefix"):
                with self.subTest(grouped=grouped, extra=extra):
                    self.exercise(extra, grouped=grouped)
