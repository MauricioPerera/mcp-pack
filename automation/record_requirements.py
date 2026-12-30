"""Infer mandatory fields on one input object without guessing a sample."""
from collections import defaultdict, deque

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_resources import LEGACY, references
else:
    from generated_resources import LEGACY, references


def _condition(rule):
    """Return a constant outcome or keys sufficient to prove a simple object guard."""
    if isinstance(rule, bool):
        return rule, ()
    active = rule.keys() & rule.dialect.VALIDATORS.keys()
    if active <= {"type", "required"}:
        kinds = rule.get("type", "object")
        if "object" not in (kinds if isinstance(kinds, list) else [kinds]):
            return False, ()
        needed = tuple(rule.get("required", ()))
        return (None if needed else True), needed
    return None, ()


def mandatory_fields(check):
    """Propagate only proven keys, keeping each alternative in its own scope."""
    fields, seen, pending = {}, set(), deque()
    parents, triggers = defaultdict(list), defaultdict(list)

    def visit(state, node, scope):
        if isinstance(node, list):
            require(state, node)
        elif isinstance(node, dict):
            scope = scope.at(node)
            key = id(node), scope.base, scope.callers
            if state is None:
                state = key
                fields.setdefault(state, {})
            if (state, key) not in seen:
                seen.add((state, key))
                pending.append((state, node, scope))
        return state

    def require(state, names):
        # An obligation can activate a dependency on a different allOf fragment.
        ready = deque((state, name) for name in names)
        while ready:
            target, name = ready.popleft()
            if name in fields[target]:
                continue
            fields[target][name] = None
            for parent, group in parents[target]:
                if all(name in fields[child] for child in group):
                    ready.append((parent, name))
            for parent, missing, child, scope in triggers.pop((target, name), ()):
                if name in missing:
                    missing.remove(name)
                    if not missing:
                        pending.append((parent, child, scope))

    def when(state, keys, child, scope):
        missing = set(keys).difference(fields[state], fields[start])
        if not missing:
            visit(state, child, scope)
        for key in missing:
            for source in {start, state}:
                triggers[source, key].append((state, missing, child, scope))

    def choice(state, branches, scope):
        options = [part for part in branches if part is not False]
        if not options or any(part is True for part in options):
            return
        group = tuple(visit(None, part, scope) for part in options)
        for child in group:
            parents[child].append((state, group))
        require(state, [key for key in fields[group[0]] if all(key in fields[c] for c in group)])

    start = visit(None, check.schema, check._resolver)
    while pending:
        state, node, scope = pending.popleft()
        if isinstance(node, list):
            require(state, node)
            continue
        if not isinstance(node, dict):
            continue
        scope = scope.at(node)
        for keyword, ref in references(node):
            try:
                visit(state, *scope.lookup(ref, keyword))
            except (Unresolvable, SchemaError, RecursionError):
                # An unresolved example is not proof of an obligation.
                continue
        if node.dialect in LEGACY and "$ref" in node:
            continue
        require(state, node.get("required", ()))
        for child in node.get("allOf", ()):
            visit(state, child, scope)
        for op in ("anyOf", "oneOf"):
            if op in node:
                choice(state, node[op], scope)
        active = node.dialect.VALIDATORS
        for op in ("dependencies", "dependentRequired", "dependentSchemas"):
            if op in active:
                for key, child in node.get(op, {}).items():
                    when(state, [key], child, scope)
        if "if" in active and "if" in node:
            result, needed = _condition(node["if"])
            yes, no = node.get("then", True), node.get("else", True)
            if result is None:
                choice(state, [yes, no], scope)
                if needed:
                    when(state, needed, yes, scope)
            else:
                visit(state, yes if result else no, scope)
    return tuple(fields[start])
