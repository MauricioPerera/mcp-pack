"""Find external parent identifiers without treating submitted values as records."""
import re

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, schema_numbers
    from .generated_resources import LEGACY, references
    from .record_ids import is_identifier, wraps
    from .tool_schemas import literal
else:
    from generated_numbers import output_validator, schema_numbers
    from generated_resources import LEGACY, references
    from record_ids import is_identifier, wraps
    from tool_schemas import literal


def _distinct(row, sent):
    """A receipt must differ from every ID projection of a submitted item."""
    if isinstance(sent, list):
        return all(_distinct(row, item) for item in sent)
    return (not isinstance(sent, dict) or not row.keys() <= sent.keys()
            or any(literal(v) != literal(sent[k]) for k, v in row.items()))


def _conjuncts(node, scope, seen):
    """Follow constraints on the same row, keeping each property's own scope."""
    if not isinstance(node, dict):
        return
    scope = scope.at(node)
    state = id(node), scope.base, scope.callers
    if state in seen:
        return
    seen.add(state)
    for key, ref in references(node):
        target = scope.lookup(ref, key)
        yield from _conjuncts(target.contents, target.resolver, seen)
        if node.dialect in LEGACY:
            return
    yield node, scope
    for child in node.get("allOf", ()):
        yield from _conjuncts(child, scope, seen)


def _declarations(schema, sent, observed=None):
    """Pair each external declaration with any receipt at that exact path."""
    check = output_validator(schema, exact=True)
    seen = set()

    def fits(value, rule, scope):
        try:
            return next(check.descend(value, rule, resolver=scope.at(rule)), None) is None
        except (Unresolvable, SchemaError, RecursionError):
            return False

    def typed(rule, scope, seen=frozenset()):
        if not isinstance(rule, dict) or id(rule) in seen:
            return False
        scope = scope.at(rule)
        seen = seen | {id(rule)}
        for key, ref in references(rule):
            target = scope.lookup(ref, key)
            result = typed(target.contents, target.resolver, seen)
            if result or rule.dialect in LEGACY:
                return result
        kinds = rule.get("type")
        kinds = kinds if isinstance(kinds, list) else [kinds]
        if kinds and all(k in ("integer", "number", "string") for k in kinds):
            return True
        if any(typed(part, scope, seen) for part in rule.get("allOf", ())):
            return True
        return any(op in rule and all(typed(part, scope, seen) for part in rule[op])
                   for op in ("anyOf", "oneOf"))

    def accepts(value, rules):
        return all(fits(value, rule, local) for rule, local in rules)

    def possible_echo(sample, rules, fields):
        if not isinstance(sample, dict):
            return False
        if accepts(sample, rules):
            return True
        # Required server metadata may be missing from the submitted value.
        # An internal ID is still possible if the shared fields all fit.
        shared = fields.keys() & sample.keys()
        return (any(is_identifier(k) for k in shared)
                and all(accepts(sample[k], fields[k]) for k in shared))

    def external_row(field, value, rules, fields):
        if field is None:
            return True
        if field not in fields:
            return False
        original = sent[field]
        if value is not None:
            return wraps(value, field, original)
        # A permissive inner field may admit both the submitted object and
        # its contents. Defer the decision until we see the first reply.
        samples = original if isinstance(original, list) else [original]
        return (accepts(original, fields[field])
                and not any(possible_echo(v, rules, fields) for v in samples))

    def visit(rules, value, field=None):
        active = set()
        parts = [part for node, scope in rules for part in _conjuncts(node, scope, active)]
        state = frozenset(active), field, id(value)
        if not parts or state in seen or any(node is False for node, _ in rules):
            return
        seen.add(state)
        # Conjuncts can declare the same property at several levels. Carry
        # all those constraints together when descending to the next row.
        fields, items = {}, []
        for part, local in parts:
            for name, child in part.get("properties", {}).items():
                fields.setdefault(name, []).append((child, local))
            if isinstance(part.get("items"), (dict, bool)):
                items.append((part["items"], local))
        if external_row(field, value, rules, fields):
            yield fields.keys(), value
            for name, children in fields.items():
                if name != field:
                    nested = value.get(name) if isinstance(value, dict) else None
                    yield from visit(children, nested, name if name in sent else None)
        elif fields and all(is_identifier(k) and any(typed(*r) for r in children)
                            for k, children in fields.items()):
            # An open declaration can also describe an ID-only receipt.
            original = sent[field]
            if isinstance(value, dict) and value and value.keys() <= fields.keys():
                if _distinct(value, original) and accepts(value, rules):
                    yield fields.keys(), value
            elif value is None:
                samples = original if isinstance(original, list) else [original]
                if not any(accepts(v, rules) for v in samples):
                    yield fields.keys(), None
        for part, local in parts:
            for op in ("oneOf", "anyOf"):
                for child in part.get(op, ()):
                    if value is None or fits(value, child, local):
                        yield from visit([(child, local)], value, field)
        if items:
            for item in value if isinstance(value, list) else [None]:
                yield from visit(items, item, field)

    yield from visit([(check.schema, check._resolver)], observed)


def output_fields(schema, sent, observed=None):
    for props, row in _declarations(schema, sent, observed):
        if observed is None:
            yield from props
        elif isinstance(row, dict):
            yield from (name for name in props if name in row)


def receipt_rows(writer, sent, data, identifiers):
    """Prefer declared rows. Without a schema only cross a boundary for a distinct ID receipt."""
    if writer is None or "outputSchema" not in writer:
        if isinstance(data, dict):
            for name in sent.keys() & data.keys():
                value = data[name]
                for row in value if isinstance(value, list) else [value]:
                    if isinstance(row, dict) and row and row.keys() <= identifiers and _distinct(row, sent[name]):
                        yield row
        return
    seen = set()
    for props, row in _declarations(writer["outputSchema"], sent, data):
        if isinstance(row, dict) and id(row) not in seen and identifiers.intersection(props, row):
            seen.add(id(row))
            yield row


def parent_field(writer, sent, *, observed=None):
    if "outputSchema" not in writer:
        return None
    outputs = None
    for key in writer["inputSchema"].get("properties", {}):
        match = re.fullmatch(r"(parent|previous|predecessor)_?(.*id)", key, re.I)
        if match:
            if outputs is None:
                outputs = list(output_fields(writer["outputSchema"], schema_numbers(sent), observed))
            for candidate in (match[2].lower(), "id"):
                for out in outputs:
                    if out.lower() == candidate:
                        return key, out
