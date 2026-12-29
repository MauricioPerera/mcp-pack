"""An input can have identifiers of its own, distinct from a record identity."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_record_identity import lookup_tools
from test_record_paths import VALUE


class OwnerPaths(unittest.TestCase):
    def exercise(self, key="id", wrong=None, array=False, phase=0, bare=False):
        tools = lookup_tools()
        if key is None:
            tools.pop()
        else:
            tools[-1]["inputSchema"] = {"type": "object", "required": [key],
                                        "properties": {key: {"type": "integer"}}}
            field = {"type": "array", "items": VALUE} if array else VALUE
            tools[0]["inputSchema"]["properties"]["data"] = field
        probe = Records(tools)
        stores = {"original": [], "empty": []}
        queries = []

        def visible(row, source):
            if source != wrong or phase != index:
                return deepcopy(row)
            if not key:
                return {"data": "other", "unrelated": [row["data"]]}
            value = deepcopy(row["data"])
            (value[0] if array else value)["id"] = row[key]
            return {key: row[key] + 100, "data": value}

        def invoke(name, args):
            if name == "put":
                row = deepcopy(args)
                if key:
                    row[key] = len(db) + 1
                db.append(row)
                result = {key: row[key]} if bare else visible(row, name)
            elif name == "get":
                queries.append(args[key])
                result = visible(db[args[key] - 1], name)
            else:
                self.assertEqual(name, "list")
                result = {"rows": [visible(row, name) for row in db]}
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for index, (step, folder) in enumerate(probe.sessions()):
                db = stores[folder]
                probe.check_live(deepcopy(tools))
                step(invoke)
        self.assertEqual(queries, [1, 2, 3] * 3 if key else [])
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)

    def test_incorrect_input_object_is_not_a_record(self):
        for array in (False, True):
            self.exercise(array=array, bare=True)
            for source in ("put", "get", "list"):
                with self.subTest(source=source, array=array), self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(array=array, wrong=source, bare=source != "put")

    def test_custom_identity_outside_the_value_drives_every_lookup(self):
        for key in ("record_id", "recordId"):
            for array in (False, True):
                with self.subTest(key=key, array=array):
                    self.exercise(key=key, array=array)

    def test_incorrect_custom_identity_is_checked_after_restarts(self):
        for source in ("get", "list"):
            for phase in (0, 1, 3):
                with self.subTest(source=source, phase=phase), self.assertRaisesRegex(ValueError, "identity"):
                    self.exercise(key="record_id", wrong=source, phase=phase)

    def test_no_id_still_requires_the_retained_field(self):
        self.exercise(key=None)
        for source, phase in (("put", 0), ("list", 0), ("list", 1), ("list", 3)):
            with self.subTest(source=source, phase=phase), self.assertRaisesRegex(ValueError, "identity"):
                self.exercise(key=None, wrong=source, phase=phase)

    def test_active_dynamic_references_can_prove_labels(self):
        from test_effective_labels import STRINGS
        from test_numeric_dialects import CURRENT, DRAFT7
        for target in (STRINGS, {"type": "string"}):
            for op, dialect, expected in (("$ref", CURRENT, "tags"), ("$dynamicRef", CURRENT, "tags"),
                                          ("$dynamicRef", DRAFT7, "categories")):
                ref = {op: "#node"}
                field = ref if "items" in target else {"type": "array", "items": ref}
                tools = lookup_tools()
                schema = tools[0]["inputSchema"]
                schema.update({"$schema": dialect, "$defs": {"t": {"$dynamicAnchor": "node", **target}}})
                schema["properties"].update(tags=field, categories=STRINGS)
                with self.subTest(op=op, dialect=dialect, target=target):
                    self.assertEqual(Records(tools).tag, expected)
