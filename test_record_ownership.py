"""Only complete evidence of one record can establish persistence."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import unittest

from automation.persistence import Probe
from automation.records import Records
from test_persistence import tools
from test_record_identity import lookup_tools
from test_record_paths import VALUE


TEXT = {"type": "string"}
OBJECT = {"type": "object", "required": ["text"], "properties": {"text": TEXT}}


class RecordOwnership(unittest.TestCase):
    def exercise(self, *, source=None, alter=None, phase=0, shape=OBJECT, two=False,
                 ids=True, key="id", parent=False, wrapper=None, bare=False):
        catalog = lookup_tools() if ids else tools()
        writer = catalog[0]
        fields = writer["inputSchema"]["properties"]
        fields["data"] = deepcopy(shape)
        if two:
            fields["title"] = TEXT
            writer["inputSchema"]["required"].append("title")
        if ids:
            catalog[-1]["inputSchema"] = {"type": "object", "required": [key],
                                          "properties": {key: {"type": "integer"}}}
        if parent:
            fields["parent_id"] = {"type": "integer"}
            props = {"data": deepcopy(shape)}
            if ids:
                props[key] = {"type": "integer"}
            output = {"type": "object", "properties": props}
            if wrapper:
                output = {"properties": {wrapper: {"type": "array", "items": output}}}
            writer["outputSchema"] = output
        probe = Records(catalog)
        stores = {"original": [], "empty": []}
        queries = []

        def visible(row, name):
            copy = deepcopy(row)
            return alter(copy) if source == name and phase == index else copy

        def invoke(name, args):
            if name == "put":
                row = deepcopy(args)
                if ids:
                    row[key] = len(db) + 1
                db.append(row)
                result = {key: row[key]} if bare else visible(row, name)
            elif name == "get":
                queries.append(args[key])
                result = visible(db[args[key] - 1], name)
            else:
                self.assertEqual(name, "list")
                result = {"rows": [visible(row, name) for row in db]}
            if wrapper and name != "list":
                result = {wrapper: [result]}
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for index, (step, folder) in enumerate(probe.sessions()):
                db = stores[folder]
                probe.check_live(deepcopy(catalog))
                step(invoke)
        self.assertEqual(queries, [1, 2, 3] * 3 if ids else [])
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)
        if parent:
            self.assertEqual(probe.mode, "parent" if ids else "unavailable")
            self.assertEqual([row.get("parent_id") for row in db], [None, 1, 2] if ids else [None] * 3)

    def test_unexpected_rows_inside_the_payload_are_not_metadata(self):
        for shape, key in ((OBJECT, "id"), ({"type": "array", "items": VALUE}, "record_id")):
            def hide(row):
                nested = dict(deepcopy(row), **{key: row[key] + 100})
                target = row["data"][0] if isinstance(row["data"], list) else row["data"]
                target["extra"] = {"rows": [nested]}
                return row

            for source, phase in (("put", 0), ("list", 0), ("get", 0), ("get", 1), ("list", 3)):
                with self.subTest(source=source, phase=phase, key=key):
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise(shape=shape, key=key, source=source, alter=hide, phase=phase)

    def test_payload_metadata_and_id_only_acknowledgements_are_legal(self):
        def metadata(row):
            row["data"]["info"] = {"id": 93, "text": "unrelated"}
            return row

        self.exercise(shape=VALUE, source="put", alter=metadata)
        self.exercise(two=True, bare=True)

    def test_parent_selection_excludes_nested_input_ids(self):
        for shape in (VALUE, {"type": "array", "items": VALUE}):
            for wrapper in (None, "record", "data"):
                for ids in (False, True):
                    with self.subTest(shape=shape, wrapper=wrapper, ids=ids):
                        self.exercise(shape=shape, ids=ids, parent=True, wrapper=wrapper)

    def test_every_marked_field_is_required_in_one_row(self):
        for source in ("put", "list", "get"):
            for change in (lambda row: dict(row, data="lost"),
                           lambda row: {k: v for k, v in row.items() if k != "title"}):
                with self.subTest(source=source, change=change):
                    with self.assertRaisesRegex(ValueError, "identity"):
                        self.exercise(shape=TEXT, two=True, source=source, alter=change)
        with self.assertRaisesRegex(ValueError, "identity"):
            self.exercise(ids=False, two=True, source="list", alter=lambda row: {"title": row["title"]})

    def test_substrings_and_keys_do_not_prove_a_scalar_record(self):
        for wrong in (lambda row: {"data": "prefix-" + row["data"]},
                      lambda row: {row["data"]: "other"}):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "observable|identity|missing"):
                self.exercise(shape=TEXT, ids=False, source="list", alter=wrong)
        self.exercise(shape=TEXT, ids=False)

    def test_resource_and_text_readers_need_a_complete_value(self):
        for use_resource in (False, True):
            for kind in ("json", "raw", "substring", "key"):
                probe = Probe(tools())
                store = {}

                def invoke(name, args):
                    if name == "put":
                        token = args["data"]
                        store["item:1"] = {"json": json.dumps({"value": token}), "raw": token,
                                           "substring": "prefix-" + token, "key": json.dumps({token: 1})}[kind]
                        return {"content": [{"type": "resource_link", "uri": "item:1"}]}
                    texts = ["[]"] if use_resource or not store else store.values()
                    return {"content": [{"type": "text", "text": text} for text in texts]}

                def resources(uri=None):
                    return set(store) if uri is None else [store[uri]]

                with self.subTest(resource=use_resource, kind=kind), redirect_stdout(io.StringIO()):
                    reader = resources if use_resource else None
                    if kind in ("substring", "key"):
                        with self.assertRaisesRegex(ValueError, "not observable"):
                            probe.write(invoke, reader)
                    else:
                        probe.write(invoke, reader)
                        probe.reopen(invoke, reader)
                        store["item:1"] = probe.token + "-suffix"
                        with self.assertRaisesRegex(ValueError, "missing"):
                            probe.recover(invoke, reader)
