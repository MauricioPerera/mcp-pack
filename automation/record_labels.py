"""Prove uniform string items along the same active schema path for each group."""
import re

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, UnknownType
from referencing.exceptions import Unresolvable
from referencing.jsonschema import lookup_recursive_ref, specification_with

if __package__:
    from . import generated
    from .generated_evaluated import _locations
    from .generated_resources import LEGACY
    from .persistence import arguments_for, has_marker
else:
    import generated
    from generated_evaluated import _locations
    from generated_resources import LEGACY
    from persistence import arguments_for, has_marker


# An unresolved optional field or alternative cannot serve as positive evidence.
_UNUSABLE = (Unresolvable, SchemaError, UnknownType, re.error, RecursionError,
             LookupError, TypeError, ValueError, AttributeError, ArithmeticError)


def _uniform(check, field, samples):
    """Evaluate each alternative against the entire group before accepting it.

    None rules out a path. False permits it without proving string items.
    True proves the item type for all values that reached this rule.
    """
    budget = 512

    def visit(rule, scope, dialect, values, level=0, depth=0):
        nonlocal budget
        budget -= 1
        if budget < 0 or depth > 48 or rule is False or not values:
            return None
        if rule is True:
            return False
        if any(next(check.descend(v, rule, resolver=scope), None) is not None for v in values):
            return None

        def enter(node):
            cls = generated.dialect_of(node, dialect)
            resource = specification_with(cls.META_SCHEMA["$schema"]).create_resource(node)
            return scope.in_subresource(resource), cls

        def child(node, instances=values, at=level):
            return visit(node, *enter(node), instances, at, depth + 1)

        def selected(node, subset, at=level):
            # A conditional rule may veto a tuple for just one record.
            # It can supply the common item type only if all records used it.
            if subset:
                result = child(node, subset, at)
                required.append(result if len(subset) == len(values) or result is None else False)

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
            evidence = visit(target.contents, target.resolver, cls, values, level, depth + 1)
            if dialect in LEGACY:
                return evidence
            required.append(evidence)

        if level == 0:
            groups = [v[field] for v in values]
            covered = field in rule.get("properties", {})
            if covered:
                required.append(child(rule["properties"][field], groups, 1))
            for pattern, node in rule.get("patternProperties", {}).items():
                if re.search(pattern, field):
                    covered = True
                    required.append(child(node, groups, 1))
            if not covered and "additionalProperties" in rule:
                required.append(child(rule["additionalProperties"], groups, 1))
            # Only successful applicators at this schema location can cover
            # the field before unevaluatedProperties runs.
            extra = "unevaluatedProperties"
            if extra in dialect.VALIDATORS and extra in rule:
                selected(rule[extra], [v[field] for v in values
                                       if field not in _locations(check, scope, rule, v, extra)], 1)
            for op in ("dependencies", "dependentSchemas"):
                if op not in dialect.VALIDATORS:
                    continue
                for key, node in rule.get(op, {}).items():
                    if not isinstance(node, list):
                        selected(node, [v for v in values if key in v])
        elif level == 1:
            if ("prefixItems" in dialect.VALIDATORS and "prefixItems" in rule
                    or isinstance(rule.get("items"), list)):
                return None
            labels = [label for group in values for label in group]
            if "items" in rule:
                required.append(child(rule["items"], labels, 2))
            # The same rule must cover every position of every group.
            # Successful siblings (including contains) may have consumed some.
            extra = "unevaluatedItems"
            if (extra in dialect.VALIDATORS and extra in rule
                    and not any(set(_locations(check, scope, rule, group, extra)) for group in values)):
                required.append(child(rule[extra], labels, 2))
        elif level == 2 and rule.get("type") in ("string", ["string"]):
            required.append(True)

        if "if" in dialect.VALIDATORS and "if" in rule:
            condition_scope, _ = enter(rule["if"])
            arms = {"then": [], "else": []}
            for value in values:
                matches = next(check.descend(value, rule["if"], resolver=condition_scope), None) is None
                arms["then" if matches else "else"].append(value)
            for arm, subset in arms.items():
                if arm in rule:
                    selected(rule[arm], subset)
        for node in rule.get("allOf", ()):
            required.append(child(node))
        for op in ("anyOf", "oneOf"):
            if op not in rule:
                continue
            option = None
            for node in rule[op]:
                try:
                    result = child(node)
                except _UNUSABLE:
                    continue
                if result is not None:
                    option = result
                    # The complete schema, including oneOf uniqueness, was
                    # validated above. Reserve work for other required rules.
                    if result:
                        break
            if option is None:
                return None
            required.append(option)
        return None if None in required else any(required)

    dialect = generated.dialect_of(check.schema, Draft202012Validator)
    return visit(check.schema, check._resolver, dialect, samples)


def tag_field(writer, examples, *, markers=()):
    schema = writer["inputSchema"]
    check = generated.validator(schema, exact=True)
    names = ("tags", "labels", "categories")
    keys = dict.fromkeys(key for key in schema.get("properties", {}) if key in names)
    patterns = schema.get("patternProperties", {})
    for name in names:
        if any(re.search(pattern, name) for pattern in patterns):
            keys.setdefault(name)
    if schema.keys() & {"$ref", "$dynamicRef", "$recursiveRef", "if", "allOf", "anyOf", "oneOf",
                        "dependencies", "dependentSchemas"}:
        keys.update(dict.fromkeys(names))
    # Prefer an unoccupied field. Replacing a required value is safe only
    # when every final request still carries its own persistence marker.
    for key in sorted(keys, key=lambda name: any(name in args for args, _ in examples)):
        try:
            samples = [arguments_for(writer, {**args, key: group}) for args, group in examples]
            if any(not has_marker(sample, token) for sample, token in zip(samples, markers)):
                continue
            if None not in samples and _uniform(check, key, generated.schema_numbers(samples)):
                return key
        except _UNUSABLE:
            continue
