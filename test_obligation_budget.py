"""The fallback cannot expand a shared subgraph before checking the work budget."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from automation import generated
from automation.generated_references import Scope
from automation.record_companions import companion_sets
from test_persistence import tools


def repeated(depth):
    definitions = {"leaf": {"required": ["data"], "properties": {"data": {"type": "string"}}}}
    target = "leaf"
    for n in range(depth):
        ref = {"$ref": "#/definitions/" + target}
        target = f"level{n}"
        definitions[target] = {"anyOf": [ref, {"allOf": [ref, {"required": [f"k{n}"]}]}]}
    return {"type": "object", "definitions": definitions, "allOf": [{"$ref": "#/definitions/" + target}]}


class ObligationBudget(unittest.TestCase):
    def lookups(self, callback, limit):
        original, trace = Scope.lookup, []

        def observed(scope, *args):
            trace.append(args)
            return original(scope, *args)

        with patch.object(Scope, "lookup", observed):
            result = callback()
        self.assertLessEqual(len(trace), limit)
        return result

    def test_the_initial_proof_and_sampling_share_remaining_work(self):
        schema = repeated(8)
        check = generated.validator(schema, exact=True)
        self.assertTrue(check.is_valid({"data": "ok"}))
        for remaining in (0, 1, 8, generated.SAMPLE_WORK):
            budget = [remaining]
            with self.subTest(remaining=remaining):
                def attempt():
                    return list(companion_sets(check, budget, generated.SAMPLE_DEPTH,
                                               generated.SAMPLE_FIELDS, generated.sample, {}))
                self.assertEqual(self.lookups(attempt, remaining), [])

    def test_classification_and_generation_are_bounded_separately(self):
        writer = tools()[0]
        writer["inputSchema"] = repeated(9)
        before = deepcopy(writer)
        self.assertEqual(generated.SAMPLE_WORK, 128)
        self.lookups(lambda: generated.required_fields(writer), generated.SAMPLE_WORK)
        self.assertEqual(self.lookups(lambda: generated.cases(writer), generated.SAMPLE_WORK)[0], [])
        self.assertEqual(writer, before)

    def test_small_repeated_paths_and_partial_products(self):
        writer = tools()[0]
        writer["inputSchema"] = repeated(1)
        self.assertEqual(generated.required_fields(writer), ("data",))
        self.assertEqual(generated.cases(writer)[0], [{"data": "sample"}])
        choices = [{"required": ["itemId", f"k{n}"]} for n in range(150)]
        writer["inputSchema"] = {"type": "object", "required": ["page"], "anyOf": choices + [{}]}
        self.assertEqual(generated.required_fields(writer), ("page",))
