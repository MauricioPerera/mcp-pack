"""A renamed copy inside a second identified record is still a claim."""
from copy import deepcopy
import unittest

from test_parent_identities import sessions
from test_record_identity import lookup_tools
from test_record_ownership import OBJECT


class NestedClaims(unittest.TestCase):
    def observe(self, source, variant, *, phase=None, alias="id"):
        catalog = lookup_tools()
        catalog[0]["inputSchema"]["properties"]["data"] = deepcopy(OBJECT)

        def handle(db, name, args, index):
            def wrap(row):
                if source != name or phase is not None and phase != index:
                    return row
                if variant == "wrapper":
                    return {"id": row["id"], "result": {"record": row}}
                token = row["data"]["text"]
                values = {"renamed": row["data"], "array": [{"note": [token]}],
                          "clean": [{"note": "unrelated"}], "key": {token: "other"}}
                return {"rows": [row, {alias: row["id"] + 100, "meta": values[variant]}]}

            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return wrap(db[-1])
            if name == "get":
                return wrap(db[args["id"] - 1])
            return {"items": [wrap(row) for row in db]}

        sessions(catalog, handle)

    def test_second_record_cannot_claim_a_marker_even_when_it_is_stable(self):
        for source in ("put", "list", "get"):
            for alias in ("id", "recordId", "record_id"):
                for variant in ("renamed", "array"):
                    with self.subTest(source=source, alias=alias, variant=variant):
                        with self.assertRaisesRegex(ValueError, "identity"):
                            self.observe(source, variant, alias=alias)

    def test_late_claim_is_rejected_before_comparing_snapshots(self):
        for source, phase in (("get", 1), ("list", 3)):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "identity"):
                self.observe(source, "array", phase=phase)

    def test_id_confirming_wrapper_and_unrelated_metadata_are_legal(self):
        for source in ("put", "list", "get"):
            for variant in ("clean", "wrapper", "key"):
                with self.subTest(source=source, variant=variant):
                    self.observe(source, variant)
