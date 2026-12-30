"""Only a receipt on the marked row's path can confirm its identifier."""
from decimal import Decimal
import unittest

from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_record_identity import lookup_tools


class PathReceipts(unittest.TestCase):
    def exercise(self, key, *, wrapper, conflict=False, declared=True):
        catalog = lookup_tools()
        catalog[2]["inputSchema"] = obj(**{key: INTEGER})
        row = obj(**{key: INTEGER}, data=TEXT)
        envelope = obj(record=row, audit=obj(**{key: INTEGER}))
        if declared:
            envelope = {"allOf": [envelope, obj(**{key: INTEGER})]}
        if wrapper == "array":
            envelope = {"type": "array", "items": envelope}
        catalog[0]["outputSchema"] = obj(result=envelope) if wrapper else envelope
        calls = []

        def handle(db, name, args, phase):
            if name == "put":
                identity = len(db) + 1
                db.append(dict(args, **{key: identity}))
                echoed = identity + 100 if conflict else Decimal(identity)
                result = {key: echoed, "record": db[-1], "audit": {key: identity + 200}}
                if wrapper == "array":
                    result = [result]
                return {"result": result} if wrapper else result
            if name == "get":
                calls.append(args[key])
                return db[args[key] - 1]
            self.assertEqual(name, "list")
            return {"rows": list(db)}

        sessions(catalog, handle)
        self.assertEqual(calls, [1, 2, 3] * 3)

    def test_a_declared_ancestor_cannot_contradict_the_marked_record(self):
        for key in ("recordId", "record_id", "id"):
            for wrapper in (None, "object", "array"):
                with self.subTest(key=key, wrapper=wrapper):
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise(key, wrapper=wrapper, conflict=True)

    def test_equal_receipts_and_independent_declared_audits_are_allowed(self):
        for key in ("recordId", "record_id", "id"):
            for wrapper in (None, "object", "array"):
                with self.subTest(key=key, wrapper=wrapper):
                    self.exercise(key, wrapper=wrapper)

    def test_undeclared_metadata_on_a_nested_wrapper_is_not_a_receipt(self):
        for wrapper in ("object", "array"):
            with self.subTest(wrapper=wrapper):
                self.exercise("recordId", wrapper=wrapper, conflict=True, declared=False)
