"""Find one effective string-array declaration for every observed label group."""
from referencing.exceptions import Unresolvable

if __package__:
    from . import generated
    from .generated_resources import LEGACY, references
    from .persistence import arguments_for
else:
    import generated
    from generated_resources import LEGACY, references
    from persistence import arguments_for


def _rules(check, value, path=frozenset()):
    """Inspect only applicable branches, preserving reference bases and dialects."""
    rule = check.schema
    if not isinstance(rule, dict) or id(rule) in path:
        return
    try:
        if not check.is_valid(value):
            return
    except (Unresolvable, RecursionError):
        return
    path = path | {id(rule)}
    for keyword, ref in references(rule):
        target = check._resolver.lookup(ref, keyword)
        nested = check.evolve(schema=target.contents, _resolver=target.resolver)
        yield from _rules(nested, value, path)
        if rule.dialect in LEGACY:
            return
    yield check
    for name in ("allOf", "anyOf", "oneOf"):
        for branch in rule.get(name, ()):
            yield from _rules(check.evolve(schema=branch), value, path)
    if "if" in rule and "if" in rule.dialect.VALIDATORS:
        branch = "then" if check.evolve(schema=rule["if"]).is_valid(value) else "else"
        if branch in rule:
            yield from _rules(check.evolve(schema=rule[branch]), value, path)


def _evidence(check, group):
    declarations = set()
    for variant in _rules(check, group):
        rule = variant.schema
        items = rule.get("items")
        if isinstance(items, list) or ("prefixItems" in rule and "prefixItems" in rule.dialect.VALIDATORS):
            return set()
        if not isinstance(items, dict):
            continue
        item = variant.evolve(schema=items)
        if all(any(c.schema.get("type") == "string" for c in _rules(item, label)) for label in group):
            declarations.add(id(rule))
    return declarations


def tag_field(writer, examples):
    check = generated.validator(writer["inputSchema"], exact=True)
    for key, rule in check.schema.get("properties", {}).items():
        if key not in ("tags", "labels", "categories") or not isinstance(rule, dict):
            continue
        field = check.evolve(schema=rule)
        common = None
        try:
            for args, group in examples:
                if arguments_for(writer, {**args, key: group}) is None:
                    break
                candidates = _evidence(field, group)
                common = candidates if common is None else common & candidates
                if not common:
                    break
            else:
                if common:
                    return key
        except (Unresolvable, RecursionError):
            continue  # An optional cyclic field cannot rule out a usable alternative.
