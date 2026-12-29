"""Prove uniform string items along the same active schema path for each group."""
import re

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, UnknownType
from referencing.exceptions import Unresolvable
from referencing.jsonschema import lookup_recursive_ref, specification_with

if __package__:
    from . import generated
    from .generated_resources import LEGACY
    from .persistence import arguments_for
else:
    import generated
    from generated_resources import LEGACY
    from persistence import arguments_for


# An unresolved optional field or alternative cannot serve as positive evidence.
_UNUSABLE = (Unresolvable, SchemaError, UnknownType, re.error, RecursionError,
             LookupError, TypeError, ValueError, AttributeError, ArithmeticError)


def _proofs(check, field, sample):
    """Return paths proving string items. None means no usable, tuple-free path."""
    budget = 512

    def visit(rule, scope, dialect, value, level=0, path=()):
        nonlocal budget
        budget -= 1
        if budget < 0 or len(path) > 48 or rule is False:
            return None
        if rule is True:
            return set()
        if next(check.descend(value, rule, resolver=scope), None) is not None:
            return None

        def enter(node):
            cls = generated.dialect_of(node, dialect)
            resource = specification_with(cls.META_SCHEMA["$schema"]).create_resource(node)
            return scope.in_subresource(resource), cls

        def child(node, step, instance=value, depth=level):
            return visit(node, *enter(node), instance, depth, path + (step,))

        required = []
        for keyword in ("$ref", "$dynamicRef", "$recursiveRef"):
            if keyword not in rule or keyword not in dialect.VALIDATORS:
                continue
            ref = rule[keyword]
            base, _, fragment = ref.partition("#")
            if fragment.startswith("/"):
                generated.local_schema(scope.lookup(base or "#").contents, "#" + fragment)
            # Our local scope distinguishes static and dynamic references.
            # A standard referencing resolver handles dynamic anchors itself.
            if hasattr(scope, "callers"):
                target = scope.lookup(ref, keyword)
            elif keyword == "$recursiveRef":
                target = lookup_recursive_ref(scope)
            else:
                target = scope.lookup(ref)
            cls = generated.dialect_of(target.contents, dialect)
            evidence = visit(target.contents, target.resolver, cls, value, level, path + (keyword,))
            if dialect in LEGACY:
                return evidence
            required.append(evidence)

        if level == 0:
            covered = field in rule.get("properties", {})
            if covered:
                required.append(child(rule["properties"][field], field, value[field], 1))
            for pattern, node in rule.get("patternProperties", {}).items():
                if re.search(pattern, field):
                    covered = True
                    required.append(child(node, ("pattern", pattern), value[field], 1))
            if not covered and "additionalProperties" in rule:
                required.append(child(rule["additionalProperties"], "additionalProperties", value[field], 1))
            for op in ("dependencies", "dependentSchemas"):
                if op not in dialect.VALIDATORS:
                    continue
                for key, node in rule.get(op, {}).items():
                    if key in value and not isinstance(node, list):
                        required.append(child(node, (op, key)))
        elif level == 1:
            if ("prefixItems" in dialect.VALIDATORS and "prefixItems" in rule
                    or isinstance(rule.get("items"), list)):
                return None
            if "items" in rule:
                elements = [child(rule["items"], "items", label, 2) for label in value]
                if not elements or None in elements:
                    return None
                required.append(set.intersection(*elements))
        elif level == 2 and rule.get("type") in ("string", ["string"]):
            required.append({path})

        if "if" in dialect.VALIDATORS and "if" in rule:
            condition_scope, _ = enter(rule["if"])
            condition = next(check.descend(value, rule["if"], resolver=condition_scope), None) is None
            arm = "then" if condition else "else"
            if arm in rule:
                required.append(child(rule[arm], arm))
        for index, node in enumerate(rule.get("allOf", ())):
            required.append(child(node, ("allOf", index)))
        for op in ("anyOf", "oneOf"):
            if op not in rule:
                continue
            options = []
            for index, node in enumerate(rule[op]):
                try:
                    result = child(node, (op, index))
                except _UNUSABLE:
                    continue
                if result is not None:
                    options.append(result)
            if not options:
                return None
            required.append(set().union(*options))
        return None if None in required else set().union(*required)

    dialect = generated.dialect_of(check.schema, Draft202012Validator)
    return visit(check.schema, check._resolver, dialect, sample)


def tag_field(writer, examples):
    schema = writer["inputSchema"]
    check = generated.validator(schema, exact=True)
    names = ("tags", "labels", "categories")
    keys = dict.fromkeys(key for key in schema.get("properties", {}) if key in names)
    if any(op in schema for op in ("$ref", "if", "allOf", "anyOf", "oneOf", "dependencies", "dependentSchemas")):
        keys.update(dict.fromkeys(names))
    for key in keys:
        common = None
        for args, group in examples:
            try:
                sample = arguments_for(writer, {**args, key: group})
                if sample is None:
                    break
                evidence = _proofs(check, key, generated.schema_numbers(sample))
            except _UNUSABLE:
                break
            if not evidence:
                break
            common = evidence if common is None else common & evidence
            if not common:
                break
        else:
            if common:
                return key
