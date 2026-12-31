"""Fail closed when NDBM data could be overwritten without _dbm.

This modifies only CPython's generic dbm dispatcher, not the data or backend
implementations. Direct dbm.dumb use is intentionally outside this guard.
"""
import gzip
import hashlib
import io
import tarfile

UPSTREAM_SHA256 = "389407b292f30c38a334599d2546ca1fea316b038a5252f985bbccfce6c8453b"
TARGET = "python/lib/python3.12/dbm/__init__.py"
ANCHOR = b"def open(file, flag='r', mode=0o666):\n"
INJECT = b'''def _reject_unavailable_ndbm(file):
    if ndbm is not None:
        return
    basename = os.fsencode(file)
    for suffix in (b".db", b".pag"):
        try:
            os.lstat(basename + suffix)
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise error[0]("cannot safely inspect NDBM marker %r: %s" %
                           (basename + suffix, exc)) from exc
        raise error[0]("NDBM marker %r exists but dbm.ndbm is unavailable; "
                       "use the historical runtime to access this database" %
                       (basename + suffix,))


'''


def patch_bytes(source):
    if hashlib.sha256(source).hexdigest() != UPSTREAM_SHA256:
        raise ValueError("unexpected upstream dbm/__init__.py SHA-256")
    if source.count(ANCHOR) != 1:
        raise ValueError("dbm open anchor must occur exactly once")
    updated = source.replace(ANCHOR, INJECT + ANCHOR, 1)
    call = b"    global _defaultmod\n"
    if updated.count(call) != 1:
        raise ValueError("dbm open insertion anchor must occur exactly once")
    updated = updated.replace(call, call + b"    _reject_unavailable_ndbm(file)\n", 1)
    # Preserve whichdb's distinction: known-risk markers are unrecognized, not absent.
    wanchor = b"    filename = os.fsencode(filename)\n"
    if updated.count(wanchor) != 1:
        raise ValueError("dbm whichdb anchor must occur exactly once")
    wguard = b'''    if ndbm is None:
        encoded = os.fsencode(filename)
        for suffix in (b".db", b".pag"):
            try:
                os.lstat(encoded + suffix)
            except FileNotFoundError:
                continue
            except OSError:
                return ""
            return ""

'''
    return updated.replace(wanchor, wanchor + wguard, 1)


def patch_archive(source_archive, destination):
    with tarfile.open(source_archive, "r:gz") as src:
        matches = [m for m in src.getmembers() if m.name == TARGET]
        if len(matches) != 1 or not matches[0].isfile():
            raise ValueError("pinned runtime must contain exactly one dbm dispatcher")
        patched = patch_bytes(src.extractfile(matches[0]).read())
        with destination.open("xb") as raw, gzip.GzipFile(filename="", fileobj=raw,
                mode="wb", mtime=0, compresslevel=6) as gz, tarfile.open(fileobj=gz, mode="w|") as dst:
            for member in src.getmembers():
                if not member.isfile():
                    raise ValueError("unexpected non-file runtime member")
                if member.name == TARGET:
                    member.size = len(patched)
                    dst.addfile(member, io.BytesIO(patched))
                else:
                    dst.addfile(member, src.extractfile(member))
    return hashlib.sha256(patched).hexdigest()
