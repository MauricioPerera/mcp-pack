"""Direct uploads. Only the agent's local kit opens the file, never the web service."""
import csv
import hmac
import json
from pathlib import Path
import re
from typing import NamedTuple

from . import contract, gate, lookup, memory, sealed, table_probes
from .contract import require


def ticket(state):
    """Opaque correlation, not an attestation by the Library service."""
    expiry = state["issued"] + lookup.TTL
    context = "mcp-pack/file/v1\n" + state["id"] + "\n" + str(expiry)
    return f"PA1-{expiry}-{memory.sha(context.encode())[:32]}"


def check(state, supplied):
    require(state and state["indexes"] and "batch" not in state, "start a fresh private file lookup")
    if supplied is not None:
        require(bool(re.fullmatch(r"PA1-[0-9]{10}-[0-9a-f]{32}", supplied))
                and hmac.compare_digest(supplied, ticket(state)), "different or expired file lookup")


class Binding(NamedTuple):
    identity: tuple
    digest: str | None
    name: str


def bind(paths, folder, store, state, ticket_value, receipt):
    """Pin the entire ordered delivery, including all host-provided identities, once."""
    check(state, ticket_value)
    require(ticket_value or receipt, "native uploads require --attachment with current-message metadata")
    multiple = len(paths) > 1
    identities = [gate.identity(path.lstat()) for path in paths]
    require(len({i[:2] for i in identities}) == len(paths), "duplicate attachment file")
    require(sum(i[2] for i in identities) <= gate.MAX_DATA, "attachment batch exceeds 8 MiB")
    require(all(i[2] <= contract.LIMIT for i in identities), "attachment limit is 2 MiB")
    if multiple:
        require(all(p.suffix.lower() in (".csv", ".tsv") for p in paths), "expected CSV or TSV tables")
    sources = set()
    records = []
    if receipt:
        require(not any(receipt.samefile(path) for path in paths), "separate the transfer metadata from the attachment")
        try:
            data = contract.loads(memory.read(receipt, min(4096 * len(paths), gate.MAX_DATA)))
            records = data if isinstance(data, list) else [data]
            require(len(records) == len(paths), "wrong transfer count")
            keys = {"message_file_id", "file_id", "size_bytes", "workspace_sha256"}
            for record in records:
                contract.fields(record, keys | ({"file_name"} if multiple else set()), {"file_name"}, "attachment")
        except (ValueError, RecursionError):
            raise ValueError("invalid attachment metadata") from None
    bindings, manifest = [], []
    for i, (path, identity) in enumerate(zip(paths, identities)):
        source, digest, name = ticket_value, None, path.name
        if receipt:
            fields = records[i]
            source = fields["message_file_id"]
            require(isinstance(source, str) and re.fullmatch(r"file[_-][A-Za-z0-9_-]{6,200}", source)
                    and source == fields["file_id"], "transfer does not match the current message")
            require(source not in sources, "duplicate attachment ID")
            sources.add(source)
            digest, size = fields["workspace_sha256"], fields["size_bytes"]
            require(isinstance(digest, str) and memory.DIGEST.fullmatch(digest)
                    and type(size) is int and 0 < size <= contract.LIMIT, "invalid attachment metadata")
            require(size == identity[2], "attachment size differs from the transfer")
            name = fields.get("file_name", path.name)
            require(isinstance(name, str) and not re.search(r"[/\\\x00-\x1f]", name)
                    and Path(name).suffix.lower() == path.suffix.lower(), "invalid transfer filename")
        binding = Binding(identity, digest, name)
        manifest.append([source, str(path.resolve()), binding])
        bindings.append(binding)
    pin = memory.sha(json.dumps([state["id"], manifest]).encode())
    marker = folder / ".attachment-v1"
    require(lookup.current(folder, store) == state, "renew the private lookup")
    try:
        with marker.open("xb") as stream:
            stream.write(pin.encode())
    except FileExistsError:
        require(memory.read(marker, 64) == pin.encode(), "attachment changed since the first selection")
    return bindings


