"""Direct uploads. Only the agent's local kit opens the file, never the web service."""
import csv
import hmac
import re

from . import contract, gate, lookup, memory, sealed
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


def payload(path, folder, store, *, header_only=False):
    fmt = path.suffix[1:].lower()
    require(fmt in (("csv", "tsv") if header_only else ("csv", "tsv", "json", "txt")),
            "expected CSV or TSV for header matching, or a supported input for verified reuse")
    require(not any(path.resolve().is_relative_to(p.resolve()) for p in (folder, store)),
            "keep attachments outside private memory")
    expected = gate.identity(path.lstat())
    require(expected[2] <= contract.LIMIT, "attachment limit is 2 MiB")
    return fmt, gate.read_bytes(path, expected, header_only=header_only)


def suggest(path, folder, store, entries):
    """Prefer one structured table. Never guess among matches or return the user's fields."""
    fmt, first = payload(path, folder, store, header_only=True)
    try:
        line = first.decode("utf-8-sig")
        require("\0" not in line and "\r" not in line.removesuffix("\r\n"), "invalid header")
        names = next(csv.reader([line], delimiter="," if fmt == "csv" else "\t", strict=True))
        require(names and all(sealed.words(k) for k in names), "missing header")
    except (ValueError, csv.Error, StopIteration):
        raise ValueError("invalid UTF-8 table header") from None
    matches = []
    for package, item in entries.items():
        for tool in item["tools"]:
            values = list(tool["inputSchema"]["properties"].values())
            if len(values) != 1 or values[0]["type"] != "array" or values[0]["items"]["type"] != "object":
                continue
            row = values[0]["items"]
            if len(names) > len(row["properties"]):
                continue
            try:
                fields = sealed.columns(names, row["properties"])
            except ValueError:
                continue
            if set(row.get("required", ())).issubset(fields):
                matches.append({"packageSha256": package, "tool": tool["name"]})
    return dict(status="candidate" if len(matches) == 1 else "ambiguous" if matches else "no_match",
                candidates=matches, columns=len(names))


def consume(path, folder, store, proof, schema):
    require(proof["source"] == "files/search" and proof["status"] == "consumed", "lookup not consumed")
    fmt, raw = payload(path, folder, store)
    try:
        args = sealed.arguments(raw, fmt, schema)
        contract.validate_value(schema, args, "file input")
    except (ValueError, csv.Error, RecursionError, OverflowError):
        raise ValueError("attachment is incompatible with the verified schema") from None
    proof.update(inputSha256=memory.sha(raw), inputBytes=len(raw))
    return args
