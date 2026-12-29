"""Identity must survive partial echoes, ID-only replies, renaming and schema annotations."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_record_identity import lookup_tools


TEXT = {"type": "string"}
INTEGER = {"type": "integer"}


def obj(**fields):
    return {"type": "object", "required": list(fields), "properties": fields}


class OwnerIdentity(unittest.TestCase):
    def sessions(self, *, query=True, data=TEXT, parent=None, title=False, output=None,
                 ack=None, alter=None, key="id"):
        tools = lookup_tools()
        if not query:
            tools.pop()
        writer = tools[0]
        schema = writer["inputSchema"]
        fields = schema["properties"]
        fields["data"] = data
        if title:
            fields["title"] = TEXT
            schema["required"].append("title")
        if parent:
            fields[parent] = INTEGER
        if output:
            writer["outputSchema"] = output
        probe = Records(tools)
        stores = {"original": [], "empty": []}
        queries = []

        def invoke(name, args):
            if name == "put":
                row = deepcopy(args)
                if key:
                    row[key] = len(db) + 1
                db.append(row)
                value = ack(row) if ack else row
            elif name == "get":
                queries.append(args["id"])
                value = db[args["id"] - 1]
            else:
                self.assertEqual(name, "list")
                value = {"rows": db}
            value = deepcopy(value)
            if alter:
                value = alter(name, value)
            return {"content": [], "structuredContent": value}

        with redirect_stdout(io.StringIO()):
            for step, storage in probe.sessions():
                db = stores[storage]
                probe.check_live(deepcopy(tools))
                step(invoke)
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)
        self.assertEqual(queries, [1, 2, 3] * 3 if query else [])
        return probe.mode, [r.get(parent) for r in stores["original"]]

    def test_partial_duplicate_is_still_a_contradiction(self):
        for source in ("put", "list", "get"):
            for field in ("title", "data"):
                def alter(name, value):
                    if name != source:
                        return value
                    rows = value["rows"] if name == "list" else [value]
                    return {"rows": rows + [{field: r[field], "id": 100 + r["id"]} for r in rows]}

                with self.subTest(source=source, field=field), self.assertRaisesRegex(ValueError, "identity"):
                    self.sessions(title=True, alter=alter)
        self.sessions(title=True)

    def test_extra_rows_with_other_values_are_allowed(self):
        def unrelated(name, value):
            if name == "list":
                value["rows"].append({"id": 101, "title": "other"})
            return value
        self.sessions(title=True, alter=unrelated)

    def test_declared_identity_without_a_get_tool(self):
        for name in ("record_id", "recordId", "id"):
            def change(method, value):
                if method == "list":
                    for row in value["rows"]:
                        row[name] += 100
                return value

            output = obj(**{name: INTEGER}, data=TEXT)
            with self.subTest(name=name):
                self.sessions(query=False, key=name, output=output)
                with self.assertRaisesRegex(ValueError, "identity"):
                    self.sessions(query=False, key=name, output=output, alter=change)

    def test_an_id_only_ack_can_use_the_input_name(self):
        for wrapper in ("data", "record"):
            with self.subTest(wrapper=wrapper):
                mode, links = self.sessions(parent="parent_id", output=obj(**{wrapper: obj(id=INTEGER)}),
                                            ack=lambda row: {wrapper: {"id": row["id"]}})
                self.assertEqual((mode, links), ("parent", [None, 1, 2]))

    def test_descriptions_do_not_turn_payload_ids_into_parents(self):
        data = obj(id={"const": 47}, data=TEXT)
        for item in (data, {"type": "array", "items": data}):
            for described in (False, True):
                shape = dict(item, description="copy") if described else item
                with self.subTest(shape=shape):
                    result = self.sessions(query=False, data=item, parent="parent_id",
                                           output=obj(data=shape), key=None)
                    self.assertEqual(result, ("unavailable", [None] * 3))

    def test_exact_parent_field_wins_in_either_order(self):
        for keys in (("id", "record_id"), ("record_id", "id")):
            output = {"type": "object", "properties": dict.fromkeys(keys, INTEGER),
                      "required": ["record_id"]}
            with self.subTest(keys=keys):
                result = self.sessions(query=False, parent="parent_record_id",
                                       output=output, key="record_id")
                self.assertEqual(result, ("parent", [None, 1, 2]))
