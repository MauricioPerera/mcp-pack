"""Infer mandatory fields on one input object without guessing a sample."""
if __package__:
    from .generated_resources import LEGACY, references
    from .record_presence import Presence, UNRESOLVED, WorkLimit
else:
    from generated_resources import LEGACY, references
    from record_presence import Presence, UNRESOLVED, WorkLimit

MAX_CROSS_BRANCHES = 128


def _options(op, node, scope, depth, proof, present):
    """An exclusive choice rules out every sibling, even after adding keys."""
    if op == "if":
        guard = node["if"], scope, depth
        test = proof.condition(node["if"], scope, present)
        if test is not None and not test.additions:
            arm = "then" if test.matches else "else"
            yield [(node.get(arm, True), scope, depth)], ()
        else:
            # Start with the branch compatible with the current keys. An
            # unresolved value guard can still have an unconstrained else.
            yes = [guard, (node.get("then", True), scope, depth)], ()
            no = [(node.get("else", True), scope, depth)], (guard,)
            yield from ((yes, no) if test is not None and test.matches else (no, yes))
        return
    if len(node[op]) > proof.budget[0]:
        raise WorkLimit
    tasks = [(part, scope, depth) for part in node[op]]
    for index, branch in enumerate(tasks):
        others = tasks[:index] + tasks[index + 1:] if op == "oneOf" else []
        yield [branch], tuple(others)


def _paths(fields, excluded, choices, proof):
    present = frozenset(fields)
    for rule, scope, depth in excluded:
        test = proof.condition(rule, scope, present)
        if test is not None and test.matches:
            # This path is impossible unless adding another key can turn
            # the excluded predicate off. An empty iterator rules it out.
            return (([([name], scope, depth + level)], ()) for name, level in test.additions.items())
    if choices:
        # An explicit choice can trigger dependencies that settle several guards.
        # Resolve it before spending the shared budget on hypothetical arms.
        index = next((i for i, item in enumerate(choices) if item[0] != "if"), -1)
        return _options(*choices.pop(index), proof, present)


def mandatory_fields(check, *, proof=None, depths=None):
    """Intersect complete feasible branches. A partial product proves no new key."""
    if proof is None:
        proof = Presence([MAX_CROSS_BRANCHES])
    parents, seen = {}, set()
    direct = {}

    def explore(state, work, fields, dependencies, excluded, choices):
        def require(names, depth):
            for name in names:
                if name not in fields:
                    work.extend(dependencies.pop(name, ()))
                fields[name] = min(depth, fields.get(name, depth))

        # Finish all unconditional declarations before forking, independent of
        # the order in which siblings contribute dependencies and alternatives.
        while work:
            proof.spend()
            node, scope, depth = work.pop()
            if node is False:
                return None
            if node is True:
                continue
            if isinstance(node, list):
                require(node, depth)
                continue
            scope = scope.at(node)
            key = id(node), scope
            ancestor = state
            while ancestor in parents and (ancestor, key) not in seen:
                ancestor = parents[ancestor]
            if (ancestor, key) in seen:
                continue
            seen.add((state, key))
            level = depth + 1
            for keyword, ref in references(node):
                try:
                    work.append((*proof.resolve(scope, keyword, ref), level))
                except UNRESOLVED:
                    continue
            if node.dialect in LEGACY and "$ref" in node:
                continue
            kinds = node.get("type", "object")
            if "object" not in (kinds if isinstance(kinds, list) else [kinds]):
                return None
            if "not" in node:
                excluded += ((node["not"], scope, level),)
            require(node.get("required", ()), level)
            children = node.get("allOf", ())
            if len(children) > proof.budget[0]:
                raise WorkLimit
            work.extend((child, scope, level) for child in reversed(children))
            active = node.dialect.VALIDATORS
            for op in ("dependencies", "dependentRequired", "dependentSchemas"):
                if op in active:
                    for name, child in node.get(op, {}).items():
                        proof.spend()
                        task = child, scope, level
                        if name in fields:
                            work.append(task)
                        else:
                            dependencies[name] = (*dependencies.get(name, ()), task)
            for op in ("anyOf", "oneOf", "if"):
                if op in node and op in active:
                    choices.append((op, node, scope, level))

        paths = _paths(fields, excluded, choices, proof)
        if paths is None:
            return fields
        common = None
        for tasks, forbidden in paths:
            if len(parents) >= MAX_CROSS_BRANCHES:
                raise WorkLimit
            child = len(parents) + 1
            parents[child] = state
            result = explore(child, tasks, fields.copy(), dependencies.copy(),
                             excluded + forbidden, choices.copy())
            if result is None:
                continue
            if common is None:
                common = result
            else:
                # A later selection can refine the depth of a shared field.
                common = {k: max(d, result[k]) for k, d in common.items() if k in result}
            # Every sibling inherits fields. Once no new key is common,
            # further alternatives cannot prove another obligation.
            if common.keys() == fields.keys():
                return fields
        return common

    try:
        found = explore(0, [(check.schema, check._resolver, 0)], direct, {}, (), [])
    except WorkLimit:
        proof.budget[0] = 0
        found = direct
    if depths is not None:
        depths.update(found or {})
    # The public order must not depend on which sibling was expanded first.
    return tuple(sorted(found or ()))
