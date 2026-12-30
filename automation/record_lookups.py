"""Plan calls from mandatory fields on the input object, never from a sample ID."""
from copy import copy
from itertools import islice
import re

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, schema_numbers, validator, wire_arguments
    from .generated_resources import LEGACY, references
    from .record_ids import is_identifier
    from .record_requirements import mandatory_fields
else:
    from generated_numbers import output_validator, schema_numbers, validator, wire_arguments
    from generated_resources import LEGACY, references
    from record_ids import is_identifier
    from record_requirements import mandatory_fields


SAMPLE_ERRORS = (LookupError, ValueError, TypeError, ArithmeticError, RecursionError,
                 SchemaError, Unresolvable)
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


def _options(rules):
    # A numeric bound can be declared separately from the field's type.
    kind = next((r["type"] for r, _, _ in rules if isinstance(r, dict) and "type" in r), None)
    for rule, scope, depth in rules:
        if kind and isinstance(rule, dict) and "type" not in rule:
            rule = copy(rule)
            rule["type"] = kind
        yield rule, scope, depth
    for rule, scope, depth in rules:
        if isinstance(rule, dict):
            for value in islice(rule.get("enum", ()), 1, None):
                yield {"const": value}, scope, depth


def conjunctive_fields(check, budget, max_depth, max_fields, sample, bindings):
    """Try each declaration in its own resource, validating against all the others."""
    required, parts = {}, []

    def visit(node, scope, depth):
        budget[0] -= 1
        if depth > max_depth or budget[0] < 0 or node is False:
            raise ValueError("Impossible or excessive input conjunction")
        if node is True:
            return
        scope = scope.at(node)
        for keyword, ref in references(node):
            visit(*scope.lookup(ref, keyword), depth + 1)
        if node.dialect in LEGACY and "$ref" in node:
            return
        for name in node.get("required", ()):
            required.setdefault(name, depth + 1)
        if len(required) > max_fields:
            raise ValueError("too many fields")
        parts.append((node, scope, depth + 1))
        for child in node.get("allOf", ()):
            visit(child, scope, depth + 1)

    visit(check.schema, check._resolver, 0)
    if bindings:
        required = {**dict.fromkeys(mandatory_fields(check), 1), **required}
        if len(required) > max_fields:
            raise ValueError("too many fields")
    elif not any("allOf" in node for node, _, _ in parts):
        return
    for name in sorted(required.keys() - bindings.keys()):
        rules = []
        for node, scope, depth in parts:
            props = node.get("properties", {})
            if name in props:
                rules.append((props[name], scope, depth))
            for pattern, rule in node.get("patternProperties", {}).items():
                if re.search(pattern, name):
                    rules.append((rule, scope, depth))
        if not rules:
            rules.append(({}, check._resolver, required[name]))
        for rule, scope, depth in _options(rules):
            if budget[0] <= 0:
                raise ValueError("example too complex")
            try:
                root = scope.document.resources[scope.base]
                value = sample(rule, root, name, depth=depth, budget=budget)
                candidate = wire_arguments({name: value})
                if candidate is None:
                    continue
                value = schema_numbers(candidate[name])
                if all(next(check.descend(value, part, resolver=local.at(part)), None) is None
                       for part, local, _ in rules):
                    yield name, candidate[name]
                    break
            except SAMPLE_ERRORS:
                continue
        else:
            raise ValueError("No compatible field example")


def is_lookup(tool):
    return (hints_for(tool).get("readOnlyHint") is True
            and any(is_identifier(k) for k in required_fields(tool)))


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
