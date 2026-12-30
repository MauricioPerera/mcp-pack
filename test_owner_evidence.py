"""A successful put still needs a durable owner, unique marker and distinct receipt."""
from copy import deepcopy
import unittest

from test_owner_identity import INTEGER, TEXT, obj
from test_parent_identities import sessions
from test_persistence import tools
from test_record_identity import lookup_tools
from test_record_paths import VALUE


class OwnerEvidence(unittest.TestCase):
    def store(self, change=None, *, key="id"):
        writer, reader = tools()
        if change != "scalar":
            writer["inputSchema"] = obj(data=TEXT, rank={"const": 1})

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, **{key: len(db) + 1}) if key else args)
                return {"ok": True}
            self.assertEqual(name, "list")
            if change == "scalar":
                return {"items": [row["data"] for row in db]}
            rows, history = deepcopy(db), []
            if len(rows) >= 2:
                first = rows[0]
                if change == "owner":
                    first[key] += 100
                if change == "content":
                    first["rank"] = True
                if change == "scalar-copy":
                    history.append(first["data"])
                    first["data"] = "lost"
                if change == "whole-copy":
                    history.append(rows.pop(0))
                rows.reverse()
            return {"rows": rows, "audit": {"history": history}}

        probe, _ = sessions([writer, reader], handle)
        self.assertIsNone(probe.lookup)
        self.assertEqual([item.created for item in probe.items], [{}, {}, {}])

    def test_first_read_binds_the_owner_even_without_a_receipt_or_lookup(self):
        for key in ("id", "record_id", "recordId"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "identity"):
                self.store("owner", key=key)

    def test_neither_a_history_copy_nor_a_different_json_type_preserves_the_row(self):
        for key in ("id", None):
            for change in ("scalar-copy", "whole-copy", "content"):
                with self.subTest(key=key, change=change), self.assertRaisesRegex(ValueError, "identity"):
                    self.store(change, key=key)

    def test_scalar_storage_and_reordered_rows_are_supported(self):
        self.store("scalar")
        self.store()
        self.store(key=None)

    def duplicate(self, source, shape, form):
        writer, reader, get = lookup_tools()
        writer["inputSchema"] = obj(data=shape, title=TEXT)

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                rows = [db[-1]]
            elif name == "get":
                rows = [db[args["id"] - 1]]
            else:
                self.assertEqual(name, "list")
                rows = list(db)
            if rows and name == source:
                rows.append({"id": 999, "alias": form(deepcopy(rows[0]["data"]))})
            return {"rows": rows}

        sessions([writer, reader, get], handle)

    def test_an_alias_cannot_wrap_a_complete_scalar_or_array_marker(self):
        strings = {"type": "array", "items": TEXT}
        for source in ("put", "list", "get"):
            for shape, wrap in ((TEXT, lambda x: [x]), (TEXT, lambda x: {"items": [x]}),
                                (strings, lambda x: x), (strings, lambda x: {"items": x})):
                with self.subTest(source=source, shape=shape), self.assertRaisesRegex(ValueError, "identity"):
                    self.duplicate(source, shape, wrap)

    def test_partial_arrays_and_unrelated_metadata_are_not_second_owners(self):
        pair = {"type": "array", "items": TEXT, "minItems": 2}
        for source in ("put", "list", "get"):
            with self.subTest(source=source):
                self.duplicate(source, pair, lambda x: x[:1])
                self.duplicate(source, pair, lambda x: [x[0], "other"])
                self.duplicate(source, TEXT, lambda x: [x + "-suffix"])

    def receipt(self, shape, *, change=None, echo=False):
        writer, reader = tools()
        fields = writer["inputSchema"]["properties"]
        fields["parent_id"] = INTEGER
        if echo:
            fields["data"] = VALUE
        receipt = obj(id=INTEGER)
        if shape != "extra":
            receipt["properties"]["version"] = {"const": 2}
        if shape == "mandatory":
            receipt["required"].append("version")
        writer["outputSchema"] = obj(data=receipt)

        def handle(db, name, args, phase):
            if name == "put":
                db.append(args if echo else dict(args, id=len(db) + 1))
                value = dict(args["data"]) if echo else {"id": len(db)}
                if change == "conflict":
                    value["recordId"] = 999
                return {"data": dict(value, version=2)}
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if rows and change == "owner":
                rows[0]["id"] = 555
            if len(rows) == 3 and change == "parent":
                rows[1]["parent_id"] = 777
            return {"rows": rows}

        probe, db = sessions([writer, reader], handle)
        self.assertEqual(probe.mode, "unavailable" if echo else "parent")
        self.assertEqual([row.get("parent_id") for row in db], [None] * 3 if echo else [None, 1, 2])

    def test_typed_id_receipt_accepts_required_or_allowed_version(self):
        for shape in ("mandatory", "optional", "extra"):
            with self.subTest(shape=shape):
                self.receipt(shape)

    def test_metadata_does_not_disable_identity_or_parent_checks(self):
        for shape in ("mandatory", "optional", "extra"):
            for change in ("owner", "parent", "conflict"):
                with self.subTest(shape=shape, change=change), self.assertRaisesRegex(ValueError, "identity|parent"):
                    self.receipt(shape, change=change)

    def test_required_metadata_on_a_real_echo_does_not_create_a_parent(self):
        for shape in ("mandatory", "optional", "extra"):
            with self.subTest(shape=shape):
                self.receipt(shape, echo=True)
