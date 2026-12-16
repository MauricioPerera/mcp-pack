"""One private lookup per live learn call. Dot transports search pages, never credentials."""
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time

from . import contract, memory
from .contract import require


TTL = 30 * 60
LIMIT = 8 << 20
BATCH = re.compile(r"LP[12]-[0-9a-f]{32}")


def valid_name(name):
    return (isinstance(name, str) and name.startswith(memory.INDEX) and name.endswith(".json")
            and memory.DIGEST.fullmatch(name[len(memory.INDEX):-5]) is not None)


def parse(raw):
    """Accept files/search output or its metadata projection. Never log IDs or cursors."""
    require(len(raw) <= LIMIT, "oversized search response")
    pages = contract.loads(raw)
    if isinstance(pages, dict):
        pages = [pages]
    require(isinstance(pages, list) and 0 < len(pages) <= 1024, "expected private search pages")
    expected, seen, names = None, set(), set()
    for position, page in enumerate(pages):
        require(isinstance(page, dict) and page.get("isError", False) is False and "error" not in page,
                "private search failed")
        require((position == 0 or expected is not None) and page.get("cursor") == expected,
                "incomplete or out-of-order search pages")
        data = page.get("structuredContent", page)
        require(isinstance(data, dict) and data.get("api_tool_source") == "files/search"
                and data.get("external_connectors_accessed") is False and data.get("warnings") == []
                and isinstance(data.get("results"), list) and "next_cursor" in data
                and data.get("isError", False) is False and "error" not in data,
                "expected a complete private Library search")
        for item in data["results"]:
            require(isinstance(item, dict) and item.get("surface") == "library"
                    and isinstance(item.get("name"), str), "expected private file metadata")
            name = item["name"]
            if memory.INDEX not in name.lower():
                continue  # Library can also return partial matches.
            require(valid_name(name), "invalid private index name in search")
            names.add(name)
        expected = data["next_cursor"]
        if expected is not None:
            require(isinstance(expected, str) and expected and expected not in seen, "invalid search cursor")
            seen.add(expected)
    require(expected is None, "more search pages required")
    return len(pages), sorted(names)


def scope(folder, store):
    return memory.sha(os.fsencode(folder.resolve()) + b"\0" + os.fsencode(store.resolve()))


def refresh(folder, store, source, batch=None):
    path = folder / ".lookup-v1.json"
    # An unsuccessful refresh must never leave the preceding grant active.
    require(not path.is_symlink(), "linked lookup state")
    path.unlink(missing_ok=True)
    (folder / ".attachment-v1").unlink(missing_ok=True)
    raw = sys.stdin.buffer.read(LIMIT + 1) if source == Path("-") else memory.read(source, LIMIT)
    count, names = parse(raw)
    state = dict(id=secrets.token_hex(16), issued=int(time.time()), scope=scope(folder, store),
                 pages=count, indexes=names)
    if batch is not None:
        require(BATCH.fullmatch(batch), "invalid protected batch")
        require(names, "a protected batch requires at least one private index")
        state["batch"] = batch
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work) / "lookup"
        with tmp.open("xb") as f:
            f.write(json.dumps(state).encode())
        os.replace(tmp, path)


def current(folder, store):
    path = folder / ".lookup-v1.json"
    if not path.is_symlink() and not path.exists():
        return None
    state = contract.loads(memory.read(path, LIMIT))
    contract.fields(state, {"id", "issued", "scope", "pages", "indexes"}, {"batch"}, "lookup")
    if "batch" in state:
        require(isinstance(state["batch"], str) and BATCH.fullmatch(state["batch"]) and state["indexes"],
                "invalid protected batch")
    require(isinstance(state["id"], str) and re.fullmatch("[0-9a-f]{32}", state["id"])
            and type(state["issued"]) is int and type(state["pages"]) is int and state["pages"] > 0
            and isinstance(state["indexes"], list) and all(map(valid_name, state["indexes"])),
            "invalid lookup state")
    if state["scope"] != scope(folder, store) or not 0 <= time.time() - state["issued"] < TTL:
        return None
    return state


def proof(state, names):
    return {"source": "files/search" if state else "directory", "status": "pending",
            "id": state["id"] if state else secrets.token_hex(16), "pages": state["pages"] if state else 0,
            "snapshotSha256": memory.sha("\n".join(sorted(names)).encode())}


def claim(folder, store, state):
    """Exactly one process can rename this file. Check identity after claiming it."""
    path = folder / ".lookup-v1.json"
    require(state and current(folder, store) == state, "lookup expired, changed or already used")
    with tempfile.TemporaryDirectory(dir=folder) as work:
        claimed = Path(work) / "consumed"
        path.rename(claimed)
        require(state == contract.loads(memory.read(claimed, LIMIT)), "lookup changed during verification")
