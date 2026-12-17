"""Recognize a table carried as text from a pinned contract, without reading live rows."""
import csv
import io
import json
import zipfile

from . import contract, memory, sealed
from .contract import require


def document(entry, store):
    """Read only the hash-checked contract, never extract or run the candidate."""
    root = store / "packages" / entry["packageSha256"]
    if root.exists():
        require(not root.is_symlink() and not (root / "bin").is_symlink(), "linked package")
        doc, _ = contract.load(root / "bin", entry["contractSha256"])
    else:
        path = store / "memory" / memory.object_name(entry)
        if not path.exists() and not path.is_symlink():
            return None
        data = memory.read(path, memory.MAX_OBJECT)
        require(memory.sha(data) == entry["objectSha256"], "object fingerprint mismatch")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                members = [i for i in archive.infolist() if i.filename == "bin/capabilities.json"]
                require(len(members) == 1 and members[0].compress_type == zipfile.ZIP_STORED
                        and not members[0].flag_bits & 1 and members[0].file_size <= contract.LIMIT,
                        "expected one bounded contract in the memory object")
                raw = archive.read(members[0])
        except (zipfile.BadZipFile, NotImplementedError):
            raise ValueError("invalid memory object") from None
        require(memory.sha(raw) == entry["contractSha256"], "contract fingerprint mismatch")
        doc = contract.loads(raw.decode("utf-8"))
        contract.validate(doc)
    require(contract.same(doc["tools"], entry["tools"]), "index differs from contract")
    return doc


def keys(names):
    return tuple(name.strip().casefold() for name in names)


FORMATS = ((csv.QUOTE_ALL, "\r\n"), (csv.QUOTE_MINIMAL, "\n"),
           (csv.QUOTE_ALL, "\n"), (csv.QUOTE_MINIMAL, "\r\n"))


def render(names, body, delimiter, style):
    out = io.StringIO(newline="")
    writer = csv.writer(out, delimiter=delimiter, quoting=style[0], lineterminator=style[1])
    writer.writerow(names)
    writer.writerows(body)
    return out.getvalue()


def reorder(fixture, target):
    """Move header and cells together, only for an exact one-to-one permutation."""
    source, body = fixture
    positions = {name: i for i, name in enumerate(source)}
    require(len(positions) == len(source) == len(target) and positions.keys() == set(target),
            "different table columns")
    order = [positions[name] for name in target]
    return tuple(target), tuple(tuple(row[i] for i in order) for row in body)


def probes(doc, tool, field, names, delimiter):
    """Re-serialize two or three distinct positive fixtures, preserving their expected answers."""
    header = keys(names)
    if len(header) < 2 or not all(header) or len(set(header)) != len(header):
        return []
    cases = [case for case in doc["acceptance_tests"] if case["tool"] == tool["name"]]
    known = {case["input"][field] for case in cases if isinstance(case["input"].get(field), str)}
    checks, seen = [], set()
    for case in cases:
        sample = case["input"].get(field)
        if "expected" not in case or not isinstance(sample, str):
            continue
        fixture = text_fixture(sample, delimiter)
        if not fixture or set(fixture[0]) != set(header):
            continue
        _, body = reorder(fixture, header)
        if not body or body in seen:
            continue
        for style in FORMATS:
            variant = render(names, body, delimiter, style)
            if variant in known:
                continue
            try:
                contract.validate_value(tool["inputSchema"], {field: variant}, "probe")
            except ValueError:
                continue
            checks.append({"id": "table_" + str(len(checks) + 1), "input": {field: variant},
                           "expected": case["expected"]})
            known.add(variant)
            seen.add(body)
            break
        if len(checks) == 3:
            break
    return checks if len(checks) >= 2 else []


def text_fixture(value, delimiter):
    """Parse only a synthetic contract input. Header-only fixtures can occur in a pair."""
    if not isinstance(value, str) or not (delimiter in value or "\n" in value):
        return None
    try:
        reader = csv.reader(io.StringIO(value.removeprefix("\ufeff"), newline=""),
                            delimiter=delimiter, strict=True)
        names = keys(next(reader, ()))
        if not names or not all(names) or len(set(names)) != len(names):
            return None
        body = tuple(tuple(row) for row in reader)
        if all(len(row) == len(names) for row in body):
            return names, body
    except csv.Error:
        pass
    return None


def projection(source, target):
    """Preserve shared labels. Project other synthetic columns in a stable order."""
    if len(source) > len(target) or not set(source).intersection(target):
        return None
    positions = {key: i for i, key in enumerate(source)}
    # Project only synthetic cells. Extra columns keep the same values across uploads.
    remaining = (i for i, key in enumerate(source) if key not in target)
    positions.update(zip(sorted(set(target) - set(source)), remaining))
    return tuple(positions.get(key) for key in target)


def adapt_fixture(spec, sample, names, delimiter, style):
    """Exercise the same decoder as live input using only positive examples."""
    if spec["type"] == "string":
        fixture = text_fixture(sample, delimiter)
        require(fixture, "not a table fixture")
        header, body = fixture
        columns = projection(header, keys(names))
        require(columns, "incompatible table fixture")
        # Padding is constant across rows AND inputs. The MCP must still
        # return its original frozen answer with this new representation.
        require(len(body) * len(names) <= contract.LIMIT, "oversized projection")
        rows = (["0" if i is None else row[i] for i in columns] for row in body)
        value = render(names, rows, delimiter, style)
        require(len(value) <= contract.LIMIT, "oversized probe")
        return value, (header, body)

    fields = sealed.columns(names, spec["items"]["properties"])
    require(isinstance(sample, list) and all(set(row) == set(fields) for row in sample),
            "incomplete structured fixture")
    rows = ([row[f] if isinstance(row[f], str) else json.dumps(row[f]) for f in fields] for row in sample)
    data = render(names, rows, delimiter, style).encode()
    decoded = sealed.arguments(data, "csv" if delimiter == "," else "tsv", {"properties": {"x": spec}})["x"]
    require(contract.same(decoded, sample), "lossy table conversion")
    return decoded, sample


def joint_probes(tool, cases, assignment, tables):
    """Keep all inputs of a check together, including any cross-table relationships."""
    checks, seen = [], set()
    schema = tool["inputSchema"]
    props = schema["properties"]
    has_text = any(props[field]["type"] == "string" for field in assignment)
    for case in cases:
        if "expected" not in case or set(case["input"]) != set(assignment):
            continue
        for style in FORMATS:
            args, signature = {}, {}
            try:
                for field, index in assignment.items():
                    table = tables[index]
                    args[field], signature[field] = adapt_fixture(
                        props[field], case["input"][field], table.names, table.delimiter, style)
            except (ValueError, csv.Error, OverflowError):
                break
            try:
                contract.validate_value(schema, args, "probe")
            except ValueError:
                continue
            key = memory.sha(json.dumps(signature, sort_keys=True).encode())
            if key in seen:
                break
            if has_text and any(contract.same(args, stored["input"]) for stored in cases):
                continue
            if any(contract.same(args, check["input"]) for check in checks):
                break
            seen.add(key)
            checks.append({"id": "batch_" + str(len(checks) + 1), "input": args, "expected": case["expected"]})
            break
        if len(checks) == 3:
            break
    return checks if len(checks) >= 2 else []
