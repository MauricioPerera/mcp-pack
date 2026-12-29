"""Plan calls from mandatory fields on the input object, never from a sample ID."""
import json
import re

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, schema_numbers, validator
    from .generated_resources import LEGACY, references
    from .record_ids import is_identifier
else:
    from generated_numbers import output_validator, schema_numbers, validator
    from generated_resources import LEGACY, references
    from record_ids import is_identifier


def call_schema(tool):
    """Check safety and schema validity before deriving any argument from a record."""
    hints = tool.get("annotations") or {}
    if (hints.get("destructiveHint") is True or hints.get("openWorldHint") is True or
            not (hints.get("readOnlyHint") is True or
                 (hints.get("destructiveHint") is False and hints.get("openWorldHint") is False))):
        return None, "unsafe or unspecified effects"
    encoded = json.dumps(schema_numbers(tool["inputSchema"]), default=str)
    if re.search(r'(?i)"(?:password|secret|token|api[_-]?key|authorization)"\s*:', encoded):
        return None, "sensitive field"
    try:
        check = validator(tool["inputSchema"], exact=True)
        if "outputSchema" in tool:
            output_validator(tool["outputSchema"], exact=True)
    except ValueError as exc:
        return None, str(exc)
    return check, ""


def required_fields(tool):
    """Follow same-instance conjunctions and local references in their own scope."""
    root = tool["inputSchema"]
    if not isinstance(root, dict):
        return ()
    if not root.keys() & {"allOf", "$ref", "$dynamicRef", "$recursiveRef"}:
        return tuple(root.get("required", ()))

    check = validator(root, exact=True)
    pending = [(check.schema, check._resolver)]
    seen, fields = set(), {}
    while pending:
        node, parent = pending.pop()
        if not isinstance(node, dict):
            continue
        scope = parent.at(node)
        state = id(node), scope.base, scope.callers
        if state in seen:
            continue
        seen.add(state)
        for keyword, ref in references(node):
            try:
                pending.append(scope.lookup(ref, keyword))
            except (Unresolvable, SchemaError, RecursionError):
                # An unresolved example is not evidence that any ID is required.
                continue
        if node.dialect in LEGACY and "$ref" in node:
            continue
        fields.update(dict.fromkeys(node.get("required", ())))
        pending.extend((child, scope) for child in reversed(node.get("allOf", ())))
    return tuple(fields)


def is_lookup(tool):
    return ((tool.get("annotations") or {}).get("readOnlyHint") is True
            and any(is_identifier(k) for k in required_fields(tool)))


def bindings_for(tool, identifiers):
    """A generic ID can supply only a single, unambiguous read key."""
    if not identifiers:
        return {}
    required = required_fields(tool)
    bindings = {k: identifiers[k] for k in required if k in identifiers}
    keys = [k for k in required if is_identifier(k)]
    if (len(keys) == 1 and "id" in identifiers
            and (tool.get("annotations") or {}).get("readOnlyHint") is True):
        bindings.setdefault(keys[0], identifiers["id"])
    return bindings
