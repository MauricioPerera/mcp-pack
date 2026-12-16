"""Recognize a table carried as text from a pinned contract, without reading live rows."""
import csv
import io
import zipfile

from . import contract, memory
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


def probes(doc, tool, field, names, delimiter):
    """Re-serialize two or three distinct positive fixtures, preserving their expected answers."""
    header = keys(names)
    if len(header) < 2 or len(set(header)) != len(header):
        return []
    cases = [case for case in doc["acceptance_tests"] if case["tool"] == tool["name"]]
    known = {case["input"][field] for case in cases if isinstance(case["input"].get(field), str)}
    checks, seen = [], set()
    for case in cases:
        sample = case["input"].get(field)
        if "expected" not in case or not isinstance(sample, str):
            continue
        try:
            rows = csv.reader(io.StringIO(sample.removeprefix("\ufeff"), newline=""),
                              delimiter=delimiter, strict=True)
            if keys(next(rows, [])) != header:
                continue
            body = tuple(tuple(row) for row in rows)
        except csv.Error:
            continue
        if not body or body in seen or any(len(row) != len(names) for row in body):
            continue
        for quoting, newline in ((csv.QUOTE_ALL, "\r\n"), (csv.QUOTE_MINIMAL, "\n"),
                                 (csv.QUOTE_ALL, "\n"), (csv.QUOTE_MINIMAL, "\r\n")):
            out = io.StringIO(newline="")
            writer = csv.writer(out, delimiter=delimiter, quoting=quoting, lineterminator=newline)
            writer.writerow(names)
            writer.writerows(body)
            variant = out.getvalue()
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
