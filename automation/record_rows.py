"""Find marker owners without counting their envelopes or crossing record boundaries."""
if __package__:
    from .generated_numbers import schema_numbers
    from .persistence import has_marker, mentions_marker
    from .record_ids import RECORD_KEYS, rows
    from .tool_schemas import literal
else:
    from generated_numbers import schema_numbers
    from persistence import has_marker, mentions_marker
    from record_ids import RECORD_KEYS, rows
    from tool_schemas import literal


class RecordEvidence:
    def __init__(self, item, identity, edge, lookup=None):
        self.token = item.token
        # A parent reference and a lookup can use different keys of one row.
        keys = tuple(dict.fromkeys(k for k in (lookup, identity, *RECORD_KEYS) if k))
        self.identifiers = set(keys)
        self.endpoints = edge[-2:] if edge else ()
        self.args = schema_numbers(item.plan[0][1])
        self.fields = {k for k, v in self.args.items() if has_marker(v, self.token)}
        self.scalar = len(self.fields) == 1 and self.token in self.args.values()
        self.created = self._created(item.created, keys)

    def _check_extra(self, value):
        """An added record may repeat a submitted field without providing an ID."""
        for row in rows(value):
            if (not self.identifiers.isdisjoint(row) or not self.fields.isdisjoint(row)):
                if has_marker(row, self.token):
                    raise ValueError("Ambiguous record identity inside submitted value")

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
                self._check_extra(value[key])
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
            matches = {k for k in retained if self._payload(data[k], self.args[k])}
            matched = bool(matches) and matches == self.fields
            renamed = rename and not retained and self.scalar and self.token in data.values()
            # An envelope may contain rows under a field name. It does not
            # itself repeat a submitted value or identify a competing row.
            if not matched and not renamed:
                claimed = self.token in data.values() or any(
                    has_marker(data[k], self.token) for k in retained)
                if matches or (claimed and not self.identifiers.isdisjoint(data)):
                    raise ValueError("Incomplete record identity for the submitted marker")
            yield data, matched or renamed
            for key, child in data.items():
                if key not in self.args:
                    # Even a matching row can have a sibling with the same
                    # marker. Never let a sibling rename a retained field.
                    yield from self._records(child, rename=rename and not retained)
                elif key not in retained:
                    # An unmarked argument may acquire rows during storage.
                    self._check_extra(child)
                elif not matched and self.identifiers.isdisjoint(data):
                    # A wrapper can share an input name, e.g. data: [{data:
                    # {...}, id: ...}]. Require explicit rows inside it.
                    candidates = child if isinstance(child, list) else [child]
                    for row in candidates:
                        if isinstance(row, dict) and not self.fields.isdisjoint(row):
                            yield from self._records(row, rename=False)

    def _owner(self, data, records):
        owners = [row for row, marked in records if marked]
        if len(owners) > 1:
            raise ValueError("Ambiguous record identity for the submitted marker")
        if owners:
            return owners[0]
        # Scalar collections can store the token alone. Objects and
        # arrays must preserve their submitted structure.
        if (not self.scalar and has_marker(data, self.token)
                or any(not self.fields.isdisjoint(row) and mentions_marker(row, self.token)
                       for row, _ in records)):
            raise ValueError("Record identity not proved by the input field")

    def _created(self, data, keys):
        records = list(self._records(data))
        owner = self._owner(data, records)
        available = [row for row, _ in records]
        if has_marker(data, self.token):
            # An envelope may confirm or contradict an ID, never supply one.
            source = owner or {}
            if (not any(k in source for k in keys)
                    and any(k in row for row in available for k in keys)):
                raise ValueError("Write identity separate from marker")
            confirmations = [data] if isinstance(data, dict) else []
        else:
            # An ID-only receipt can establish identity without a marker.
            source = next((row for key in keys for row in available if key in row), {})
            confirmations = available
        # Keep all of this row's IDs in lookup preference order.
        created = {k: source[k] for k in keys if k in source}
        self.key = next(iter(created), None)
        for key, value in created.items():
            if any(key in row and literal(row[key]) != literal(value) for row in confirmations):
                raise ValueError("Ambiguous write identity")
        return created

    def node_id(self):
        """A directed edge names the node, independently of a lookup alias."""
        for key in RECORD_KEYS:
            if key in self.created:
                return self.created[key]
        return self.created.get(self.key, self.token)

    def verify(self, data, parent=None, labels=None):
        owner = self._owner(data, list(self._records(data)))
        if not owner and (not self.scalar or not has_marker(data, self.token)):
            raise ValueError("Record identity missing the submitted value")
        for key, expected in self.created.items():
            if not owner or key not in owner or literal(owner[key]) != literal(expected):
                raise ValueError("Record identity mismatch")
        if parent:
            key, expected = parent
            if not owner or key not in owner or literal(owner[key]) != literal(expected):
                raise ValueError("Incorrect parent reference")
        if labels:
            key, expected = labels
            if not owner:
                raise ValueError("Missing label membership")
            actual = owner.get(key)
            if (not isinstance(actual, list) or not all(isinstance(v, str) for v in actual)
                    or sorted(actual) != sorted(expected)):
                raise ValueError("Incorrect label membership")
        if self.endpoints:
            if not owner:
                raise ValueError("Expected one distinct record outside the edges")
            return owner
        return data
