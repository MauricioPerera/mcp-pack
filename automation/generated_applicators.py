"""Detect inevitable reference cycles on one instance before the first write."""
from jsonschema import SchemaError

if __package__:
    from .generated_resources import LEGACY, references
else:
    from generated_resources import LEGACY, references


# The result of a guard can be constant, data-dependent, or non-terminating.
UNKNOWN, CYCLE = object(), object()
OBJECT = {"required", "properties", "patternProperties", "additionalProperties", "propertyNames",
          "minProperties", "maxProperties", "dependencies", "dependentSchemas", "dependentRequired",
          "unevaluatedProperties"}
ARRAY = {"items", "prefixItems", "minItems", "maxItems", "uniqueItems", "contains", "additionalItems",
         "unevaluatedItems"}
SCALAR = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
          "minLength", "maxLength", "pattern", "format"}


def _assertions(node, kind):
    """Only infer a constant where all applicable assertions are understood."""
    if "type" in node:
        types = node["type"]
        if kind is None:
            return UNKNOWN
        if kind not in ([types] if isinstance(types, str) else types):
            return False
    for key, value in node.items():
        if key not in node.dialect.VALIDATORS:
            continue
        if key in ("const", "enum"):
            return UNKNOWN
        if key in OBJECT and kind in (None, "object"):
            if key in ("required", "dependentRequired", "dependencies", "minProperties") and not value:
                continue
            if key in ("properties", "patternProperties", "dependentSchemas") and all(
                    rule is True or rule == {} for rule in value.values()):
                continue
            if key in ("additionalProperties", "unevaluatedProperties", "propertyNames") and value is True:
                continue
            return UNKNOWN
        if key in ARRAY and kind in (None, "array"):
            if key in ("minItems", "uniqueItems") and not value:
                continue
            return UNKNOWN
        if key in SCALAR and kind not in ("object", "array"):
            return UNKNOWN
    return True


def _conjunction(results):
    if CYCLE in results:
        return CYCLE
    if False in results:
        return False
    return UNKNOWN if UNKNOWN in results else True


def _alternatives(op, branches, evaluate, collect):
    results = []
    for branch in branches:
        result = evaluate(branch)
        if result is CYCLE:
            # A preceding data-dependent match can short-circuit anyOf.
            if op == "anyOf" and not collect and UNKNOWN in results:
                return UNKNOWN
            return CYCLE
        results.append(result)
        if op == "anyOf" and result is True and not collect:
            return True
        if op == "allOf" and result is False and not collect:
            return False
    if op == "allOf":
        return _conjunction(results)
    if op == "anyOf":
        if True in results:
            return True
        return UNKNOWN if UNKNOWN in results else False
    if results.count(True) > 1:
        return False
    return UNKNOWN if UNKNOWN in results else results.count(True) == 1


def _descendants(node, kind):
    """A property or item starts a fresh cycle check on a different value."""
    for key in ("properties", "patternProperties", "items", "prefixItems", "additionalItems",
                "additionalProperties", "propertyNames", "contains", "unevaluatedProperties", "unevaluatedItems"):
        if key not in node or key not in node.dialect.VALIDATORS:
            continue
        if kind is not None and kind != ("object" if key in OBJECT else "array"):
            continue
        if key == "additionalItems" and not isinstance(node.get("items"), list):
            continue
        value = node[key]
        if key in ("properties", "patternProperties"):
            yield from value.values()
        elif isinstance(value, list):
            yield from value
        else:
            yield value


def check_cycles(schema, resolver):
    # The MCP structuredContent root is always an object. Data descent resets
    # the active path but keeps the caller's dynamic anchors.
    pending = [(schema, resolver, "object")]
    active, memo = set(), {}

    def visit(node, scope, kind, collect=False):
        if isinstance(node, bool):
            return node
        scope = scope.at(node)
        # Unevaluated keywords gather annotations even after an anyOf match.
        for keyword, applies in (("unevaluatedProperties", "object"), ("unevaluatedItems", "array")):
            if keyword in node and keyword in node.dialect.VALIDATORS and kind in (None, applies):
                collect = True
        state = (id(node), scope.callers, kind, collect)
        if state in active:
            return CYCLE
        if state in memo:
            return memo[state]
        active.add(state)
        result = evaluate(node, scope, kind, collect)
        active.remove(state)
        memo[state] = result
        return result

    def evaluate(node, scope, kind, collect):
        def same(branch):
            return visit(branch, scope, kind, collect)

        results = []
        for keyword, ref in references(node):
            target, nested = scope.lookup(ref, keyword)
            result = visit(target, nested, kind, collect)
            if node.dialect in LEGACY or result is CYCLE:
                return result
            results.append(result)
        for child in _descendants(node, kind):
            # Only a new data location may constrain its own kind. A guard's
            # type test must not become an assumption about the tested value.
            declared = child.get("type") if isinstance(child, dict) else None
            pending.append((child, scope, declared if isinstance(declared, str) else None))
        if kind in (None, "object"):
            for key in ("dependentSchemas", "dependencies"):
                if key in node.dialect.VALIDATORS:
                    for branch in node.get(key, {}).values():
                        if isinstance(branch, dict) and same(branch) is CYCLE:
                            return CYCLE
        for key in ("allOf", "anyOf", "oneOf"):
            if key in node:
                results.append(_alternatives(key, node[key], same, collect))
        if "not" in node:
            negative = same(node["not"])
            results.append(not negative if isinstance(negative, bool) else negative)
        if "if" in node and "if" in node.dialect.VALIDATORS:
            condition = same(node["if"])
            if condition is CYCLE:
                return CYCLE
            if condition is UNKNOWN:
                yes, no = same(node.get("then", True)), same(node.get("else", True))
                results.append(yes if yes is no else UNKNOWN)
            else:
                results.append(same(node.get("then" if condition else "else", True)))
        results.append(_assertions(node, kind))
        return _conjunction(results)

    while pending:
        if visit(*pending.pop()) is CYCLE:
            raise SchemaError("Circular output reference on the same instance")
