"""Labels may be declared by an active pattern or a dynamic reference alone."""
from copy import deepcopy
import unittest

from automation import generated
from test_effective_labels import STRINGS
from test_numeric_dialects import CURRENT, DRAFT7
from test_parent_identities import sessions
from test_persistence import tools


class LabelDiscovery(unittest.TestCase):
    def exercise(self, rule, field, *, dialect=CURRENT, drop=False):
        writer, reader = tools()
        writer["inputSchema"].update({"$schema": dialect, **rule})
        generated.check_schemas([writer, reader])

        def handle(db, name, args, phase):
            if name == "put":
                db.append(dict(args, id=len(db) + 1))
                return {"ok": True}
            rows = deepcopy(db)
            if drop and phase == 1:
                rows[1].pop(field, None)
            return {"rows": rows}

        probe, db = sessions([writer, reader], handle)
        self.assertEqual(probe.tag, field)
        if field:
            self.assertEqual(probe.mode, "shared-labels")
            self.assertEqual([row[field] for row in db], [probe.labels_for(i) for i in range(3)])
        else:
            self.assertEqual(probe.mode, "unavailable")

    def test_recognized_patterns_and_dynamic_references(self):
        for key in ("tags", "labels", "categories"):
            for rule in ({"patternProperties": {"^" + key + "$": STRINGS}},
                         {"$dynamicRef": "#grouping", "$defs": {
                             "values": {"$dynamicAnchor": "grouping", "properties": {key: STRINGS}}}}):
                with self.subTest(key=key, rule=rule):
                    self.exercise(rule, key)
                    with self.assertRaisesRegex(ValueError, "label"):
                        self.exercise(rule, key, drop=True)

    def test_patterns_work_in_legacy_schemas_without_activating_future_keywords(self):
        self.exercise({"patternProperties": {"^tags$": STRINGS}}, "tags", dialect=DRAFT7)
        self.exercise({"$dynamicRef": "#/definitions/grouping",
                       "definitions": {"grouping": {"properties": {"tags": STRINGS}}}}, None, dialect=DRAFT7)

    def test_unrelated_non_string_and_incompatible_variants_do_not_prove_tags(self):
        self.exercise({"patternProperties": {"^extra$": STRINGS}}, None)
        split = {"anyOf": [{"maxItems": 1}, {"minItems": 2}]}
        for rule in ({"type": "array", "items": {"type": "integer"}}, {**STRINGS, **split}):
            self.exercise({"patternProperties": {"^tags$": rule}}, None)
