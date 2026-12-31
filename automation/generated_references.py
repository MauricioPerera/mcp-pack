"""Local reference resolution shared by preflight and actual JSON validation."""
from dataclasses import dataclass
from typing import NamedTuple

from jsonschema import SchemaError
from referencing.exceptions import Unresolvable

if __package__:
    from .generated_evaluated import unevaluated
    from .generated_identifiers import anchor_key
    from .generated_resources import (LEGACY, Document, SchemaObject, children, dialect_of,
                                      local_schema, references, uri_fields)
    from .generated_applicators import check_aliases, check_cycles
    from .generated_uris import resource_uri
else:
    from generated_evaluated import unevaluated
    from generated_identifiers import anchor_key
    from generated_resources import (LEGACY, Document, SchemaObject, children, dialect_of,
                                     local_schema, references, uri_fields)
    from generated_applicators import check_aliases, check_cycles
    from generated_uris import resource_uri


def _anchor(node, kind):
    if isinstance(node, SchemaObject) and f"${kind}Ref" in node.dialect.VALIDATORS:
        return node.get(f"${kind}Anchor")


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
            if base in ranks and _anchor(node, "dynamic") == name:
                rank = ranks[base]
                if name not in names or rank < names[name][0]:
                    names[name] = rank, id(node)
        return frozenset((name, ident) for name, (_, ident) in names.items()), self.callers.recursive

    def _target(self, ref):
        if ref.startswith("#"):
            base, fragment = self.base, ref[1:]
        else:
            base, _, fragment = resource_uri(self.base, ref).partition("#")
        if fragment and not fragment.startswith("/"):
            key = anchor_key(base, fragment)
            target = self.document.anchors[key]
            return target, target, key[1]
        root = self.document.resources[base]
        if not fragment:
            return root, root, ""
        target, owner = local_schema(root, "#" + fragment, with_root=True)
        return target, owner, ""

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
            root = self.document.resources.get(self.base)
            recursive = (recursive or self.base) if _anchor(root, "recursive") is True else None
        if keyword == "$dynamicRef" and anchor and _anchor(target, "dynamic") == anchor:
            for base in dynamic:
                other = self.document.anchors.get((base, anchor))
                if _anchor(other, "dynamic") == anchor:
                    target = other
                    break
        if keyword == "$recursiveRef" and recursive is not None and _anchor(target, "recursive") is True:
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


def _resolve_all(resolver, schema, dialect, *, inputs=False):
    """Index explicit extension targets in document order, even across multiple hops."""
    explicit, history, errors = frozenset(), set(), []
    lexical = inputs
    while True:
        pending, seen, reachable, missing = [schema], set(), set(), []
        declarations, aliases, booleans = set(), {}, set()
        while pending:
            node = pending.pop()
            if not isinstance(node, SchemaObject) or id(node) in seen:
                continue
            seen.add(id(node))
            try:
                links = tuple(references(uri_fields(node, lexical), dialect=node.dialect))
            except SchemaError as exc:
                # A pointer can activate a dormant legacy reference sibling.
                errors.append(exc)
                continue
            for key, ref in links:
                if not inputs and key == "$recursiveRef" and ref != "#":
                    errors.append(SchemaError("Draft 2019-09 recursive references must point to #"))
                    continue
                try:
                    target, owner, _ = resolver.at(node)._target(ref)
                except SchemaError as exc:
                    # A later pointer can change the scheme inherited by // references.
                    errors.append(exc)
                    continue
                except (LookupError, TypeError, ValueError):
                    missing.append(ref)
                    continue
                if key == "$ref":
                    aliases[id(node)] = id(target)
                if isinstance(target, bool):
                    booleans.add((owner.dialect, target))
                else:
                    # Only pointers can promote opaque data. A provisional ID
                    # or anchor cannot keep its own declaration alive.
                    if target.dialect is None or (id(target) in explicit and "#/" in ref):
                        reachable.add(id(target))
                    if target.dialect is not None:
                        pending.append(target)
            cls = node.dialect
            if cls not in LEGACY or "$ref" not in node:
                pending.extend(children(node, cls, lexical=lexical))
                for name in ("definitions", "$defs"):
                    group = node.get(name)
                    if isinstance(group, dict):
                        declarations.update(id(child) for child in group.values())
        if reachable == explicit:
            if errors:
                raise errors[0]
            resolver.document.check_unique()
            if lexical and explicit:
                # Follow raw URI syntax even through unusable input targets.
                # Then resolve again with only the scopes available at runtime.
                lexical = False
                history.clear()
                errors = resolver.document.reindex(schema, dialect, explicit, optional=True)
                continue
            if inputs:
                return
            if missing:
                raise SchemaError(f"Unresolvable output reference: {missing[0]!r}")
            for cls, target in booleans:
                resolver.document.validate_view(cls, target)
            check_aliases(declarations, aliases)
            return
        history.add(explicit)
        explicit = frozenset(reachable)
        if explicit in history:
            raise SchemaError("Inconsistent scopes for explicit schema targets")
        errors = resolver.document.reindex(schema, dialect, explicit, optional=inputs, lexical=lexical)
