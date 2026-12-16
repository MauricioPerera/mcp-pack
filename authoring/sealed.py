"""LP2: deliver a ciphertext, and send the plaintext directly to a verified tool."""
import base64
import csv
import hmac
import io
import platform
import re
import secrets
import subprocess
import time
import unicodedata

from . import contract, gate, lookup, memory, project
from .contract import require


CONTEXT = b"mcp-pack/sealed/v2"
TOKEN = re.compile(r"(LP2-[0-9a-f]{32})\.([0-9]{10})\.(json|csv|tsv|txt)\.([A-Za-z0-9_-]+)")
LABEL = "Lote protegido "
LIMIT = 3 << 20


def derive(master, batch):
    """RFC 5869, SHA-256, exactly one 32-byte output block. Shared with WebCrypto."""
    prk = hmac.digest(bytes.fromhex(batch[4:]), master, "sha256")
    return hmac.digest(prk, CONTEXT + b"\x01", "sha256")


def crypt(mode, key, header, data):
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine())
    require(platform.system() == "Linux" and arch, "sealed batches require Linux AMD64 or ARM64")
    name = "lote-" + arch
    bridge = project.KIT / name
    sums = (project.KIT / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    require(bridge.is_file() and not bridge.is_symlink() and memory.file_sha(bridge) + "  " + name in sums,
            "verify the sealed batch client")
    aad = header.encode("ascii")
    process = subprocess.run([bridge, mode], input=key + bytes([len(aad)]) + aad + data,
                             capture_output=True, timeout=15, env={})
    require(process.returncode == 0 and process.stdout, "sealed batch authentication failed")
    return process.stdout


def encode(data):
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def emit(library, path):
    require(not path.resolve().is_relative_to(library.resolve()), "keep the input outside private memory")
    fmt = path.suffix[1:].lower()
    require(fmt in ("csv", "tsv", "json", "txt"), "expected CSV, TSV, JSON or TXT")
    key, _ = gate.inventory(library)
    expected = gate.identity(path.lstat())
    require(expected[2] <= contract.LIMIT, "sealed batch limit is 2 MiB")
    batch = "LP2-" + secrets.token_hex(16)
    header = f"{batch}.{int(time.time())}.{fmt}"
    data = gate.read_payload(path, expected).encode("utf-8")
    payload = encode(crypt("seal", derive(key, batch), header, data))
    return dict(ok=True, status="sealed", batch=batch, expiresIn=lookup.TTL, message=LABEL + header + "." + payload)


def words(text):
    plain = unicodedata.normalize("NFKD", text.casefold())
    return re.findall(r"[^\W_]+", "".join(c for c in plain if not unicodedata.combining(c)))


def columns(names, properties):
    keys, fields = [], set()
    for name in names:
        parts = words(name)
        exact = [field for field in properties if words(field) == parts]
        suffix = [field for field in properties if len(words(field)) == 1 and words(field) == parts[-1:]]
        matches = exact or suffix
        require(parts and len(matches) == 1 and matches[0] not in fields, "ambiguous table columns")
        keys.append(matches[0])
        fields.add(matches[0])
    return keys


def scalar(value, schema):
    kind = schema["type"]
    if kind == "string":
        return value
    if kind == "integer" and re.fullmatch(r"[+-]?[0-9]+", value.strip()):
        return int(value)
    require(kind in ("number", "boolean", "null"), "expected a scalar table value")
    return contract.loads(value)


def arguments(raw, fmt, schema):
    """Use exact JSON arguments, a single text field or an unambiguous table."""
    text = raw.decode("utf-8-sig")
    require(text and "\0" not in text, "empty or binary input")
    if fmt == "json":
        return contract.loads(text)
    props = schema["properties"]
    require(len(props) == 1, "use JSON arguments for a multi-field tool")
    (field, spec), = props.items()
    if spec["type"] == "string":
        return {field: text}
    require(fmt in ("csv", "tsv") and spec["type"] == "array" and spec["items"]["type"] == "object",
            "expected a table or text input")
    rows = csv.reader(io.StringIO(text, newline=""), delimiter="," if fmt == "csv" else "\t", strict=True)
    names = next(rows, [])
    require(names, "missing header")
    inner = spec["items"]["properties"]
    require(len(names) <= len(inner), "unexpected table columns")
    keys = columns(names, inner)
    items = []
    for row in rows:
        require(len(row) == len(keys), "uneven table rows")
        items.append({k: scalar(value, inner[k]) for k, value in zip(keys, row)})
    return {field: items}


def claim(store, batch):
    """Retain only an opaque replay marker in the private store, never data or filenames."""
    used = store / ".received"
    require(not used.is_symlink(), "linked receipt directory")
    used.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        (used / memory.sha(batch.encode("ascii"))).touch(mode=0o600, exist_ok=False)
    except FileExistsError:
        raise ValueError("batch already used in this store") from None


def consume(path, folder, store, proof, schema):
    require(proof["source"] == "files/search" and proof["status"] == "consumed", "lookup not consumed")
    token = memory.read(path, LIMIT).decode("ascii").strip().removeprefix(LABEL)
    match = TOKEN.fullmatch(token)
    require(match and match[1] == proof["batch"], "wrong or malformed sealed batch")
    batch, stamp, fmt, payload = match.groups()
    require(-60 <= time.time() - int(stamp) < lookup.TTL, "sealed batch expired or clock out of sync")
    data = base64.b64decode(payload + "=" * (-len(payload) % 4), altchars=b"-_", validate=True)
    require(28 < len(data) <= contract.LIMIT + 28 and encode(data) == payload, "invalid encrypted payload")
    master, snapshot = gate.inventory(folder)
    require(snapshot == proof["snapshotSha256"], "private indexes changed")
    claim(store, batch)
    plain = crypt("open", derive(master, batch), token.rsplit(".", 1)[0], data)
    try:
        args = arguments(plain, fmt, schema)
        contract.validate_value(schema, args, "sealed input")
    except (ValueError, csv.Error, RecursionError, OverflowError):
        raise ValueError("sealed input is incompatible with the verified schema") from None
    proof["envelopeSha256"] = memory.sha(token.encode("ascii"))
    return args
