"""Find external parent identifiers without treating submitted values as records."""
import re

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_numbers import output_validator, schema_numbers, validator
    from .generated_resources import LEGACY, references
    from .record_ids import distinct_receipt, is_identifier, retains, rows, wraps
    from .record_variants import VariantLimit, allows, object_fields, positions, variants
else:
    from generated_numbers import output_validator, schema_numbers, validator
    from generated_resources import LEGACY, references
    from record_ids import distinct_receipt, is_identifier, retains, rows, wraps
    from record_variants import VariantLimit, allows, object_fields, positions, variants


def _matcher(check):
    def fits(value, rule, scope):
        try:
            return next(check.descend(value, rule, resolver=scope.at(rule)), None) is None
        except (Unresolvable, SchemaError, RecursionError):
            return False
    return fits


def _input_fields(schema, sent):
    """Read only declarations on the submitted object, in the active scope."""
    if not schema.keys() & {"$ref", "$dynamicRef", "$recursiveRef", "allOf", "anyOf", "oneOf",
                            "if", "dependencies", "dependentSchemas"}:
        yield from schema.get("properties", {})
        return
    check = validator(schema, exact=True)
    rules = [(check.schema, check._resolver)]
    for parts, _ in variants(rules, sent, _matcher(check), sent, iter(range(512))):
        for node, _ in parts:
            yield from node.get("properties", {})


def _declarations(schema, sent, observed=None):
    """Pair each external declaration with any receipt at that exact path."""
    check = output_validator(schema, exact=True)
    fits = _matcher(check)
    seen = set()
    budget = iter(range(512))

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

    def declarations(parts, rules, value, field):
        fields, required = object_fields(parts, value, check)
        if external_row(field, value, rules, fields):
            yield fields.keys(), value
            for name, children in fields.items():
                if name != field and (value is None or name in value):
                    nested = value[name] if value is not None else None
                    yield from visit(children, nested, name if name in sent else None)
            return
        # Defer a receipt requiring metadata until the first reply proves
        # that it is distinct from the submitted value and selects a branch.
        ids = {key for key, children in fields.items()
               if is_identifier(key) and any(typed(*rule) for rule in children)}
        if not ids or (value is None and not required <= ids):
            return
        original = sent[field]
        if value is None:
            samples = original if isinstance(original, list) else [original]
            if not any(accepts(v, rules) for v in samples):
                yield ids, None
        elif (field not in value and ids.intersection(value)
              and distinct_receipt(value, original) and accepts(value, rules)):
            extra = value.keys() - fields.keys()
            if any(map(is_identifier, extra)):
                raise ValueError("Ambiguous receipt identity")
            # Permitted server metadata can accompany a typed ID. Fields
            # from an input object or list element may instead be an echo.
            samples = original if isinstance(original, list) else [original]
            if any(isinstance(v, dict) and (value.keys() - ids).intersection(v) for v in samples):
                return
            yield ids, value

    def visit(rules, value, field=None):
        if observed is not None and value is None:
            return
        sample = sent[field] if field is not None else sent
        for parts, active in variants(rules, value, fits, sample, budget):
            state = active, field, id(value)
            if state in seen:
                continue
            seen.add(state)
            if allows(parts, "object") and (value is None or isinstance(value, dict)):
                yield from declarations(parts, rules, value, field)
            for children, item in positions(parts, value, check):
                yield from visit(children, item, field)

    yield from visit([(check.schema, check._resolver)], observed)


def output_fields(schema, sent, observed=None):
    for props, row in _declarations(schema, sent, observed):
        if observed is None:
            yield from props
        elif isinstance(row, dict):
            yield from (name for name in props if name in row)


def row_collections(data, sent):
    """An input name can also hold a group of complete submitted records."""
    return {k for k in sent.keys() & data.keys()
            if isinstance(data[k], list) and any(retains(row, sent) for row in data[k])}


def marked_receipt(item, sent, identifiers, available, owner):
    """Only the marker owner supplies IDs. Its declared ancestors can contradict them."""
    source = owner or {}
    separate = set()
    if identifiers.isdisjoint(source):
        separate = {id(row) for row in available if not identifiers.isdisjoint(row)}
    data, writer = item.created, item.plan[0][0]
    confirmations = [data] if isinstance(data, dict) else []
    if owner and writer and "outputSchema" in writer and (owner is not data or separate):
        for props, row in _declarations(writer["outputSchema"], sent, data):
            if not isinstance(row, dict):
                continue
            branch = next((k for k, v in row.items() if any(child is owner for child in rows(v))), None)
            # Declared sibling branches are independent, unlike another
            # element in the same collection or the owner's own parent.
            if separate and (row is owner or branch in props):
                for key in props & row.keys():
                    if key != branch and key not in sent:
                        separate.difference_update(id(child) for child in rows(row[key]))
            shared = identifiers.intersection(props, row, owner)
            if shared and row is not data and branch is not None:
                confirmations.append({k: row[k] for k in shared})
    if separate:
        raise ValueError("Write identity separate from marker")
    return source, confirmations


def receipt_rows(writer, sent, data, identifiers):
    """Prefer declared rows. Without a schema only cross a boundary for a distinct ID receipt."""
    if writer is None or "outputSchema" not in writer:
        if isinstance(data, dict):
            for name in sent.keys() & data.keys():
                value = data[name]
                for row in value if isinstance(value, list) else [value]:
                    if (isinstance(row, dict) and row and row.keys() <= identifiers
                            and distinct_receipt(row, sent[name])):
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
    sent = schema_numbers(sent)
    try:
        keys = dict.fromkeys(_input_fields(writer["inputSchema"], sent))
        outputs = None
        for key in keys:
            match = re.fullmatch(r"(parent|previous|predecessor)_?(.*id)", key, re.I)
            if not match:
                continue
            if outputs is None:
                outputs = list(output_fields(writer["outputSchema"], sent, observed))
            for candidate in (match[2].lower(), "id"):
                for out in outputs:
                    if out.lower() == candidate:
                        return key, out
    except VariantLimit:
        # Never bind an ID from a partially examined set of variants.
        if observed is not None:
            raise
        return None
