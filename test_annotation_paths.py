"""Static evaluation must preserve the possible instance types and annotation guards."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS, X
import test_reference_modes


ROOT = {"$ref": "#"}
CHOICE = {"anyOf": [True, ROOT]}


class AnnotationPaths(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_nested_allof_depends_on_type_not_key_order(self):
        ref = {"$ref": "#/properties/child"}
        for dialect, keyword in DIALECTS:
            all_of = [{keyword: {"x": ref}}, {"if": X, "else": ref}]
            for kind in ("object", ["object"]):
                for first in (True, False):
                    child = ({"type": kind, "allOf": all_of} if first else
                             {"allOf": all_of, "type": kind})
                    doc = {"$schema": dialect, "required": ["child"], "properties": {"child": child}}
                    with self.subTest(dialect=dialect, kind=kind, first=first):
                        self.stop(doc)

    def test_object_or_string_has_a_safe_path(self):
        ref = {"$ref": "#/properties/child"}
        for dialect, keyword in DIALECTS:
            for kind in (["object", "string"], ["string", "object"], "string"):
                child = {"allOf": [{keyword: {"x": ref}}, {"if": X, "else": ref}], "type": kind}
                doc = {"$schema": dialect, "required": ["child"], "properties": {"child": child}}
                with self.subTest(dialect=dialect, kind=kind):
                    self.assertTrue(generated.output_validator(doc).is_valid({"child": "ok"}))

    def test_annotated_conditional_paths_must_agree(self):
        for dialect, _ in DIALECTS[1:]:
            for extra in (True, False):
                for keyword in ("allOf", "dependentSchemas"):
                    body = ({"allOf": [{"if": X, "then": CHOICE}, {"if": X, "else": CHOICE}]}
                            if keyword == "allOf" else
                            {"if": X, "else": CHOICE, "dependentSchemas": {"x": CHOICE}})
                    with self.subTest(dialect=dialect, extra=extra, keyword=keyword):
                        self.stop({"$schema": dialect, **body, "unevaluatedProperties": extra})

    def test_annotated_dependency_and_direct_complement(self):
        for dialect, _ in DIALECTS[1:]:
            doc = {"$schema": dialect, "dependentSchemas": {"x": CHOICE}, "if": X, "else": ROOT}
            with self.subTest(dialect=dialect):
                self.assertTrue(generated.output_validator(doc).is_valid({"x": 1}))
                self.stop({**doc, "unevaluatedProperties": True})

    def test_invalid_branches_do_not_contribute_annotations(self):
        for dialect, _ in DIALECTS[1:]:
            for node in ({"anyOf": [True, {**X, **CHOICE}]},
                         {"if": X, "then": CHOICE}, {"dependentSchemas": {"x": CHOICE}}):
                doc = {"$schema": dialect, "not": X, **node, "unevaluatedProperties": False}
                with self.subTest(dialect=dialect, node=node):
                    check = generated.output_validator(doc)
                    self.assertTrue(check.is_valid({}))
                    self.assertFalse(check.is_valid({"x": 1}))
