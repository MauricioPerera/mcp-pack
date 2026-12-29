"""Bounded dependency recovery for stdio startup. Never execute hints from stderr."""
from dataclasses import dataclass, asdict
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import threading


@dataclass(frozen=True)
class Change:
    package: str
    failed: str
    constraint: str
    evidence: str


def canonical(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def owner(directory, module):
    """Map an import name to exactly one installed wheel using its RECORD."""
    top = module.split(".")[0]
    matches = set()
    for dist in importlib.metadata.distributions(path=[str(directory)]):
        name = dist.metadata["Name"]
        if not name or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
            continue
        if any(f.parts and f.parts[0] in (top, top + ".py") for f in dist.files or ()):
            matches.add((canonical(name), dist.version))
    return next(iter(matches)) if len(matches) == 1 else None


def uv_pin(src, name):
    if not (src / "uv.lock").is_file():
        return None
    result = subprocess.run(
        ["uv", "export", "--project", src, "--frozen", "--no-dev", "--no-emit-project",
         "--no-hashes", "--no-annotate", "--no-header"],
        stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        return None
    pins = {v for key, v in re.findall(r"^([\w.-]+)==(\d+\.\d+(?:\.\d+)?)\s*$",
                                       result.stdout, re.MULTILINE)
            if canonical(key) == name}
    return next(iter(pins)) if len(pins) == 1 else None


def python_change(message, src, deps, requirements, previous):
    error = re.search(r"(?m)^ImportError: cannot import name '[\w]+' from '([\w.]+)'", message)
    if not error:
        error = re.search(r"(?m)^ModuleNotFoundError: No module named '(\w+\.[\w.]+)'", message)
    missing_handler = re.search(
        r"(?m)^AttributeError: 'Server' object has no attribute '(?:list_tools|call_tool|"
        r"list_resources|read_resource|list_prompts|get_prompt)'", message)
    if not error and not missing_handler:
        return None
    match = owner(deps, error[1] if error else "mcp")
    if not match:
        return None
    name, version = match
    if any(canonical(m[0]) == name for req in requirements
           if (m := re.match(r"[\w.-]+", req.strip()))):
        return None
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version):
        return None
    locked = uv_pin(src, name)
    if not error and (name != "mcp" or not locked):
        return None
    major = int(version.split(".")[0])
    if locked and locked != version:
        target = int(locked.split(".")[0])
        if name not in previous and target and target < major:
            return Change(name, version, f">={locked},<{target+1}", "uv.lock major")
        if previous.get(name) != "==" + locked:
            return Change(name, version, "==" + locked, "uv.lock exact")
    if not locked and major >= 2 and name not in previous:
        return Change(name, version, f">={major-1},<{major}", "previous major")
    return None


def node_change(message, src, versions, previous):
    error = re.search(r"(?m)^SyntaxError: The requested module ['\"]([^'\"]+)['\"] "
                      r"does not provide an export", message)
    if not error:
        error = re.search(r"ERR_PACKAGE_PATH_NOT_EXPORTED[^\n]*?/node_modules/"
                          r"((?:@[\w.-]+/)?[\w.-]+)/package\.json", message)
    if not error:
        return None
    name = re.match(r"((?:@[\w.-]+/)?[\w][\w.-]*)(?:/|$)", error[1])
    if not name or name[1] in previous:
        return None
    key = "node_modules/" + name[1]
    lock = src / "package-lock.json"
    if not versions.get(key) or not lock.is_file():
        return None
    packages = json.loads(lock.read_text(encoding="utf-8")).get("packages", {})
    pin = packages.get(key, {}).get("version")
    if not isinstance(pin, str) or not re.fullmatch(r"\d+\.\d+\.\d+", pin) or pin == versions[key]:
        return None
    return Change(name[1], versions[key], pin, "package-lock.json exact")


_diagnostic_lock = threading.Lock()


def diagnostic(text):
    """A stalled stderr must not hide a probe result or block interpreter shutdown."""
    stream = sys.stderr
    if not text or stream is None or not _diagnostic_lock.acquire(blocking=False):
        return

    def deliver():
        try:
            try:
                fd = stream.fileno()
            except (AttributeError, OSError):
                # In-memory streams used by embedders and tests have no descriptor.
                stream.write(text)
                return
            # Bypass buffered I/O so a blocked writer holds no Python stream lock
            # during shutdown. Limit outstanding writes to one per process.
            data = memoryview(text.encode(stream.encoding or "utf-8", errors="replace"))
            with os.fdopen(os.dup(fd), "wb", buffering=0) as output:
                while data:
                    written = output.write(data)
                    if not written:
                        break
                    data = data[written:]
        except (OSError, ValueError):
            pass
        finally:
            _diagnostic_lock.release()

    writer = threading.Thread(target=deliver, daemon=True)
    try:
        writer.start()
    except RuntimeError:
        _diagnostic_lock.release()
        return
    writer.join(timeout=0.5)


def resolve(opt, src, tmp, meta, kind, build_packages, discover):
    """Rebuild in fresh dependency directories. Only validated plans leave staging."""
    constraints = {}
    history = []
    while True:
        work = tmp / f"attempt-{len(history)}"
        work.mkdir()
        meta["dependencies"] = {}
        build_packages(work, constraints)
        try:
            catalog = discover()
        except subprocess.CalledProcessError as exc:
            if len(history) >= opt.retries or not exc.stderr:
                raise
            if kind == "python":
                change = python_change(exc.stderr, src, work / ("deps-" + opt.arch[0]) / "deps",
                                       opt.require, constraints)
            else:
                change = node_change(exc.stderr, src, meta["dependencies"][opt.arch[0]], constraints)
            if not change or any(c.package == change.package and c.constraint == change.constraint
                                 for c in history):
                raise
            constraints[change.package] = change.constraint
            history.append(change)
            diagnostic(f"Retry {len(history)}/{opt.retries}: {change.package} {change.failed} -> "
                       f"{change.constraint} ({change.evidence})\n")
            continue
        if history:
            meta["resolution"] = {"attempts": len(history) + 1, "changes": list(map(asdict, history))}
            print("Dependency recovery verified over stdio", flush=True)
        return catalog
