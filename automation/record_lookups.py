"""Plan calls from mandatory fields on the input object, never from a sample ID."""
import re

if __package__:
    from .generated_fields import SAMPLE_ERRORS
    from .generated_numbers import output_validator, schema_numbers, validator, wire_arguments
    from .record_companions import companion_sets
    from .record_ids import is_identifier
    from .record_requirements import mandatory_fields
else:
    from generated_fields import SAMPLE_ERRORS
    from generated_numbers import output_validator, schema_numbers, validator, wire_arguments
    from record_companions import companion_sets
    from record_ids import is_identifier
    from record_requirements import mandatory_fields


_EFFECTS = ("readOnlyHint", "destructiveHint", "openWorldHint", "idempotentHint")
_SENSITIVE = re.compile(r"password|secret|token|api[_-]?key|authorization", re.I)


def hints_for(tool):
    hints = tool.get("annotations")
    if isinstance(hints, dict) and all(type(hints[k]) is bool for k in _EFFECTS if k in hints):
        return hints
    return {}


def sensitive_fields(value):
    """Check keys in both schema declarations and the final outgoing JSON."""
    if isinstance(value, dict):
        return any(_SENSITIVE.fullmatch(key) or sensitive_fields(child) for key, child in value.items())
    return isinstance(value, list) and any(map(sensitive_fields, value))


def call_schema(tool):
    """Check safety and schema validity before deriving any argument from a record."""
    hints = hints_for(tool)
    if (hints.get("destructiveHint") is True or hints.get("openWorldHint") is True or
            not (hints.get("readOnlyHint") is True or
                 (hints.get("destructiveHint") is False and hints.get("openWorldHint") is False))):
        return None, "unsafe or unspecified effects"
    if sensitive_fields(tool["inputSchema"]):
        return None, "sensitive field"
    try:
        check = validator(tool["inputSchema"], exact=True)
        if "outputSchema" in tool:
            output_validator(tool["outputSchema"], exact=True)
    except ValueError as exc:
        return None, str(exc)
    return check, ""


def required_fields(tool):
    """Collect fields required on the same object, including across alternatives."""
    root = tool["inputSchema"]
    if not isinstance(root, dict):
        return ()
    if not root.keys() & {"allOf", "anyOf", "oneOf", "$ref", "$dynamicRef", "$recursiveRef",
                          "if", "dependencies", "dependentSchemas", "dependentRequired"}:
        return tuple(root.get("required", ()))
    return mandatory_fields(validator(root, exact=True))


def conjunctive_fields(check, budget, max_depth, max_fields, sample, bindings):
    """Choose a complete, safe call before committing to one alternative."""
    for args in companion_sets(check, budget, max_depth, max_fields, sample, bindings):
        try:
            native = wire_arguments(args)
            if native is None or sensitive_fields(native) or not check.is_valid(schema_numbers(native)):
                continue
        except SAMPLE_ERRORS:
            continue
        for name in sorted(native.keys() - bindings.keys()):
            yield name, native[name]
        return


def is_lookup(tool):
    return (hints_for(tool).get("readOnlyHint") is True
            and any(is_identifier(k) for k in required_fields(tool)))


def lookup_for(tools):
    """Prefer a single required ID, then allow mandatory non-ID companions."""
    fallback = None
    for tool in tools:
        if hints_for(tool).get("readOnlyHint") is not True:
            continue
        required = required_fields(tool)
        keys = [k for k in required if is_identifier(k)]
        if len(keys) != 1 or call_schema(tool)[0] is None:
            continue
        if len(required) == 1:
            return tool, keys[0]
        if fallback is None:
            fallback = tool, keys[0]
    return fallback


def bindings_for(tool, identifiers):
    """A generic ID can supply only a single, unambiguous read key."""
    if not identifiers:
        return {}
    required = required_fields(tool)
    bindings = {k: identifiers[k] for k in required if k in identifiers}
    keys = [k for k in required if is_identifier(k)]
    if (len(keys) == 1 and "id" in identifiers
            and hints_for(tool).get("readOnlyHint") is True):
        bindings.setdefault(keys[0], identifiers["id"])
    return bindings
