"""Index local resources and check each schema in its declared dialect."""
from collections import ChainMap
from copy import copy, deepcopy

from jsonschema import Draft4Validator, Draft6Validator, Draft7Validator, SchemaError
from jsonschema.validators import validator_for
from referencing.jsonschema import specification_with

if __package__:
    from .generated_uris import InvalidURI, resolve_uri, uri_reference as _uri
    from .schema_paths import pointer
else:
    from generated_uris import InvalidURI, resolve_uri, uri_reference as _uri
    from schema_paths import pointer


LEGACY = (Draft4Validator, Draft6Validator, Draft7Validator)


class SchemaObject(dict):
    """Private copy of a JSON object. Only schema positions receive a scope."""
    dialect = base = None


def dialect_of(schema, default):
    if isinstance(schema, SchemaObject) and schema.dialect is not None:
        return schema.dialect
    if isinstance(schema, dict) and "$schema" in schema:
        _uri(schema["$schema"])
    return validator_for(schema, default=default)


def uri_fields(node, lexical):
    keys = {"$schema", "$id", "id", "$anchor", "$dynamicAnchor", "$ref", "$dynamicRef", "$recursiveRef"}
    return {k: v for k, v in node.items() if k not in keys or isinstance(v, str)} if lexical else node


def children(schema, cls, *, lexical=False):
    """Visit only schema positions defined by this dialect, never literal data."""
    if not isinstance(schema, dict):
        return
    if cls in LEGACY and isinstance(schema.get("dependencies"), dict):
        # Draft 4–7 dependencies can mix string arrays and subschemas in any order.
        schema = dict(schema, dependencies={k: v for k, v in schema["dependencies"].items()
                                            if isinstance(v, dict)})
    spec = specification_with(cls.META_SCHEMA["$schema"])
    # A malformed optional sibling cannot hide an active reference.
    for group in ({k: v} for k, v in schema.items()) if lexical else (schema,):
        try:
            yield from (s for s in spec.subresources_of(group) if isinstance(s, dict))
        except (AttributeError, TypeError) as exc:
            if not lexical:
                raise SchemaError("Malformed schema container") from exc


def references(node, *, validate=True, dialect=None):
    for key in ("$ref", "$dynamicRef", "$recursiveRef"):
        if key in node and key in (dialect or node.dialect).VALIDATORS:
            yield key, _uri(node[key]) if validate else node[key]


