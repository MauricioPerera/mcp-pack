"""Conjunctive declarations at a single instance path, grouped by alternative."""
import re

if __package__:
    from .generated_evaluated import _locations, _matches
    from .generated_resources import LEGACY, references
else:
    from generated_evaluated import _locations, _matches
    from generated_resources import LEGACY, references


class VariantLimit(ValueError):
    """The remaining alternatives cannot be exhausted within the probe budget."""


def _unique(siblings):
    """Only deduplicate siblings in one scope, distinguishing True from 1."""
    seen = set()
    for child in siblings:
        state = getattr(child, "base", None), getattr(child, "dialect", None), repr(child)
        if state not in seen:
            seen.add(state)
            yield child


def _selected(node, scope, value, fits):
    """Only the actual arguments or receipt can select conditional declarations."""
    if value is None:
        return
    active = node.dialect.VALIDATORS
    if "if" in active and "if" in node:
        arm = "then" if fits(value, node["if"], scope) else "else"
        if arm in node:
            yield node[arm]
    if isinstance(value, dict):
        for keyword in ("dependencies", "dependentSchemas"):
            if keyword in active:
                for name, rule in node.get(keyword, {}).items():
                    if name in value and not isinstance(rule, list):
                        yield rule


def variants(rules, value, fits, sample, budget):
    """Fork only at a choice, keeping the common work and each rule's scope."""
    pending = [(list(rules), [], set())]
    echo = None
    while pending:
        work, parts, seen = pending.pop()
        while work:
            node, scope = work.pop()
            if node is False:
                break
            if node is True:
                continue
            if isinstance(node, list):
                # A branch may echo the original submission. Only its shared
                # declarations are known until the actual reply selects a path.
                if echo is None:
                    echo = (value is None and isinstance(sample, (dict, list))
                            and all(fits(sample, rule, local) for rule, local in rules))
                if echo:
                    continue
                options = []
                for child in _unique(node):
                    if child is False or value is not None and not fits(value, child, scope):
                        continue
                    if options and next(budget, None) is None:
                        raise VariantLimit("Too many record alternatives to prove identity")
                    options.append(child)
                for child in reversed(options):
                    pending.append((work + [(child, scope)], parts.copy(), seen.copy()))
                break
            scope = scope.at(node)
            state = id(node), scope.base, scope.callers
            if state in seen:
                continue
            seen.add(state)
            for key, ref in references(node):
                work.append(scope.lookup(ref, key))
            if node.dialect in LEGACY and "$ref" in node:
                continue
            parts.append((node, scope))
            work.extend((child, scope) for child in _selected(node, scope, value, fits))
            work.extend((node[op], scope) for op in ("oneOf", "anyOf") if op in node)
            work.extend((child, scope) for child in _unique(node.get("allOf", ())))
        else:
            if parts:
                yield parts, frozenset(seen)


def allows(parts, kind):
    """Properties and array positions have no effect on other instance types."""
    for part, _ in parts:
        types = part.get("type", kind)
        if kind not in (types if isinstance(types, list) else [types]):
            return False
    return True


def _remaining(parts, value, check, keyword):
    """Reuse validation's annotation scopes, including adjacent successful branches."""
    if value is None:
        return
    for node, scope in parts:
        if keyword in node.dialect.VALIDATORS and isinstance(node.get(keyword), dict):
            covered = set(_locations(check, scope, node, value, keyword))
            yield covered, (node[keyword], scope)


def object_fields(parts, value, check):
    """Only sibling properties and patterns exclude a name from additionalProperties."""
    fields, required = {}, set()
    for node, scope in parts:
        required.update(node.get("required", ()))
        properties = node.get("properties", {})
        for name, child in properties.items():
            fields.setdefault(name, []).append((child, scope))
        for name in value or ():
            matches = [child for pattern, child in node.get("patternProperties", {}).items()
                       if re.search(pattern, name)]
            if not matches and name not in properties and isinstance(node.get("additionalProperties"), dict):
                matches.append(node["additionalProperties"])
            for child in matches:
                fields.setdefault(name, []).append((child, scope))
    for covered, rule in _remaining(parts, value, check, "unevaluatedProperties"):
        for name in value:
            if name not in covered:
                fields.setdefault(name, []).append(rule)
    if value is not None:
        for name in value:
            if name in required:
                fields.setdefault(name, [])
    return fields, required


def positions(parts, value, check):
    """Pair rules at each index, using just one representative tail before a reply."""
    if not allows(parts, "array") or (value is not None and not isinstance(value, list)):
        return
    arrays = []
    for node, scope in parts:
        items = node.get("items", True)
        if isinstance(items, list):
            prefix, tail = items, node.get("additionalItems", True)
        else:
            prefix = node.get("prefixItems", ()) if "prefixItems" in node.dialect.VALIDATORS else ()
            tail = items
        if prefix or tail is not True:
            arrays.append((prefix, tail, scope))
    remaining = list(_remaining(parts, value, check, "unevaluatedItems"))
    matching = [(node["contains"], scope) for node, scope in parts if value is not None
                and "contains" in node.dialect.VALIDATORS and isinstance(node.get("contains"), dict)]
    if not arrays and not remaining and not matching:
        return
    count = len(value) if value is not None else 1 + max(len(prefix) for prefix, _, _ in arrays)
    for index in range(count):
        if any(index >= part["maxItems"] for part, _ in parts if "maxItems" in part):
            return
        rules = [rule for covered, rule in remaining if index not in covered]
        rules.extend((rule, scope) for rule, scope in matching if _matches(check, scope, rule, value[index]))
        for prefix, tail, scope in arrays:
            rule = prefix[index] if index < len(prefix) else tail
            if rule is False:
                return
            if rule is not True:
                rules.append((rule, scope))
        if rules:
            yield rules, value[index] if value is not None else None
