"""Index local resources and check each schema in its declared dialect."""
from copy import deepcopy
import re
from urllib.parse import unquote, urljoin

from jsonschema import Draft4Validator, Draft6Validator, Draft7Validator, SchemaError
from jsonschema.validators import validator_for
from referencing.jsonschema import specification_with


LEGACY = (Draft4Validator, Draft6Validator, Draft7Validator)


class SchemaObject(dict):
    """Private copy of a JSON object. Only schema positions receive a scope."""
    dialect = None
    base = None


def dialect_of(schema, default):
    if isinstance(schema, SchemaObject) and schema.dialect is not None:
        return schema.dialect
    if isinstance(schema, dict) and not isinstance(schema.get("$schema", ""), str):
        raise SchemaError("Invalid schema dialect")
    return validator_for(schema, default=default)


def _spec(cls):
    return specification_with(cls.META_SCHEMA["$schema"])


def children(schema, cls):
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


def references(node, *, validate=True):
    for key in ("$ref", "$dynamicRef", "$recursiveRef"):
        if key in node and key in node.dialect.VALIDATORS:
            yield key, _uri(node[key]) if validate else node[key]


def _uri(value):
    if not isinstance(value, str) or re.search(r"%(?![0-9a-fA-F]{2})", value):
        raise SchemaError(f"Invalid URI reference: {value!r}")
    return value


class Document:
    """An index of one schema document. Resource names are never fetched."""

    def __init__(self, validate_view):
        self.validate_view = validate_view
        self.nodes = []
        self.resources = {}
        self.anchors = {}
        self.dynamic = False
        self.duplicate = None

    def _register(self, index, key, node):
        if index.setdefault(key, node) is not node:
            self.duplicate = key

    def check_unique(self):
        if self.duplicate is not None:
            raise SchemaError(f"Ambiguous schema identifier: {self.duplicate!r}")

    def reindex(self, schema, cls, explicit):
        """An explicit ancestor can change the scope of an earlier target."""
        for node in self.nodes:
            node.dialect = node.base = None
        self.nodes.clear()
        self.resources.clear()
        self.anchors.clear()
        self.dynamic = False
        self.duplicate = None
        self.add(schema, cls, "/")
        pending = [(schema, schema)]
        while pending:
            node, owner = pending.pop()
            if isinstance(node, SchemaObject):
                if node.dialect is None and id(node) in explicit:
                    self.add(node, dialect_of(node, owner.dialect), owner.base)
                if node.dialect is not None:
                    owner = node
                pending.extend((child, owner) for child in node.values())
            elif isinstance(node, list):
                pending.extend((child, owner) for child in node)

    def add(self, schema, cls, base):
        pending = [(schema, cls, base, True)]
        while pending:
            root, dialect, inherited, active = pending.pop()
            if isinstance(root, bool):
                self.validate_view(dialect, root)
                continue
            boundaries, nested, nodes = {}, [], [(root, active)]
            # Split at resource and dialect boundaries, retaining the parent's
            # constraints on the container holding each nested schema.
            for node, enabled in nodes:
                # Legacy reference siblings can declare destinations, but
                # their own references run only when explicitly targeted.
                follow = enabled and not (dialect in LEGACY and "$ref" in node)
                for child in children(node, dialect):
                    target = dialect_of(child, dialect)
                    identifier = "id" if target is Draft4Validator else "$id"
                    if "$schema" in child or identifier in child:
                        nested.append((child, target, follow))
                        boundaries[id(child)] = {}
                    else:
                        nodes.append((child, follow))
            self.validate_view(dialect, deepcopy(root, boundaries) if boundaries else root)
            spec = _spec(dialect)
            raw_id = "id" if dialect is Draft4Validator else "$id"
            if raw_id in root and not (dialect in LEGACY and "$ref" in root):
                _uri(root[raw_id])
            try:
                identifier = spec.create_resource(root).id()
                current = urljoin(inherited, identifier) if identifier is not None else inherited
            except (AttributeError, TypeError, ValueError) as exc:
                raise SchemaError("Invalid resource identifier") from exc
            if identifier is not None or not self.resources:
                self._register(self.resources, current, root)
            for node, enabled in nodes:
                self.nodes.append(node)
                node.dialect, node.base = dialect, current
                for keyword, _ in references(node, validate=enabled):
                    self.dynamic |= keyword != "$ref"
                for anchor in spec.create_resource(node).anchors():
                    self._register(self.anchors, (current, anchor.name), node)
            pending.extend((child, target, current, follow) for child, target, follow in nested)


def validate_resources(schema, cls, validate_view):
    document = Document(validate_view)
    # A path root normalizes relative identifiers even for an anonymous document.
    document.add(schema, cls, "/")
    document.check_unique()
    return document


def check_references(check, dialect):
    """Resolve explicit destinations and check evaluation before any output call."""
    check._resolver.check_references(check.schema, dialect)


def local_schema(root, ref, *, with_root=False):
    """Follow a JSON Pointer, optionally retaining the resource for the next lookup."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ValueError("unsupported reference")
    _uri(ref)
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
        # Only indexed schemas change the base, never literal objects with a field named $id.
        if (with_root and isinstance(target, SchemaObject) and target.dialect is not None
                and target.dialect.ID_OF(target)):
            root = target
    if not isinstance(target, (dict, bool)):
        raise ValueError("reference does not name a schema")
    return (target, root) if with_root else target
