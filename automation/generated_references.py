"""Local reference resolution shared by preflight and actual JSON validation."""
from dataclasses import dataclass
from typing import NamedTuple
from urllib.parse import unquote, urldefrag, urljoin

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_resources import LEGACY, Document, SchemaObject, children, dialect_of, local_schema, references
    from .generated_applicators import check_cycles
else:
    from generated_resources import LEGACY, Document, SchemaObject, children, dialect_of, local_schema, references
    from generated_applicators import check_cycles


class Resolved(NamedTuple):
    contents: object
    resolver: "Scope"


@dataclass(frozen=True)
class Scope:
    """A resource's canonical base and the outermost-first reference path."""
    document: Document
    base: str
    callers: tuple = ()

    def at(self, node):
        base = getattr(node, "base", None)
        return self if base is None or base == self.base else Scope(self.document, base, self.callers)

    def in_subresource(self, resource):
        return self.at(resource.contents)

    def dynamic_scope(self):
        # jsonschema uses this for its 2019-09 annotation traversal.
        for uri in reversed(self.callers):
            yield uri, self.document

    def _target(self, ref):
        if ref.startswith("#"):
            base, fragment = self.base, ref[1:]
        else:
            base, fragment = urldefrag(urljoin(self.base, ref))
        root = self.document.resources[base]
        if not fragment:
            return root, root, ""
        if fragment.startswith("/"):
            target, owner = local_schema(root, "#" + fragment, with_root=True)
            return target, owner, ""
        name = unquote(fragment, errors="strict")
        return self.document.anchors[base, name], root, name

    def lookup(self, ref, keyword="$ref"):
        try:
            target, owner, anchor = self._target(ref)
        except (LookupError, TypeError, ValueError) as exc:
            raise Unresolvable(ref=ref) from exc
        if isinstance(target, SchemaObject) and target.dialect is None:
            # Only a pointer can turn an opaque extension into a schema.
            self.document.add(target, dialect_of(target, owner.dialect), owner.base)
        callers = self.callers
        if self.document.dynamic and self.base not in callers:
            callers += (self.base,)
        if keyword == "$dynamicRef" and anchor and target.get("$dynamicAnchor") == anchor:
            for base in callers:
                other = self.document.anchors.get((base, anchor))
                if other is not None and other.get("$dynamicAnchor") == anchor:
                    target = other
                    break
        if keyword == "$recursiveRef" and isinstance(target, dict) and target.get("$recursiveAnchor") is True:
            for base in reversed(callers):
                other = self.document.resources[base]
                if other.get("$recursiveAnchor") is not True:
                    break
                target = other
        base = getattr(target, "base", owner.base)
        return Resolved(target, Scope(self.document, base, callers))

    def check_references(self, schema, dialect):
        try:
            _resolve_all(self, schema, dialect)
            check_cycles(schema, self)
        except (Unresolvable, RecursionError) as exc:
            raise SchemaError("Invalid or excessively deep output reference") from exc


def reference_handlers(cls):
    """Keep meta-schema validators on jsonschema's own resolver."""
    def handler(keyword):
        def validate(check, ref, value, schema):
            if not isinstance(check._resolver, Scope):
                return cls.VALIDATORS[keyword](check, ref, value, schema)
            target, scope = check._resolver.lookup(ref, keyword)
            return check.descend(value, target, resolver=scope)
        return validate

    return {key: handler(key) for key in ("$dynamicRef", "$recursiveRef") if key in cls.VALIDATORS}


def _check_aliases(declarations, aliases):
    """Named definitions must terminate even when the current output omits them."""
    for start in declarations:
        path = set()
        while start in aliases:
            path.add(start)
            start = aliases.pop(start)
            if start in path:
                raise SchemaError("Circular chain of output $ref values")


def _resolve_all(resolver, schema, dialect):
    """Register explicit pointer targets before using their identifiers or anchors."""
    def depth(entry):
        # URI paths have no bearing on the depth of a JSON Pointer.
        return unquote(entry[1].partition("#")[2]).count("/")

    pending, seen, unresolved = [schema], set(), []
    declarations, aliases = set(), {}
    while pending:
        while pending:
            node = pending.pop()
            if not isinstance(node, dict) or id(node) in seen:
                continue
            seen.add(id(node))
            unresolved.extend((node, ref, key) for key, ref in references(node))
            cls = dialect_of(node, dialect)
            if cls not in LEGACY or "$ref" not in node:
                pending.extend(children(node, cls))
                for name in ("definitions", "$defs"):
                    group = node.get(name)
                    if isinstance(group, dict):
                        declarations.update(id(child) for child in group.values())

        # A shorter pointer may declare the resource containing a deeper
        # target. Process it first regardless of object or applicator order.
        deferred = []
        for node, ref, key in sorted(unresolved, key=depth):
            try:
                target = resolver.at(node).lookup(ref).contents
            except Unresolvable:
                deferred.append((node, ref, key))
            else:
                if key == "$ref":
                    aliases[id(node)] = id(target)
                pending.append(target)
        if deferred and not pending:
            raise SchemaError(f"Unresolvable output reference: {deferred[0][1]!r}")
        unresolved = deferred
    _check_aliases(declarations, aliases)
