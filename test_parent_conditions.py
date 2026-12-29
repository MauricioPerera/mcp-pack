"""Bind parent declarations in the active input and receipt, never another branch."""
from copy import deepcopy
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_owner_identity import INTEGER, obj
from test_parent_identities import sessions
from test_persistence import tools


PARENT = {"properties": {"parent_id": INTEGER}}


class ParentConditions(unittest.TestCase):
    def exercise(self, dialect, layout, receipt, *, expected=True, drop=False):
        writer, reader = tools()
        direct = writer["inputSchema"]
        if layout == "ref":
            direct["properties"].update(PARENT["properties"])
            schema = {"type": "object", "definitions": {"input": direct}, "$ref": "#/definitions/input"}
        elif layout == "conjunction":
            schema = {"type": "object", "allOf": [direct, PARENT]}
        elif layout == "inactive":
            schema = dict(direct, **{"if": {"required": ["absent"]}, "then": PARENT})
        else:
            schema = dict(direct, **{"if": {"required": ["data"]}, "then": PARENT})
        writer["inputSchema"] = dict(schema, **{"$schema": dialect})
        writer["outputSchema"] = {"$schema": dialect, "type": "object", **receipt}
        generated.check_schemas([writer, reader])

        def handle(db, name, args, phase):
            if name == "put":
                row = dict(args, id=len(db) + 1)
                db.append(row)
                return {"ok": True, "id": row["id"]}
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if drop and phase == 1:
                rows[1].pop("parent_id", None)
            return {"rows": rows}

        probe, rows = sessions([writer, reader], handle)
        self.assertEqual(probe.mode, "parent" if expected else "unavailable")
        self.assertEqual([row.get("parent_id") for row in rows], [None, 1, 2] if expected else [None] * 3)

    def test_composed_inputs_keep_parent_evidence(self):
        for dialect, _ in DIALECTS:
            for layout in ("ref", "conjunction", "conditional"):
                with self.subTest(dialect=dialect, layout=layout):
                    self.exercise(dialect, layout, obj(id=INTEGER))
                    with self.assertRaisesRegex(ValueError, "parent|relationship|changed"):
                        self.exercise(dialect, layout, obj(id=INTEGER), drop=True)

    def test_selected_receipt_guards_provide_parent_keys(self):
        for dialect, dependency in DIALECTS:
            ids = obj(id=INTEGER)
            for rule in ({"if": {"required": ["ok"]}, "then": ids},
                         {"if": {"required": ["missing"]}, "else": ids},
                         {dependency: {"ok": ids}}):
                with self.subTest(dialect=dialect, rule=rule):
                    self.exercise(dialect, "ref", {"required": ["ok"], **rule})

    def test_inactive_declarations_do_not_prove_a_parent(self):
        for dialect, dependency in DIALECTS:
            ids = obj(id=INTEGER)
            with self.subTest(dialect=dialect):
                self.exercise(dialect, "inactive", ids, expected=False)
                self.exercise(dialect, "ref", {"if": {"required": ["missing"]}, "then": ids}, expected=False)
                self.exercise(dialect, "ref", {dependency: {"missing": ids}}, expected=False)
