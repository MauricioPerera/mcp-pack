"""Collect JSON Schema annotations using the same local scopes as validation."""
import re

if __package__:
    from .generated_resources import LEGACY, references
else:
    from generated_resources import LEGACY, references


def _matches(check, scope, rule, value):
    errors = check.descend(value, rule, resolver=scope.at(rule))
    return next(errors, None) is None


def _branches(check, scope, schema, value):
    """Yield schemas applying to this instance, with their destination scopes."""
    for keyword, ref in references(schema):
        yield scope.lookup(ref, keyword)

    for keyword in ("allOf", "anyOf", "oneOf"):
        for rule in schema.get(keyword, ()):
            if _matches(check, scope, rule, value):
                yield rule, scope.at(rule)

    active = schema.dialect.VALIDATORS
    if "if" in active and "if" in schema:
        condition = schema["if"]
        matches = _matches(check, scope, condition, value)
        if matches:
            yield condition, scope.at(condition)
        arm = "then" if matches else "else"
        if arm in schema:
            yield schema[arm], scope.at(schema[arm])

    # Draft 4–7 dependencies validate data, but do not supply annotations
    # to an enclosing unevaluatedProperties rule from a later dialect.
    if isinstance(value, dict) and "dependentSchemas" in active:
        for name, rule in schema.get("dependentSchemas", {}).items():
            if name in value:
                yield rule, scope.at(rule)


def _locations(check, scope, schema, value, keyword, *, nested=False):
    """Collect names or indices, without applying the enclosing rule to itself."""
    if isinstance(schema, bool):
        return
    if schema.dialect in LEGACY and "$ref" in schema:
        target, child = scope.lookup(schema["$ref"], "$ref")
        yield from _locations(check, child, target, value, keyword, nested=True)
        return

    active = schema.dialect.VALIDATORS
    # A successful nested unevaluated* rule accounts for all remaining slots.
    if nested and keyword in active and keyword in schema:
        yield from value if isinstance(value, dict) else range(len(value))
        return
    if isinstance(value, dict):
        if "additionalProperties" in schema:
            yield from value
        else:
            yield from schema.get("properties", {})
            for pattern in schema.get("patternProperties", {}):
                yield from (name for name in value if re.search(pattern, name))
    else:
        if "items" in schema:
            items = schema["items"]
            if not isinstance(items, list) or "additionalItems" in schema:
                yield from range(len(value))
                return
            yield from range(len(items))
        if "prefixItems" in active:
            yield from range(len(schema.get("prefixItems", ())))
        if "contains" in active and "contains" in schema:
            for index, item in enumerate(value):
                if _matches(check, scope, schema["contains"], item):
                    yield index

    for rule, child in _branches(check, scope, schema, value):
        yield from _locations(check, child, rule, value, keyword, nested=True)


def unevaluated(check, keyword, rule, value, schema):
    """Validate only the locations left over by adjacent successful applicators."""
    properties = keyword == "unevaluatedProperties"
    if not isinstance(value, dict if properties else list):
        return
    scope = check._resolver
    covered = set(_locations(check, scope, schema, value, keyword))
    for key in value if properties else range(len(value)):
        if key not in covered:
            errors = check.descend(value[key], rule, path=key, resolver=scope.at(rule))
            if properties:
                # Property validation collects all errors, even under is_valid().
                yield from list(errors)
            else:
                # Each item is a separate validity test, even under anyOf.
                error = next(errors, None)
                if error is not None:
                    yield error
