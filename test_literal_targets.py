"""A literal keeps its meaning even if a pointer also indexes it as a schema."""
import unittest

from automation import generated
from test_dependency_guards import DIALECTS
from test_predicate_annotations import schema
import test_reference_modes


def condition(dialect, keyword, first, second, targets):
    def rule(value):
        literal = {"title": value}
        return {"properties": {"x": {keyword: literal if keyword == "const" else [literal]}}}

    doc = schema(dialect, rule(second), first=rule(first))
    path = "const" if keyword == "const" else "enum/0"
    doc["definitions"] = {str(i): {"$ref": f"#/allOf/{i}/if/properties/x/{path}"} for i in targets}
    return doc


class LiteralTargets(unittest.TestCase):
    stop = test_reference_modes.ReferenceModes.stop

    def test_one_indexed_occurrence_does_not_split_equal_predicates(self):
        for dialect, _ in DIALECTS:
            for keyword in ("const", "enum"):
                with self.subTest(dialect=dialect, keyword=keyword):
                    self.stop(condition(dialect, keyword, "same", "same", [0]))

    def test_two_indexed_literals_still_compare_their_titles(self):
        for dialect, _ in DIALECTS:
            for keyword in ("const", "enum"):
                with self.subTest(dialect=dialect, keyword=keyword):
                    doc = condition(dialect, keyword, "first", "second", [0, 1])
                    check = generated.output_validator(doc)
                    self.assertTrue(check.is_valid({"x": {"title": "second"}}))
