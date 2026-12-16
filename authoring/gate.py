"""Host-side batch handoff. Run the sender outside the agent's filesystem and identity."""
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import sys
import threading
import time

from . import lookup, memory
from .contract import require


RECEIPT = re.compile(r"RC1-([0-9a-f]{32})-([0-9a-f]{64})")
DOMAIN = b"mcp-pack/private-index/v1\0"
MAX_DATA = 8 << 20


def inventory(folder):
    """Read and validate the index bytes, never implementation code or package ZIPs."""
    require(folder.is_dir() and not folder.is_symlink(), "private index directory unavailable")
    paths = sorted(p for p in folder.iterdir() if p.name.startswith(memory.INDEX) and p.suffix == ".json")
    require(paths, "a protected batch requires at least one trusted index")
    entries, names = {}, []
    digest = hashlib.sha256(DOMAIN)
    for path in paths:
        raw = memory.parse_index(path, entries)
        # Using a filename hash as the key would disclose it in the search results.
        digest.update(len(raw).to_bytes(8, "big"))
        digest.update(raw)
        names.append(path.name)
    require(entries, "empty private index")
    snapshot = memory.sha("\n".join(names).encode())
    return digest.digest(), snapshot


def tag(key, batch, identifier):
    return hmac.digest(key, (batch + "\n" + identifier).encode("ascii"), "sha256").hex()


def receipt(folder, proof, batch):
    require(proof["status"] == "ready" and proof["source"] == "files/search", "lookup not ready")
    key, snapshot = inventory(folder)
    require(snapshot == proof["snapshotSha256"], "index set changed during lookup")
    identifier = proof["id"]
    return f"RC1-{identifier}-{tag(key, batch, identifier)}"


def identity(info):
    require(stat.S_ISREG(info.st_mode), "expected a regular private input file")
    require(0 < info.st_size <= MAX_DATA, "expected nonempty input up to 8 MiB")
    # Windows exposes different creation/change timestamps for lstat and fstat.
    changed = None if os.name == "nt" else info.st_ctime_ns
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, changed


def read_bytes(path, expected, *, header_only=False):
    changed = "input changed during the handoff"
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb", buffering=0) as stream:
        require(identity(os.fstat(stream.fileno())) == expected, changed)
        # No buffered read-ahead into a data row when suggesting a table schema.
        raw = stream.readline(16385) if header_only else stream.read(MAX_DATA + 1)
        require(identity(os.fstat(stream.fileno())) == expected, changed)
    require(identity(path.lstat()) == expected, changed)
    if header_only:
        require(len(raw) <= 16384 and raw.endswith(b"\n"), "expected a single-line header up to 16 KiB")
    else:
        require(len(raw) == expected[2], changed)
    return raw


def read_payload(path, expected):
    raw = read_bytes(path, expected)
    require(b"\0" not in raw, "expected UTF-8 text")
    data = raw.decode("utf-8-sig")
    require(data, "empty text")
    return data


class Sender:
    """One live process holds the reference. Only this side ever receives a data path."""

    def __init__(self, library, path):
        require(not library.is_symlink(), "linked index directory")
        self.library = library.resolve()
        self.path = path.absolute()
        require(not self.path.resolve().is_relative_to(self.library),
                "keep the input outside private memory")
        self._expected = identity(self.path.lstat())  # metadata only
        self._key, self.snapshot = inventory(self.library)
        self.batch = "LP1-" + secrets.token_hex(16)
        self._started = time.time()
        self._until = time.monotonic() + lookup.TTL
        self._claim = threading.Lock()

    def challenge(self):
        return {"status": "sealed", "batch": self.batch, "expiresIn": lookup.TTL}

    def _check_time(self):
        require(time.monotonic() < self._until and 0 <= time.time() - self._started < lookup.TTL, "batch expired")

    def release(self, response):
        require(self._claim.acquire(blocking=False), "batch closed")
        # One attempt, including malformed or expired receipts. Never retry in place.
        match = RECEIPT.fullmatch(response)
        require(match, "invalid receipt")
        identifier, supplied = match.groups()
        require(hmac.compare_digest(supplied, tag(self._key, self.batch, identifier)), "wrong receipt")
        self._check_time()
        key, snapshot = inventory(self.library)
        require(snapshot == self.snapshot and hmac.compare_digest(key, self._key), "private memory changed")
        require(identity(self.path.lstat()) == self._expected, "input changed during the handoff")
        self._check_time()
        data = read_payload(self.path, self._expected)
        self._check_time()
        return {"ok": True, "status": "released", "batch": self.batch, "lookupId": identifier,
                "snapshotSha256": snapshot, "data": data}


def run(opt):
    if opt.seal:
        from . import sealed
        return sealed.emit(opt.library, opt.data)
    sender = Sender(opt.library, opt.data)
    print(json.dumps(sender.challenge()), flush=True)
    return sender.release(sys.stdin.buffer.readline(160).decode("ascii").rstrip("\r\n"))
