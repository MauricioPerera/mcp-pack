"""Grouping must leave a verifiable marker on each submitted record."""
from copy import deepcopy
import unittest

from test_effective_labels import STRINGS
from test_numeric_dialects import CURRENT, DRAFT7
from test_parent_identities import sessions
from test_persistence import tools


class GroupMarkers(unittest.TestCase):
    def exercise(self, schema, selected, *, marked="tags"):
        writer, reader = tools()
        writer["inputSchema"] = schema

        def store(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            self.assertEqual(name, "list")
            return {"rows": db}

        probe, db = sessions([writer, reader], store)
        self.assertEqual(probe.tag, selected)
        self.assertEqual(probe.mode, "shared-labels" if selected else "unavailable")
        for item, row in zip(probe.items, db):
            self.assertEqual(row[marked], item.token if marked == "data" else [item.token])
        if selected:
            groups = [row[selected] for row in db]
            self.assertEqual(list(map(len, groups)), [1, 2, 1])
            self.assertEqual(groups[0] + groups[2], groups[1])
            self.assertNotEqual(groups[0], groups[2])

    def test_the_only_marker_must_survive_even_if_no_group_is_possible(self):
        for rule in (STRINGS, {"$ref": "#/$defs/group"}):
            schema = {"type": "object", "required": ["tags"], "properties": {"tags": rule},
                      "$defs": {"group": STRINGS}}
            with self.subTest(rule=rule):
                self.exercise(schema, None)

    def test_prefer_an_available_group_over_the_occupied_field(self):
        for fields in ({"tags": STRINGS, "categories": STRINGS},
                       {"categories": STRINGS, "tags": STRINGS}):
            with self.subTest(order=list(fields)):
                schema = {"type": "object", "required": ["tags"], "properties": fields}
                self.exercise(schema, "categories")

    def test_root_reference_supplies_an_optional_group(self):
        for dialect, keyword, expected in ((CURRENT, "$dynamicRef", "tags"), (CURRENT, "$ref", "tags"),
                                           (DRAFT7, "$dynamicRef", None)):
            schema = tools()[0]["inputSchema"]
            group = deepcopy(schema)
            group["properties"]["tags"] = STRINGS
            schema.update({"$schema": dialect, keyword: "#/$defs/group", "$defs": {"group": group}})
            with self.subTest(dialect=dialect, keyword=keyword):
                self.exercise(schema, expected, marked="data")
