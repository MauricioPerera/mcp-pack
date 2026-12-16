"""One-time migration of earlier trusted portable packages, without running their code."""
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
import shutil
import stat
import tarfile
import tempfile
import zipfile

from . import memory
from .contract import require

LIMIT = 1 << 30


def member(name):
    path = PurePosixPath(name)
    require(not path.is_absolute() and ".." not in path.parts and "\\" not in name
            and ":" not in name and len(name) <= 1024, "unsafe archive member path")
    return path


@contextmanager
def members(path):
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            def items():
                for entry in archive.infolist():
                    name = member(entry.filename)
                    if not entry.is_dir():
                        require(stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG)
                                and not entry.flag_bits & 1, "unsupported ZIP member")
                        yield name, entry.file_size, entry
            yield items(), archive.open
    else:
        with tarfile.open(path, mode="r|*") as archive:
            def items():
                for entry in archive:
                    name = member(entry.name)
                    if not entry.isdir():
                        require(entry.isreg(), "unsupported TAR member")
                        yield name, entry.size, entry
            yield items(), archive.extractfile


def unpack(path, root, budget, nested=True):
    """Never call extractall. Write regular package files only inside a new private directory."""
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= LIMIT,
            "expected a ZIP or TAR archive of at most 1 GiB")
    with members(path) as (records, open_member):
        for name, size, record in records:
            budget[0] -= 1
            budget[1] -= size
            require(name.parts and 0 <= size <= 128 << 20 and min(budget) >= 0, "archive limit exceeded")
            short = "/".join(name.parts[-2:])
            package_file = (short in memory.SHARED or memory.allowed(short)
                            or name.name in memory.STATIC or "licenses" in name.parts)
            wrapped = nested and not package_file and name.name.lower().endswith((".zip", ".tar", ".tar.gz", ".tgz"))
            if not (package_file or wrapped):
                continue
            dest = root.joinpath(*name.parts)
            dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with open_member(record) as stream, dest.open("xb") as f:
                shutil.copyfileobj(stream, f)
            require(dest.stat().st_size == size, "incomplete archive member")
            if wrapped:
                folder = Path(tempfile.mkdtemp(dir=root))
                unpack(dest, folder, budget, nested=False)


def candidates(paths, verify_files):
    seen = set()
    for path in paths:
        require(not path.is_symlink(), "unexpected archive symlink")
        with tempfile.TemporaryDirectory() as scratch:
            root = path
            if not path.is_dir():
                root = Path(scratch)
                try:
                    unpack(path, root, [20000, LIMIT])
                except (tarfile.TarError, zipfile.BadZipFile, EOFError) as exc:
                    raise ValueError(f"invalid package archive: {path.name}") from exc
            found = False
            for contract in sorted(root.rglob("bin/capabilities.json")):
                package = contract.parent.parent
                if not (package / "SHA256SUMS").is_file():
                    continue
                found = True
                pin = package.name if package.parent.name == "packages" and memory.DIGEST.fullmatch(package.name) else None
                entry = memory.identify(package, verify_files, pin)
                if entry["packageSha256"] not in seen:
                    seen.add(entry["packageSha256"])
                    yield entry
            require(found, f"no complete portable package found in {path.name}")


def migrate(store, paths, verify_files):
    return memory.save(store, candidates(paths, verify_files))
