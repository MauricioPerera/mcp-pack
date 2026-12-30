"""Infer mandatory fields on one input object without guessing a sample."""
from collections import defaultdict, deque

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

MAX_CROSS_BRANCHES = 128

if __package__:
    from .generated_resources import LEGACY, references
    from .record_variants import _unique
else:
    from generated_resources import LEGACY, references
    from record_variants import _unique


def _condition(rule, scope):
    """Prove object guards made of local references, conjunctions, types and required keys."""
    needed, seen, path = set(), set(), set()
    pending = [(rule, scope)]
    while pending:
        rule, local = pending.pop()
        if rule is None:
            path.remove(local)
            continue
        if rule is False:
            return False, ()
        if rule is True:
            continue
        local = local.at(rule)
        key = id(rule), local.base, local.callers
        if key in path:
            return None, ()
        if key in seen:
            continue
        seen.add(key)
        path.add(key)
        pending.append((None, key))
        try:
            pending.extend(local.lookup(ref, op) for op, ref in references(rule))
        except (Unresolvable, SchemaError, RecursionError):
            return None, ()
        if rule.dialect in LEGACY and "$ref" in rule:
            continue
        active = rule.keys() & rule.dialect.VALIDATORS.keys()
        if active - {"type", "required", "allOf", "$ref", "$dynamicRef", "$recursiveRef"}:
            return None, ()
        kinds = rule.get("type", "object")
        if "object" not in (kinds if isinstance(kinds, list) else [kinds]):
            return False, ()
        needed.update(rule.get("required", ()))
        pending.extend((part, local) for part in rule.get("allOf", ()))
    return (None if needed else True), needed


def mandatory_fields(check):
    """Pass proven keys and pending dependencies down, and only common keys back up."""
    fields, seen, pending = {(): {}}, set(), deque()
    children, parents = defaultdict(list), {}
    guards, triggers = defaultdict(list), defaultdict(list)

    def visit(state, node, scope):
        if isinstance(node, list):
            pending.append((state, node, scope))
        elif isinstance(node, dict):
            scope = scope.at(node)
            key = state, id(node), scope.base, scope.callers
            if key not in seen:
                seen.add(key)
                pending.append((state, node, scope))

    def require(state, names):
        ready = deque((state, name) for name in names)
        while ready:
            target, name = ready.popleft()
            if name in fields[target]:
                continue
            fields[target][name] = None
            ready.extend((child, name) for child in children[target])
            if target and all(name in fields[child] for child in parents[target]):
                ready.append((target[:-1], name))
            for missing, child, scope in triggers.pop((target, name), ()):
                missing.remove(name)
                if not missing:
                    visit(target, child, scope)

    def when(state, keys, child, scope):
        # A later allOf fragment can add a rule to choices already visited.
        targets = [state]
        while targets:
            target = targets.pop()
            missing = set(keys).difference(fields[target])
            if not missing:
                visit(target, child, scope)
                continue
            guards[target].append((keys, child, scope))
            for name in missing:
                triggers[target, name].append((missing, child, scope))
            targets.extend(children[target])

    def choice(state, branches, scope):
        options = [parts for parts in branches if all(part is not False for part in parts)]
        if not options or any(all(part is True for part in parts) for parts in options):
            return
        if len(options) == 1:
            for part in options[0]:
                visit(state, part, scope)
            return
        # If a cross is too large, keep the whole independent group and its common keys.
        if children[state] and len(parents) + len(children[state]) * len(options) <= MAX_CROSS_BRANCHES:
            for child in children[state]:
                choice(child, options, scope)
            return
        keys = [(tuple(map(id, parts)), scope.base, scope.callers) for parts in options]
        if any(key in state for key in keys):
            return
        group = [state + (key,) for key in keys]
        for target, parts in zip(group, options):
            parents[target] = group
            children[state].append(target)
            fields[target] = fields[state].copy()
            for guard in guards[state]:
                when(target, *guard)
            for part in parts:
                visit(target, part, scope)

    visit((), check.schema, check._resolver)
    while pending:
        state, node, scope = pending.popleft()
        if isinstance(node, list):
            require(state, node)
            continue
        for keyword, ref in references(node):
            try:
                visit(state, *scope.lookup(ref, keyword))
            except (Unresolvable, SchemaError, RecursionError):
                continue
        if node.dialect in LEGACY and "$ref" in node:
            continue
        require(state, node.get("required", ()))
        for child in node.get("allOf", ()):
            visit(state, child, scope)
        for op in ("anyOf", "oneOf"):
            choice(state, ((part,) for part in _unique(node.get(op, ()))), scope)
        active = node.dialect.VALIDATORS
        for op in ("dependencies", "dependentRequired", "dependentSchemas"):
            if op in active:
                for key, child in node.get(op, {}).items():
                    when(state, [key], child, scope)
        if "if" in active and "if" in node:
            result, needed = _condition(node["if"], scope)
            yes, no = node.get("then", True), node.get("else", True)
            if result is None:
                # Satisfying the guard itself can trigger inherited dependencies.
                choice(state, [(node["if"], yes), (no,)], scope)
                if needed:
                    when(state, needed, yes, scope)
            else:
                visit(state, yes if result else no, scope)
    return tuple(fields[()])
