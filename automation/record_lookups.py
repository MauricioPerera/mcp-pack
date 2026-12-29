"""Plan calls from mandatory fields on the input object, never from a sample ID."""
from collections import defaultdict, deque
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
    """Collect fields required on the same object, including across alternatives."""
    root = tool["inputSchema"]
    if not isinstance(root, dict):
        return ()
    if not root.keys() & {"allOf", "anyOf", "oneOf", "$ref", "$dynamicRef", "$recursiveRef"}:
        return tuple(root.get("required", ()))

    check = validator(root, exact=True)
    pending, fields, parents = [], {}, defaultdict(list)

    def register(node, parent):
        if not isinstance(node, dict):
            return None
        scope = parent.at(node)
        state = id(node), scope.base, scope.callers
        if state not in fields:
            fields[state] = {}
            pending.append((state, node, scope))
        return state

    start = register(check.schema, check._resolver)
    while pending:
        state, node, scope = pending.pop()
        for keyword, ref in references(node):
            try:
                target = register(*scope.lookup(ref, keyword))
            except (Unresolvable, SchemaError, RecursionError):
                # An unresolved example is not evidence that any ID is required.
                continue
            if target is not None:
                parents[target].append((state, ()))
        if node.dialect in LEGACY and "$ref" in node:
            continue
        fields[state].update(dict.fromkeys(node.get("required", ())))
        for child in node.get("allOf", ()):
            target = register(child, scope)
            if target is not None:
                parents[target].append((state, ()))
        for op in ("anyOf", "oneOf"):
            choices = [part for part in node.get(op, ()) if part is not False]
            if any(part is True for part in choices):
                continue
            group = tuple(register(part, scope) for part in choices)
            for target in group:
                parents[target].append((state, group))

    # Propagate each proven requirement once per scope. A choice needs proof
    # from every branch, so a recursive alias cannot prove itself mandatory.
    ready = deque((node, name) for node, names in fields.items() for name in names)
    while ready:
        node, name = ready.popleft()
        for parent, group in parents[node]:
            if name not in fields[parent] and all(name in fields[child] for child in group):
                fields[parent][name] = None
                ready.append((parent, name))
    return tuple(fields[start])


def conjunctive_fields(check, budget, max_depth, max_fields):
    """Pair mandatory writer fields with their declaring resource and depth."""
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
    if not any("allOf" in node for node, _, _ in parts):
        return
    for name in sorted(required):
        for node, scope, depth in parts:
            if name in node.get("properties", {}):
                yield name, node["properties"][name], scope.document.resources[scope.base], depth
                break
        else:
            yield name, {}, check.schema, required[name]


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
