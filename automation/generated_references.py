"""Local reference resolution shared by preflight and actual JSON validation."""
from dataclasses import dataclass
from typing import NamedTuple
from urllib.parse import unquote

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_evaluated import unevaluated
    from .generated_resources import (LEGACY, Document, SchemaObject, children, dialect_of,
                                      local_schema, references, uri_fields)
    from .generated_applicators import check_cycles
    from .generated_uris import resolve_uri
else:
    from generated_evaluated import unevaluated
    from generated_resources import (LEGACY, Document, SchemaObject, children, dialect_of,
                                     local_schema, references, uri_fields)
    from generated_applicators import check_cycles
    from generated_uris import resolve_uri


class Resolved(NamedTuple):
    contents: object
    resolver: "Scope"


class Callers(NamedTuple):
    """First visits bind dynamic names. Only the current anchor run binds recursive references."""
    dynamic: tuple = ()
    recursive: str | None = None


@dataclass(frozen=True)
class Scope:
    """A resource's canonical base and the outermost-first reference path."""
    document: Document
    base: str
    callers: Callers = Callers()

    def at(self, node):
        base = getattr(node, "base", None)
        return self if base is None or base == self.base else Scope(self.document, base, self.callers)

    def in_subresource(self, resource):
        return self.at(resource.contents)

    def dynamic_scope(self):
        # The 2019-09 fallback in referencing needs only the outermost contiguous anchor.
        root = self.document.resources.get(self.base)
        if root is not None and "$recursiveRef" in root.dialect.VALIDATORS:
            if self.callers.recursive is not None:
                yield self.callers.recursive, self.document
            return
        for uri in reversed(self.callers.dynamic):
            yield uri, self.document

    def bindings(self):
        """The outermost dynamic names and contiguous recursive scope a target inherits."""
        if not self.callers.dynamic:
            return frozenset(), None
        names = {}
        ranks = {uri: index for index, uri in enumerate(self.callers.dynamic)}
        for (base, name), node in self.document.anchors.items():
            if base in ranks and node.get("$dynamicAnchor") == name:
                rank = ranks[base]
                if name not in names or rank < names[name][0]:
                    names[name] = rank, id(node)
        return frozenset((name, ident) for name, (_, ident) in names.items()), self.callers.recursive

    def _target(self, ref):
        if ref.startswith("#"):
            base, fragment = self.base, ref[1:]
        else:
            base, _, fragment = resolve_uri(self.base, ref).partition("#")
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
            self.document.add(target, dialect_of(target, owner.dialect), owner.base, strict=True)
        dynamic, recursive = self.callers
        if self.document.dynamic:
            if self.base not in dynamic:
                dynamic += (self.base,)
            if self.document.resources[self.base].get("$recursiveAnchor") is True:
                recursive = recursive or self.base
            else:
                recursive = None
        if keyword == "$dynamicRef" and anchor and target.get("$dynamicAnchor") == anchor:
            for base in dynamic:
                other = self.document.anchors.get((base, anchor))
                if other is not None and other.get("$dynamicAnchor") == anchor:
                    target = other
                    break
        if (keyword == "$recursiveRef" and recursive is not None
                and isinstance(target, dict) and target.get("$recursiveAnchor") is True):
            target = self.document.resources[recursive]
        base = getattr(target, "base", owner.base)
        return Resolved(target, Scope(self.document, base, Callers(dynamic, recursive)))

    def check_references(self, schema, dialect):
        try:
            _resolve_all(self, schema, dialect)
            check_cycles(schema, self)
        except (Unresolvable, RecursionError) as exc:
            raise SchemaError("Invalid or excessively deep output reference") from exc

    def check_input_uris(self, schema):
        """Follow input targets for URI syntax, leaving callability to sampling."""
        if isinstance(schema, SchemaObject):
            _resolve_all(self, schema, schema.dialect, inputs=True)


def reference_handlers(cls):
    """Keep meta-schema validators on jsonschema's own resolver."""
    def handler(keyword):
        def validate(check, rule, value, schema):
            if not isinstance(check._resolver, Scope):
                return cls.VALIDATORS[keyword](check, rule, value, schema)
            if keyword in ("unevaluatedProperties", "unevaluatedItems"):
                return unevaluated(check, keyword, rule, value, schema)
            target, scope = check._resolver.lookup(rule, keyword)
            return check.descend(value, target, resolver=scope)
        return validate

    keys = ("$dynamicRef", "$recursiveRef", "unevaluatedProperties", "unevaluatedItems")
    return {key: handler(key) for key in keys if key in cls.VALIDATORS}


def _check_aliases(declarations, aliases):
    """Named definitions must terminate even when the current output omits them."""
    for start in declarations:
        path = set()
        while start in aliases:
            path.add(start)
            start = aliases.pop(start)
            if start in path:
                raise SchemaError("Circular chain of output $ref values")


def _resolve_all(resolver, schema, dialect, *, inputs=False):
    """Index explicit extension targets in document order, even across multiple hops."""
    explicit, history, errors = frozenset(), set(), []
    while True:
        pending, seen, reachable, missing = [schema], set(), set(), []
        declarations, aliases = set(), {}
        while pending:
            node = pending.pop()
            if not isinstance(node, SchemaObject) or id(node) in seen:
                continue
            seen.add(id(node))
            try:
                links = tuple(references(uri_fields(node, inputs), dialect=node.dialect))
            except SchemaError as exc:
                # A pointer can activate a dormant legacy reference sibling.
                errors.append(exc)
                continue
            for key, ref in links:
                if not inputs and key == "$recursiveRef" and ref != "#":
                    errors.append(SchemaError("Draft 2019-09 recursive references must point to #"))
                    continue
                try:
                    target, _, _ = resolver.at(node)._target(ref)
                except (LookupError, TypeError, ValueError):
                    missing.append(ref)
                    continue
                if key == "$ref":
                    aliases[id(node)] = id(target)
                if isinstance(target, SchemaObject):
                    # Only pointers can promote opaque data. A provisional ID
                    # or anchor cannot keep its own declaration alive.
                    if target.dialect is None or (id(target) in explicit and "#/" in ref):
                        reachable.add(id(target))
                    if target.dialect is not None:
                        pending.append(target)
            cls = node.dialect
            if cls not in LEGACY or "$ref" not in node:
                pending.extend(children(node, cls, lexical=inputs))
                for name in ("definitions", "$defs"):
                    group = node.get(name)
                    if isinstance(group, dict):
                        declarations.update(id(child) for child in group.values())
        if reachable == explicit:
            # Intermediate anchors can move when their resource is discovered.
            # Only the final index can prove uniqueness and resolution.
            if errors:
                raise errors[0]
            resolver.document.check_unique()
            if inputs:
                # Follow URI syntax even through an unusable optional target.
                # Only expose fully validated targets to the runtime resolver.
                if explicit:
                    errors = resolver.document.reindex(schema, dialect, explicit, optional=True)
                    if errors:
                        raise errors[0]
                    resolver.document.check_unique()
                return
            if missing:
                raise SchemaError(f"Unresolvable output reference: {missing[0]!r}")
            _check_aliases(declarations, aliases)
            return
        history.add(explicit)
        explicit = frozenset(reachable)
        if explicit in history:
            raise SchemaError("Inconsistent scopes for explicit schema targets")
        errors = resolver.document.reindex(schema, dialect, explicit, optional=inputs, lexical=inputs)
