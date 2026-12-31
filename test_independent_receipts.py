"""An unrelated branch cannot supply the key of a marker-only echo."""
import unittest

from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class IndependentReceipts(unittest.TestCase):
    def exercise(self, *, identified=False, nested=False, audit=True, conflict=False):
        tools = lookup_tools()
        fields = {"id": INTEGER} if identified else {}
        wrapper = obj(entry=obj(data=TEXT, **fields))
        if conflict:
            wrapper["properties"]["id"] = INTEGER
        output = obj(result=wrapper) if nested else wrapper
        if audit:
            output["properties"]["events"] = {"type": "array", "items": obj(id=INTEGER, status=TEXT)}
        tools[0]["outputSchema"] = output
        calls = []

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                envelope = {"entry": db[-1] if identified else args}
                if conflict:
                    envelope["id"] = 77
                reply = {"result": envelope} if nested else envelope
                if audit:
                    reply["events"] = [{"id": 300, "status": "accepted"}]
                return reply
            if name == "get":
                calls.append((phase, args["id"]))
                return db[args["id"] - 1]
            self.assertEqual(name, "list")
            return {"rows": db}

        if conflict:
            with self.assertRaisesRegex(ValueError, "identity"):
                sessions(tools, handle)
            self.assertEqual(calls, [])
        else:
            sessions(tools, handle)
            self.assertEqual(calls, [(i, k) for i in (0, 1, 3) for k in (1, 2, 3)])

    def test_sibling_events_have_their_own_identity(self):
        for identified in (False, True):
            for nested in (False, True):
                for audit in (False, True):
                    with self.subTest(identified=identified, nested=nested, audit=audit):
                        self.exercise(identified=identified, nested=nested, audit=audit)

    def test_an_ancestor_is_still_a_receipt(self):
        for identified in (False, True):
            for nested in (False, True):
                with self.subTest(identified=identified, nested=nested):
                    self.exercise(identified=identified, nested=nested, conflict=True)
