"""Use the actual boundary of the submitted value when inferring a parent."""
from copy import deepcopy
import unittest

from test_parent_boundaries import VALUE
from test_parent_identities import sessions
from test_persistence import tools


class ParentLayouts(unittest.TestCase):
    def exercise(self, variant, *, external=False, drop=False):
        writer, reader = tools()
        inputs = writer["inputSchema"]
        inputs["properties"]["parent_id"] = {"type": "integer"}
        sent = deepcopy(VALUE)
        returned = deepcopy(VALUE)
        if variant == "ref":
            inputs["$defs"] = {"value": sent}
            sent = {"$ref": "#/$defs/value"}
        elif variant == "input":
            sent = {"allOf": [sent]}
        elif variant == "output":
            returned = {"allOf": [returned]}
        elif variant == "metadata":
            returned["properties"]["version"] = {"type": "integer"}
        elif variant == "generic":
            returned = {"type": "object"}
        inputs["properties"]["data"] = sent
        if external:
            returned = {"type": "object", "required": ["id", "data"],
                        "properties": {"id": {"type": "integer"}, "data": returned}}
        writer["outputSchema"] = {"type": "object", "required": ["data"],
                                  "properties": {"data": returned}}

        def handler(db, name, args, phase):
            if name == "put":
                if external:
                    args["id"] = 101 + len(db)
                db.append(args)
                return {"data": args} if external else args
            self.assertEqual(name, "list")
            rows = deepcopy(db)
            if drop:
                for row in rows:
                    row.pop("parent_id", None)
            return {"rows": rows}

        probe, db = sessions([writer, reader], handler)
        self.assertEqual(probe.mode, "parent" if external else "unavailable")
        self.assertEqual([r.get("parent_id") for r in db], [None, 101, 102] if external else [None] * 3)

    def test_wrapped_object_still_has_a_parent_when_only_its_type_is_declared(self):
        self.exercise("generic", external=True)
        with self.assertRaisesRegex(ValueError, "parent"):
            self.exercise("generic", external=True, drop=True)

    def test_internal_id_does_not_escape_a_reference_composition_or_extension(self):
        for variant in ("ref", "input", "output", "metadata"):
            for external in (False, True):
                with self.subTest(variant=variant, external=external):
                    self.exercise(variant, external=external)
