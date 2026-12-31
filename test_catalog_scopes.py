"""Only a successfully promoted ancestor can supply a reference scope."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
import test_extension_descendants


def catalog(dialect, literal, parent, *, reverse=False, nested=None, indirect=False):
    path = "#/parent"
    first = {"$ref": "#/hop" if indirect else path}
    last = {"$ref": path + "/entry"}
    fields = {"a": first, "b": last}
    rule = {"entry": {"$ref": "#/definitions"}, **parent}
    if nested is not None:
        rule.update({"$id": "nested", "definitions": {"const": nested}})
    doc = {"$schema": dialect, "$id": "https://example.invalid/root", "parent": rule,
           "definitions": {"const": literal}, "properties": dict(reversed(fields.items())) if reverse else fields}
    if indirect:
        doc["hop"] = {"$ref": path}
    return [{"name": "read", "inputSchema": doc}]


class CatalogScopes(unittest.TestCase):
    setUp = test_extension_descendants.ExtensionDescendants.setUp
    verify = test_extension_descendants.ExtensionDescendants.verify
    compare = test_extension_descendants.ExtensionDescendants.compare

    def test_invalid_ancestors_cannot_redirect_a_descendant_away_from_a_literal(self):
        for dialect, _ in DIALECTS:
            for parent in ({"type": "invalid"}, {"multipleOf": 0}, {"properties": {"n": {"type": 7}}},
                           {"minItems": -1}, {"required": ["a", "a"]}):
                for reverse in (False, True):
                    with self.subTest(dialect=dialect, parent=parent, reverse=reverse):
                        a, b = (catalog(dialect, {"description": label}, parent, reverse=reverse,
                                        nested={"description": "inner"}) for label in ("a", "b"))
                        check = generated.validator(a[0]["inputSchema"], exact=True)
                        self.assertTrue(check.is_valid({"b": {"description": "a"}}))
                        self.assertFalse(check.is_valid({"b": {"description": "b"}}))
                        self.compare(a, b, False)

    def test_a_valid_parent_with_a_resource_selects_only_its_own_literal(self):
        for dialect, _ in DIALECTS:
            for valid, scoped in ((True, True), (True, False), (False, True), (False, False)):
                with self.subTest(dialect=dialect, valid=valid, scoped=scoped):
                    def doc(outer, inner):
                        return catalog(dialect, {"required": outer}, {"type": "object" if valid else "bad"},
                                       nested={"required": inner} if scoped else None, indirect=True)

                    keys = ["a", "b"]
                    self.compare(doc(keys, keys), doc(keys[::-1], keys), valid and scoped)
                    if scoped:
                        self.compare(doc(keys, keys), doc(keys, keys[::-1]), False)

    def test_the_invalid_parent_cannot_hide_the_descendants_own_identifier(self):
        def doc(dialect, label):
            packed = catalog(dialect, {}, {"type": "invalid"}, nested={})
            schema = packed[0]["inputSchema"]
            schema["parent"]["$id"] = "nested/"
            schema["parent"]["entry"] = {"$id": "branch", "description": label, "value": {"description": label}}
            schema["properties"]["c"] = {"$ref": "branch#/value"}
            return packed

        for dialect, _ in DIALECTS:
            with self.subTest(dialect=dialect):
                self.compare(doc(dialect, "a"), doc(dialect, "b"), True)
