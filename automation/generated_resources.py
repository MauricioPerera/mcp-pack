"""Resource boundaries and offline reference checks for the generated verifier."""
from copy import deepcopy
import re
from urllib.parse import unquote, urljoin

from jsonschema import Draft4Validator, Draft6Validator, Draft7Validator, SchemaError
from jsonschema.validators import validator_for
from referencing import Registry
from referencing.exceptions import Unresolvable
from referencing.jsonschema import specification_with


LEGACY = (Draft4Validator, Draft6Validator, Draft7Validator)


class SchemaObject(dict):
    """Private copy of a JSON object. Only schema positions receive a dialect."""
    dialect = None


def dialect_of(schema, default):
    if isinstance(schema, SchemaObject) and schema.dialect is not None:
        return schema.dialect
    if isinstance(schema, dict) and not isinstance(schema.get("$schema", ""), str):
        raise SchemaError("Invalid schema dialect")
    return validator_for(schema, default=default)


def _spec(cls):
    return specification_with(cls.META_SCHEMA["$schema"])


def _children(schema, cls):
    """Visit only schema positions defined by this dialect, never literal data."""
    if not isinstance(schema, dict):
        return
    if cls in LEGACY and isinstance(schema.get("dependencies"), dict):
        # Draft 4–7 dependencies can mix string arrays and subschemas in any order.
        schema = dict(schema, dependencies={k: v for k, v in schema["dependencies"].items()
                                            if isinstance(v, dict)})
    try:
        for child in _spec(cls).subresources_of(schema):
            if isinstance(child, dict):
                yield child
    except (AttributeError, TypeError) as exc:
        raise SchemaError("Malformed schema container") from exc


def validate_resources(schema, cls, validate_view):
    """Validate one resource at a time and index local IDs in their own scopes."""
    pending = [(schema, cls, "")]
    registry = Registry()
    while pending:
        root, dialect, base = pending.pop()
        if isinstance(root, SchemaObject):
            root.dialect = dialect
        boundaries, children = {}, []
        nodes = [root]
        while nodes:
            for child in _children(nodes.pop(), dialect):
                # A pointer may enter a subschema without an ID of its own.
                child.dialect = dialect_of(child, dialect)
                identifier = "id" if child.dialect is Draft4Validator else "$id"
                if "$schema" in child or identifier in child:
                    children.append(child)
                    boundaries[id(child)] = {}
                else:
                    nodes.append(child)
        # A placeholder keeps the parent's constraints on the container intact.
        validate_view(dialect, deepcopy(root, boundaries) if boundaries else root)
        resource = _spec(dialect).create_resource(root)
        if resource.id():
            base = urljoin(base, resource.id())
            registry = registry.with_resource(base, resource)
        pending.extend((child, child.dialect, base) for child in children)
    return registry


def local_schema(root, ref, *, with_root=False):
    """Follow a JSON Pointer, optionally retaining the resource for the next lookup."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ValueError("unsupported reference")
    target = root
    for part in unquote(ref[2:], errors="strict").split("/"):
        if re.search(r"~(?![01])", part):
            raise ValueError("invalid JSON Pointer escape")
        key = part.replace("~1", "/").replace("~0", "~")
        if isinstance(target, list):
            if len(key) > len(str(len(target))) or not re.fullmatch(r"0|[1-9][0-9]*", key):
                raise ValueError("invalid JSON Pointer index")
            index = int(key)
            if index >= len(target):
                raise ValueError("JSON Pointer index out of range")
            target = target[index]
        elif isinstance(target, dict):
            target = target[key]
        else:
            raise ValueError("reference traverses a scalar")
        # A pointer can cross an identified resource without sampling its root.
        if (with_root and isinstance(target, SchemaObject) and target.dialect is not None
                and target.dialect.ID_OF(target)):
            root = target
    if not isinstance(target, (dict, bool)):
        raise ValueError("reference does not name a schema")
    return (target, root) if with_root else target


def _resolve(resolver, ref):
    # referencing accepts int("-1") and int("01") as array indices. Check
    # the fragment against its own document with the sampler's strict rules.
    try:
        base, _, fragment = ref.partition("#")
        if fragment.startswith("/"):
            local_schema(resolver.lookup(base or "#").contents, "#" + fragment)
        return resolver.lookup(ref)
    except (Unresolvable, LookupError, ValueError, TypeError, AttributeError) as exc:
        raise SchemaError(f"Unresolvable output $ref: {ref!r}") from exc


def check_references(check, dialect):
    """Resolve static output references without invoking a tool or fetching URLs."""
    pending = [(check.schema, dialect, check._resolver)]
    seen, aliases, extra = set(), {}, []
    while pending:
        node, cls, resolver = pending.pop()
        if not isinstance(node, dict) or id(node) in seen:
            continue
        seen.add(id(node))
        if "$ref" in node:
            ref = node["$ref"]
            resolved = _resolve(resolver, ref)
            target = resolved.contents
            if not isinstance(target, (dict, bool)):
                raise SchemaError(f"Output $ref does not name a schema: {ref!r}")
            target_cls = dialect_of(target, cls)
            # A pointer can explicitly name a schema in an opaque extension.
            if isinstance(target, SchemaObject) and target.dialect is None:
                target.dialect = target_cls
                extra.append(target)
            aliases[id(node)] = id(target)
            pending.append((target, target_cls, resolved.resolver))
            if cls in LEGACY:
                continue  # Draft 4–7 ignore sibling keywords on a reference.
        for child in _children(node, cls):
            target = dialect_of(child, cls)
            scope = resolver.in_subresource(_spec(target).create_resource(child))
            pending.append((child, target, scope))

    # Only direct reference chains can loop without descending into data here.
    # A child property referring back to its parent is a valid recursive schema.
    for start in tuple(aliases):
        path = set()
        while start in aliases:
            path.add(start)
            start = aliases.pop(start)
            if start in path:
                raise SchemaError("Circular chain of output $ref values")
    return extra