class Document:
    """An index of one schema document. Resource names are never fetched."""

    def __init__(self, validate_view):
        self.validate_view = validate_view
        self._reset()

    def _reset(self):
        self.nodes, self.resources, self.anchors = [], {}, {}
        self.dynamic, self.duplicate = False, None

    def _register(self, index, key, node):
        if index.setdefault(key, node) is not node:
            self.duplicate = key

    def check_unique(self):
        if self.duplicate is not None:
            raise SchemaError(f"Ambiguous schema identifier: {self.duplicate!r}")
        # An explicit child may itself identify the parent supplying its scheme.
        for uri in self.resources:
            _uri(uri)

    def reindex(self, schema, cls, explicit, *, optional=False, lexical=False):
        """An explicit ancestor can change the scope of an earlier target."""
        for node in self.nodes:
            node.dialect = node.base = None
        self._reset()
        self.add(schema, cls, "/")
        errors, pending, skipped = [], [(schema, schema)], []
        # Index valid children before following syntax through invalid ancestors.
        while pending or skipped:
            fallback = not pending
            node, owner = (pending or skipped).pop()
            if isinstance(node, SchemaObject):
                if node.dialect is None and id(node) in explicit:
                    try:
                        target = dialect_of(uri_fields(node, fallback), owner.dialect)
                        self.add(node, target, owner.base, lexical=fallback)
                    except SchemaError as exc:
                        if not optional or isinstance(exc, InvalidURI):
                            errors.append(exc)
                        elif lexical and not fallback:
                            skipped.append((node, owner))
                if not fallback:
                    owner = node if node.dialect is not None else owner
                    pending.extend((child, owner) for child in node.values())
            elif isinstance(node, list):
                pending.extend((child, owner) for child in node)
        return errors

    def add(self, schema, cls, base, *, lexical=False, strict=False):
        batch = copy(self)
        batch.nodes, batch.resources, batch.anchors = [], ChainMap({}, self.resources), ChainMap({}, self.anchors)
        batch._index(schema, cls, base, lexical)
        if strict:
            batch.check_unique()
        self.dynamic, self.duplicate = batch.dynamic, batch.duplicate
        self.resources.update(batch.resources.maps[0])
        self.anchors.update(batch.anchors.maps[0])
        for node, dialect, current in batch.nodes:
            node.dialect, node.base = dialect, current
            self.nodes.append(node)

    def _index(self, schema, cls, base, lexical):
        pending = [(schema, cls, base, True)]
        while pending:
            root, dialect, inherited, active = pending.pop()
            if isinstance(root, bool):
                self.validate_view(dialect, root)
                continue
            boundaries, nested, nodes = {}, [], [(root, active)]
            for node, enabled in nodes:
                for keyword, _ in references(uri_fields(node, lexical), validate=enabled, dialect=dialect):
                    self.dynamic |= keyword != "$ref"
                # Legacy reference siblings can declare destinations, but
                # their own references run only when explicitly targeted.
                follow = enabled and not (dialect in LEGACY and "$ref" in node)
                for child in children(node, dialect, lexical=lexical):
                    if lexical and child.dialect is not None:
                        continue
                    target = dialect_of(uri_fields(child, lexical), dialect)
                    identifier = "id" if target is Draft4Validator else "$id"
                    if "$schema" in child or identifier in child:
                        nested.append((child, target, follow))
                        boundaries[id(child)] = {}
                    else:
                        nodes.append((child, follow))
            spec = specification_with(dialect.META_SCHEMA["$schema"])
            header = uri_fields(root, lexical)
            raw_id = "id" if dialect is Draft4Validator else "$id"
            if raw_id in header and not (dialect in LEGACY and "$ref" in root):
                _uri(header[raw_id])
            if not lexical:
                self.validate_view(dialect, deepcopy(root, boundaries) if boundaries else root)
            try:
                identifier = spec.create_resource(header).id()
                current = resolve_uri(inherited, identifier) if identifier is not None else inherited
            except (AttributeError, TypeError, ValueError) as exc:
                raise SchemaError("Invalid resource identifier") from exc
            if identifier is not None or not self.resources:
                self._register(self.resources, current, root)
            for node, _ in nodes:
                self.nodes.append((node, dialect, current))
                for anchor in spec.create_resource(uri_fields(node, lexical)).anchors():
                    self._register(self.anchors, (current, anchor.name), node)
            pending.extend((child, target, current, follow) for child, target, follow in nested)


def validate_resources(schema, cls, validate_view):
    document = Document(validate_view)
    document.add(schema, cls, "/", strict=True)
    return document


def check_references(check, dialect):
    check._resolver.check_references(check.schema, dialect)


def local_schema(root, ref, *, with_root=False):
    """Follow a JSON Pointer, optionally retaining the resource for the next lookup."""
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ValueError("unsupported reference")
    _uri(ref)
    try:
        path, target = pointer(root, ref[1:])
    except IndexError as exc:
        raise ValueError("JSON Pointer index out of range") from exc
    if not isinstance(target, (dict, bool)):
        raise ValueError("reference does not name a schema")
    if not with_root:
        return target
    owner = current = root
    for key in path:
        current = current[key]
        if isinstance(current, SchemaObject) and current.dialect is not None:
            owner = current
            if current.dialect.ID_OF(uri_fields(current, True)):
                root = current
    return target, owner if isinstance(target, bool) else root
