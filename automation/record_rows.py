"""Find marker owners without counting their envelopes or crossing record boundaries."""
if __package__:
    from .generated_numbers import schema_numbers
    from .persistence import has_marker, mentions_marker
    from .record_identity import InitialRow, check_relations, claims_marker, direct_claim, receipt_identity
    from .record_ids import RECORD_KEYS, retains, rows
    from .tool_schemas import literal
else:
    from generated_numbers import schema_numbers
    from persistence import has_marker, mentions_marker
    from record_identity import InitialRow, check_relations, claims_marker, direct_claim, receipt_identity
    from record_ids import RECORD_KEYS, retains, rows
    from tool_schemas import literal


class RecordEvidence:
    def __init__(self, item, identity, edge, lookup=None):
        self.token = item.token
        # A parent reference and a lookup can use different keys of one row.
        keys = tuple(dict.fromkeys(k for k in (lookup, identity, *RECORD_KEYS) if k))
        self.identifiers = set(keys)
        self.endpoints = edge[-2:] if edge else ()
        self.edge_path = edge[2] if edge else ()
        self.lookup = lookup
        self.first = None
        self.args = schema_numbers(item.plan[0][1])
        self.fields = {k for k, v in self.args.items() if has_marker(v, self.token)}
        self.sequences = [self.args[k] for k in self.fields if isinstance(self.args[k], list)]
        self.scalar = len(self.fields) == 1 and self.token in self.args.values()
        self.created = self._created(item, keys)

    def _check_extra(self, value):
        """An added record may repeat a submitted field without providing an ID."""
        for row in rows(value):
            if not (self.identifiers | self.fields).isdisjoint(row) and has_marker(row, self.token):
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
            # A row added by the server can claim the marker even inside a submitted array.
            for key in value.keys() - sent.keys():
                self._check_extra(value[key])
            return True
        return literal(value) == literal(sent)

    def _records(self, data, *, rename=True, claimed=False):
        """Visit all rows, excluding edge rows and the caller's input values."""
        if isinstance(data, list):
            # A projection of a marked sequence is not the whole submission.
            if claimed and any(retains(data, sequence) for sequence in self.sequences):
                raise ValueError("Ambiguous record identity in a nested array")
            for child in data:
                yield from self._records(child, rename=rename, claimed=claimed)
        elif isinstance(data, dict):
            if self.endpoints and all(key in data for key in self.endpoints):
                if any(has_marker(v, self.token) for k, v in data.items()
                       if k not in self.endpoints or isinstance(v, (dict, list))):
                    raise ValueError("Ambiguous record identity inside directed link")
                return
            retained = self.fields.intersection(data)
            matches = {k for k in retained if self._payload(data[k], self.args[k])}
            matched = bool(matches) and matches == self.fields
            renamed = rename and not retained and self.scalar and self.token in data.values()
            # An identified wrapper can lead to an owner. Until then, track
            # marker claims under unrelated keys and through nested arrays.
            claimed = not (matched or renamed) and (claimed or not self.identifiers.isdisjoint(data))
            if (matches and not matched) or (claimed and direct_claim(data, retained, self.args, self.token)):
                raise ValueError("Incomplete record identity for the submitted marker")
            yield data, matched or renamed
            for key, child in data.items():
                if key not in self.args:
                    yield from self._records(child, rename=rename and not retained, claimed=claimed)
                elif key not in retained:
                    # An unmarked argument may acquire rows during storage.
                    self._check_extra(child)
                elif not matched:
                    # Only explicit rows can own a marker inside a wrapper.
                    candidates = child if isinstance(child, list) else [child]
                    for row in candidates:
                        if (self.identifiers.isdisjoint(data) and isinstance(row, dict)
                                and any(has_marker(row[k], self.token) for k in self.fields.intersection(row))):
                            yield from self._records(row, rename=False)
                        elif claims_marker(row, self.args[key], self.token):
                            raise ValueError("Displaced marker in record identity")
                        else:
                            self._check_extra(row)
        elif claimed and not self.sequences and data == self.token:
            raise ValueError("Ambiguous record identity in nested metadata")

    def _owner(self, data, records=None):
        if records is None:
            records = list(self._records(data))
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

    def _created(self, item, keys):
        data = item.created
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
            source, confirmations = receipt_identity(item, self.args, keys, available, self._owner)
        created = {k: source[k] for k in keys if k in source}
        self.key = next(iter(created), None)
        for key, value in created.items():
            if any(key in row and literal(row[key]) != literal(value) for row in confirmations):
                raise ValueError("Ambiguous write identity")
        return created

    def node_id(self, owner, lookup):
        """Bind the verified row even if the write only acknowledged success."""
        key = next((k for k in RECORD_KEYS if k in owner), self.key)
        if key is None:
            raise ValueError("Missing directed node identity")
        self.key = lookup if lookup in owner else self.key or key
        self.created.update({k: owner[k] for k in (key, self.key)})
        return owner[key]

    def verify(self, data, parent=None, labels=None, *, initial=False):
        owner = self._owner(data)
        if not owner and (not self.scalar or not has_marker(data, self.token)):
            raise ValueError("Record identity missing the submitted value")
        check_relations(owner, self.created, parent, labels)
        if self.endpoints and not owner:
            raise ValueError("Expected one distinct record outside the edges")
        if initial and not self.lookup and owner:
            self.first = InitialRow(data, owner)
        elif self.first:
            self.first.verify(data, owner)
        return owner if initial or self.endpoints else data
