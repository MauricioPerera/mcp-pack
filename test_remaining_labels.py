"""An unevaluated item rule must cover every label under the active dialect."""
import unittest

from test_dependency_guards import CURRENT, DRAFT7, DRAFT2019
from test_label_alternatives import choose
from test_owner_identity import TEXT
from test_parent_identities import sessions
from test_persistence import tools


class RemainingLabels(unittest.TestCase):
    def test_uncovered_positions_can_supply_the_whole_group(self):
        for dialect in (DRAFT2019, CURRENT):
            for item in (TEXT, {"$ref": "#/$defs/label"}, {"allOf": [TEXT, True]}):
                writer, reader = tools()
                schema = writer["inputSchema"]
                schema.update({"$schema": dialect, "$defs": {"label": TEXT}})
                schema["properties"]["tags"] = {"type": "array", "unevaluatedItems": item}

                def handle(db, name, args, phase):
                    if name == "put":
                        db.append(args)
                        return {"ok": True}
                    return {"rows": db}

                with self.subTest(dialect=dialect, item=item):
                    probe, rows = sessions([writer, reader], handle)
                    self.assertEqual((probe.tag, probe.mode), ("tags", "shared-labels"))
                    self.assertEqual([row["tags"] for row in rows], [probe.labels_for(i) for i in range(3)])

    def test_already_covered_positions_and_tuples_are_ineligible(self):
        field = {"type": "array", "unevaluatedItems": TEXT}
        self.assertIsNone(choose(DRAFT7, field, fallback=False))
        for dialect, prefix in ((CURRENT, "prefixItems"), (DRAFT2019, "items")):
            for extra in ({"items": True}, {"allOf": [{"items": True}]},
                          {"anyOf": [True, {"items": True}]}, {prefix: [TEXT]},
                          {"contains": {"const": "red"}, "minContains": 0}):
                with self.subTest(dialect=dialect, extra=extra):
                    self.assertEqual(choose(dialect, {**field, **extra}), "categories")

    def test_only_applicable_and_successful_siblings_can_cover_items(self):
        for dialect in (DRAFT2019, CURRENT):
            for extra in ({"if": False, "then": {"items": True}},
                          {"anyOf": [True, {"items": {"type": "integer"}}]}):
                with self.subTest(dialect=dialect, extra=extra):
                    field = {"type": "array", "unevaluatedItems": TEXT, **extra}
                    self.assertEqual(choose(dialect, field), "tags")
