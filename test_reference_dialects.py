"""The owner of a local destination supplies its dialect and active anchors."""
import unittest

from automation import generated
from test_condition_equivalence import DRAFT4
from test_dependency_guards import CURRENT, DRAFT7, DRAFT2019
import test_reference_modes


DRAFT6 = "http://json-schema.org/draft-06/schema#"


class ReferenceDialects(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_only_recursive_anchors_in_their_own_dialect_bind_the_child(self):
        tree = {"$schema": DRAFT2019, "$id": "tree", "$recursiveAnchor": True,
                "required": ["tag"], "properties": {"n": {"$recursiveRef": "#"}}}
        for dialect in (DRAFT7, DRAFT2019, CURRENT):
            for anchored in (False, True):
                doc = {"$schema": dialect, "definitions": {"t": tree},
                       "properties": {"a": {"$ref": "tree"}}, "required": ["outer"]}
                if anchored:
                    doc["$recursiveAnchor"] = "legacy" if dialect == CURRENT else True
                bound = anchored and dialect == DRAFT2019
                for factory in (generated.validator, generated.output_validator):
                    with self.subTest(dialect=dialect, anchored=anchored, factory=factory):
                        check = factory(doc, exact=True)
                        for value, valid in (({}, False), ({"tag": 2}, not bound), ({"outer": 2}, bound)):
                            data = {"outer": 1, "a": {"tag": 1, "n": value}}
                            self.assertEqual(check.is_valid(data), valid)

    def test_legacy_bridge_breaks_a_recursive_chain_even_with_an_inert_anchor(self):
        tree = {"$id": "tree", "$recursiveAnchor": True, "required": ["tag"],
                "properties": {"n": {"$recursiveRef": "#"}}}
        bridge = {"$id": "bridge", "$schema": DRAFT7, "$recursiveAnchor": True,
                  "properties": {"a": {"$ref": "tree"}}}
        doc = {"$schema": DRAFT2019, "$recursiveAnchor": True, "$ref": "bridge",
               "$defs": {"tree": tree, "bridge": bridge}, "required": ["outer"]}
        check = generated.output_validator(doc)
        self.assertTrue(check.is_valid({"outer": 1, "a": {"tag": 1, "n": {"tag": 2}}}))
        self.assertFalse(check.is_valid({"outer": 1, "a": {"tag": 1, "n": {"outer": 2}}}))

    def test_a_static_anchor_cannot_activate_an_inert_dynamic_declaration(self):
        for source, target in ((CURRENT, DRAFT2019), (DRAFT2019, CURRENT)):
            child = {"$schema": target, "$id": "child", "$dynamicAnchor": "node", "required": ["tag"]}
            doc = {"$schema": source, "$dynamicAnchor": "node", "required": ["outer"],
                   "$defs": {"child": child}}
            if source == CURRENT:
                child["$anchor"] = "node"
                doc["properties"] = {"next": {"$dynamicRef": "child#node"}}
            else:
                doc["$anchor"] = "node"
                doc["properties"] = {"next": {"$ref": "child#/properties/node"}}
                child["properties"] = {"node": {"$dynamicRef": "#node"}}
            with self.subTest(source=source):
                check = generated.output_validator(doc)
                self.assertTrue(check.is_valid({"outer": 1, "next": {"tag": 2}}))
                self.assertFalse(check.is_valid({"outer": 1, "next": {"outer": 2}}))

    def test_boolean_pointer_targets_start_in_draft_six(self):
        for dialect in (DRAFT4, DRAFT6, DRAFT7, DRAFT2019, CURRENT):
            for rule in (True, False, {}):
                doc = {"$schema": dialect, "$ref": "#/foo", "foo": rule}
                with self.subTest(dialect=dialect, rule=rule):
                    if dialect == DRAFT4 and isinstance(rule, bool):
                        self.stop(doc)
                    else:
                        self.assertEqual(generated.output_validator(doc).is_valid({}), rule is not False)
        self.assertTrue(generated.output_validator({"$schema": DRAFT4, "foo": False}).is_valid({}))

    def test_pointer_uses_the_target_dialect_across_resource_boundaries(self):
        for outer, owner in ((DRAFT4, CURRENT), (CURRENT, DRAFT4)):
            for named in (False, True):
                child = {"$schema": owner, "flag": True}
                if named:
                    child["id" if owner == DRAFT4 else "$id"] = "child"
                doc = {"$schema": outer, "definitions": {"owner": child}, "$ref": "#/definitions/owner/flag"}
                with self.subTest(outer=outer, named=named):
                    if owner == DRAFT4:
                        self.stop(doc)
                    else:
                        self.assertTrue(generated.output_validator(doc).is_valid({}))
