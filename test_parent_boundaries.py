"""Metadata on a repeated payload field cannot manufacture a parent identity."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import unittest

from automation.records import Records
from test_persistence import tools


VALUE = {"type": "object", "required": ["id", "data"],
         "properties": {"id": {"const": 47}, "data": {"type": "string"}}}


class ParentBoundaries(unittest.TestCase):
    def sessions(self, update, *, array=False, wrapper=False, external=False):
        writer, reader = tools()
        value = deepcopy(VALUE)
        fields = writer["inputSchema"]["properties"]
        fields["data"] = {"type": "array", "items": value} if array else value
        fields["parent_id"] = {"type": "integer"}
        updated = deepcopy(value)
        update(updated)
        props = {"data": {"type": "array", "items": updated} if array else updated}
        if external:
            props["id"] = {"type": "integer"}
        output = {"type": "object", "properties": props}
        if wrapper:
            output = {"type": "object", "properties": {"data": {"type": "array", "items": output}}}
        writer["outputSchema"] = output
        probe = Records([writer, reader])
        self.assertEqual(probe.mode, "parent" if external else "unavailable")
        stores = {"original": [], "empty": []}

        def invoke(name, args):
            if name == "put":
                row = deepcopy(args)
                if external:
                    row["id"] = len(db) + 1
                db.append(row)
                result = {"data": [row]} if wrapper else row
            else:
                self.assertEqual(name, "list")
                result = {"rows": db}
            return {"content": [], "structuredContent": result}

        with redirect_stdout(io.StringIO()):
            for step, folder in probe.sessions():
                db = stores[folder]
                probe.check_live(deepcopy([writer, reader]))
                step(invoke)
        self.assertEqual([row.get("parent_id") for row in db], [None, 1, 2] if external else [None] * 3)
        self.assertEqual(stores["empty"], [])
        self.assertEqual(len(probe.snapshots), 3)

    def test_internal_id_is_independent_of_annotations_and_required_order(self):
        for change in (lambda s: s.update(description="Saved value"),
                       lambda s: s.update(title="Saved value"),
                       lambda s: s["properties"]["data"].update(description="Text"),
                       lambda s: s["required"].reverse()):
            for array in (False, True):
                for wrapper in (False, True):
                    with self.subTest(change=change, array=array, wrapper=wrapper):
                        self.sessions(change, array=array, wrapper=wrapper)

    def test_outer_identity_is_still_available_inside_a_same_named_envelope(self):
        for array in (False, True):
            for wrapper in (False, True):
                with self.subTest(array=array, wrapper=wrapper):
                    self.sessions(lambda s: s.update(title="Saved value"), array=array,
                                  wrapper=wrapper, external=True)