def payload(path, folder, store, *, header_only=False, binding=None):
    fmt = path.suffix[1:].lower()
    require(fmt in (("csv", "tsv") if header_only else ("csv", "tsv", "json", "txt")),
            "expected CSV or TSV for header matching, or a supported input for verified reuse")
    require(not any(path.resolve().is_relative_to(p.resolve()) for p in (folder, store)),
            "keep attachments outside private memory")
    expected = gate.identity(path.lstat())
    require(expected[2] <= contract.LIMIT, "attachment limit is 2 MiB")
    if binding:
        require(expected == binding.identity, "attachment changed during verification")
    raw = gate.read_bytes(path, expected, header_only=header_only)
    if binding and binding.digest and not header_only:
        require(memory.sha(raw) == binding.digest, "attachment SHA-256 differs from the transfer")
    return fmt, raw


def header(path, folder, store, binding):
    fmt, first = payload(path, folder, store, header_only=True, binding=binding)
    delimiter = "," if fmt == "csv" else "\t"
    try:
        line = first.decode("utf-8-sig")
        require("\0" not in line and "\r" not in line.removesuffix("\r\n"), "invalid header")
        names = next(csv.reader([line], delimiter=delimiter, strict=True))
        require(names and all(sealed.words(k) for k in names), "missing header")
    except (ValueError, csv.Error, StopIteration):
        raise ValueError("invalid UTF-8 table header") from None
    return names, delimiter


def suggest(path, folder, store, entries, *, binding=None, table=None, target=None):
    """Compare structured and text contracts without returning any uploaded fields."""
    names, delimiter = (table.names, table.delimiter) if table else header(path, folder, store, binding)
    matches, missing, probes = [], set(), {}
    for package, item in entries.items():
        doc = None
        for tool in item["tools"]:
            if target is not None and tool["name"] != target:
                continue
            props = tool["inputSchema"].get("properties", {})
            if len(props) != 1:
                continue
            (field, spec), = props.items()
            if spec["type"] == "string" and len(names) >= 2:
                doc = doc or table_probes.document(item, store)
                if doc is None:
                    missing.add(memory.object_name(item))
                    continue
                checks = table_probes.probes(doc, tool, field, names, delimiter)
                if checks:
                    matches.append({"packageSha256": package, "tool": tool["name"],
                                    "evidence": "text_table", "probes": len(checks)})
                    probes[package, tool["name"]] = checks
                continue
            if spec["type"] != "array" or spec["items"]["type"] != "object":
                continue
            row = spec["items"]
            if len(names) > len(row.get("properties", {})):
                continue
            try:
                fields = sealed.columns(names, row["properties"])
            except ValueError:
                continue
            if set(row.get("required", ())).issubset(fields):
                matches.append({"packageSha256": package, "tool": tool["name"]})
    if missing:
        return dict(status="needs_objects", objects=sorted(missing), columns=len(names)), None
    table = dict(status="candidate" if len(matches) == 1 else "ambiguous" if matches else "no_match",
                 candidates=matches, columns=len(names))
    if len(matches) == 1 and probes:
        return table, dict(kind="local", usage="recurring", goal="Verify the stored table operation",
                           checks=next(iter(probes.values())))
    return table, None


def consume(path, folder, store, proof, schema, *, binding=None):
    require(proof["source"] == "files/search" and proof["status"] == "consumed", "lookup not consumed")
    fmt, raw = payload(path, folder, store, binding=binding)
    try:
        args = sealed.arguments(raw, fmt, schema)
        contract.validate_value(schema, args, "file input")
    except (ValueError, csv.Error, RecursionError, OverflowError):
        raise ValueError("attachment is incompatible with the verified schema") from None
    proof.update(inputSha256=memory.sha(raw), inputBytes=len(raw))
    if binding and binding.digest:
        proof["attachment"] = "matched_transfer"
    return args
