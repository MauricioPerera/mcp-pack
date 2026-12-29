"""Find external parent identifiers without treating submitted values as records."""
import re

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, schema_numbers
    from .generated_resources import LEGACY, references
else:
    from generated_numbers import output_validator, schema_numbers
    from generated_resources import LEGACY, references


def output_fields(schema, sent):
    """A same-named envelope must have a slot for the entire submitted value."""
    check = output_validator(schema, exact=True)
    seen = set()

    def fits(value, rule, scope):
        try:
            return next(check.descend(value, rule, resolver=scope.at(rule)), None) is None
        except (Unresolvable, SchemaError, RecursionError):
            return False

    def visit(node, scope, field=None):
        if not isinstance(node, dict):
            return
        scope = scope.at(node)
        state = id(node), scope.base, scope.callers, field
        if state in seen:
            return
        seen.add(state)
        for key, ref in references(node):
            target = scope.lookup(ref, key)
            yield from visit(target.contents, target.resolver, field)
            if node.dialect in LEGACY:
                return
        props = node.get("properties", {})
        if field is None or field in props and fits(sent[field], props[field], scope):
            yield from props
            for name, child in props.items():
                if name != field:
                    yield from visit(child, scope, name if name in sent else None)
        for op in ("allOf", "oneOf", "anyOf"):
            for child in node.get(op, ()):
                yield from visit(child, scope, field)
        yield from visit(node.get("items"), scope, field)

    yield from visit(check.schema, check._resolver)


def parent_field(writer, sent):
    if "outputSchema" not in writer:
        return None
    outputs = None
    for key in writer["inputSchema"].get("properties", {}):
        match = re.fullmatch(r"(parent|previous|predecessor)_?(.*id)", key, re.I)
        if match:
            if outputs is None:
                outputs = list(output_fields(writer["outputSchema"], schema_numbers(sent)))
            for candidate in (match[2].lower(), "id"):
                for out in outputs:
                    if out.lower() == candidate:
                        return key, out
