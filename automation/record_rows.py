"""Find marker owners without counting their envelopes or crossing record boundaries."""
if __package__:
    from .generated_numbers import schema_numbers
    from .persistence import has_marker, mentions_marker
    from .tool_schemas import literal
else:
    from generated_numbers import schema_numbers
    from persistence import has_marker, mentions_marker
    from tool_schemas import literal


def rows(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from rows(child)


class RecordEvidence:
    def __init__(self, item, identity, edge, lookup=None):
        self.token = item.token
        self.key = identity
        self.identifiers = {identity, "id"} | ({lookup} if lookup else set())
        self.endpoints = edge[-2:] if edge else ()
        self.args = schema_numbers(item.plan[0][1])
        self.fields = {k for k, v in self.args.items() if has_marker(v, self.token)}
        self.scalar = len(self.fields) == 1 and self.token in self.args.values()
        self.created = self._created(item.created, lookup)

    def _payload(self, value, sent):
        """Follow the marker path within a supplied value, never a sibling collection."""
        if isinstance(sent, list):
            return (isinstance(value, list) and len(value) == len(sent)
                    and all(self._payload(actual, expected) for actual, expected in zip(value, sent)))
        if isinstance(sent, dict):
            if not isinstance(value, dict):
                return False
            # A caller-supplied identifier belongs to the value. An unexpected
            # identifier starts a separate record, even at the same path.
            if any(k in value and k not in sent for k in self.identifiers):
                return False
            if not all(k in value and self._payload(value[k], field) for k, field in sent.items()):
                return False
            # The server may add metadata. An added row that claims this
            # marker is separate evidence, even deep inside a submitted array.
            for key in value.keys() - sent.keys():
                for row in rows(value[key]):
                    if not self.identifiers.isdisjoint(row) and has_marker(row, self.token):
                        raise ValueError("Ambiguous record identity inside submitted value")
            return True
        return literal(value) == literal(sent)

    def _records(self, data, *, rename=True):
        """Visit all rows, excluding edge rows and the caller's input values."""
        if isinstance(data, list):
            for child in data:
                yield from self._records(child, rename=rename)
        elif isinstance(data, dict):
            if self.endpoints and all(key in data for key in self.endpoints):
                return
            retained = self.fields.intersection(data)
            matched = bool(retained) and retained == self.fields and all(
                self._payload(data[key], self.args[key]) for key in self.fields)
            renamed = rename and not retained and self.scalar and self.token in data.values()
            yield data, matched or renamed
            for key, child in data.items():
                if key not in self.args:
                    # Even a matching row can have a sibling with the same
                    # marker. Never let a sibling rename a retained field.
                    yield from self._records(child, rename=rename and not retained)
                elif key in retained and not matched and self.identifiers.isdisjoint(data):
                    # A wrapper can share an input name, e.g. data: [{data:
                    # {...}, id: ...}]. Require explicit rows inside it.
                    candidates = child if isinstance(child, list) else [child]
                    for row in candidates:
                        if isinstance(row, dict) and not self.fields.isdisjoint(row):
                            yield from self._records(row, rename=False)

    def _owners(self, data, records):
        owners = [row for row, marked in records if marked]
        if not owners:
            # Scalar collections can store the token alone. Objects and
            # arrays must preserve their submitted structure.
            if (not self.scalar and has_marker(data, self.token)
                    or any(not self.fields.isdisjoint(row) and mentions_marker(row, self.token)
                           for row, _ in records)):
                raise ValueError("Record identity not proved by the input field")
        return owners

    def _created(self, data, lookup):
        records = list(self._records(data))
        owners = self._owners(data, records)
        # Select the lookup key only from record rows, never from their
        # arguments. ID-only acknowledgements need not repeat the marker.
        if lookup and any(lookup in row for row, _ in records):
            if any(lookup in row for row in owners) or not any(self.key in row for row in owners):
                self.key = lookup
        candidates = [row[self.key] for row, _ in records if self.key in row]
        if not candidates:
            return {}
        # Only a reply without a marker can establish an ID on its own.
        # In a collection the marked rows must supply their own IDs. An
        # envelope may confirm or contradict those IDs, never supply one.
        if has_marker(data, self.token):
            if len(owners) != 1 or self.key not in owners[0]:
                raise ValueError("Write identity separate from marker")
            candidates = [owners[0][self.key]]
            if isinstance(data, dict) and self.key in data:
                candidates.append(data[self.key])
        if any(literal(candidate) != literal(candidates[0]) for candidate in candidates[1:]):
            raise ValueError("Ambiguous write identity")
        return {self.key: candidates[0]}

    def verify(self, data, parent=None, labels=None):
        owners = self._owners(data, list(self._records(data)))
        if not owners and (not self.scalar or not has_marker(data, self.token)):
            raise ValueError("Record identity missing the submitted value")
        if self.created and (len(owners) != 1 or self.key not in owners[0] or
                             literal(owners[0][self.key]) != literal(self.created[self.key])):
            raise ValueError("Record identity mismatch")
        if parent:
            key, expected = parent
            if not owners or any(key not in row or literal(row[key]) != literal(expected)
                                 for row in owners):
                raise ValueError("Incorrect parent reference")
        if labels:
            key, expected = labels
            for row in owners:
                actual = row.get(key)
                if (not isinstance(actual, list) or not all(isinstance(v, str) for v in actual)
                        or sorted(actual) != sorted(expected)):
                    raise ValueError("Incorrect label membership")
            if len(owners) != 1:
                raise ValueError("Missing label membership")
        if self.endpoints:
            if len(owners) != 1:
                raise ValueError("Expected one distinct record outside the edges")
            return owners[0]
        return data
