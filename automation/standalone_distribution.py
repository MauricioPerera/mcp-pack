"""Build and bind a private standalone runtime and downstream skill ZIPs."""
import gzip, hashlib, io, json
from pathlib import Path, PurePosixPath
import re, shutil, tarfile
from urllib.parse import urlsplit
from zipfile import ZipFile

from automation import profile_distribution as profile
from automation import skill

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "automation" / "standalone_prepare.sh.in"
COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
PROFILE = "no-berkeley-db-v2"
BOOTSTRAP = "v2-r19"
MAX_ARCHIVE = 512 * 1024 * 1024
MAX_EXPANDED = 1024 * 1024 * 1024
MAX_FILES = 10000
ROOT_FILES = {"LICENSE", "THIRD_PARTY_NOTICES.md", "SOURCE-PROVENANCE.md", "LEARN.md",
              "MEMORY.md", "AUTHORING.md", "AUTONOMY.md", "README.md", "DOT.md",
              "pack.py", "compat.py", "adapters.py", "mcp", "mcp-pack", "mcp-pack-v2-r19", "automation/tool_schemas.py",
              "automation/generated_identifiers.py", "automation/schema_paths.py", "automation/runtime_guard.py"}
REQUIRED = {"LICENSE", "THIRD_PARTY_NOTICES.md", "SOURCE-PROVENANCE.md", "LEARN.md", "README.md",
            "pack.py", "compat.py", "adapters.py", "mcp", "mcp-pack", "authoring/learning.py",
            "authoring/lookup.py", "authoring/gate.py", "authoring/sealed.py", "authoring/attachment.py",
            "authoring/table_probes.py", "authoring/multi_table.py", "authoring/routine_selection.py",
            "authoring/routines.py"}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def _path(name):
    if (not isinstance(name, str) or not name or "\\" in name or "\0" in name
            or name.startswith("/") or not re.fullmatch(r"[A-Za-z0-9._/-]+", name) or len(name) > 240):
        raise ValueError(f"unsafe archive path: {name!r}")
    path = PurePosixPath(name)
    if path.as_posix() != name or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"unsafe archive path: {name!r}")
    return name

def _read_tar(raw):
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_ARCHIVE:
        raise ValueError("archive exceeds size limit or is empty")
    result = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as source:
        for count, member in enumerate(source, 1):
            if count > MAX_FILES:
                raise ValueError("archive file count outside limits")
            name = _path(member.name)
            if name in result or not member.isfile():
                raise ValueError(f"duplicate or non-regular archive member: {name}")
            if member.mode not in (0o644, 0o664, 0o755, 0o775):
                raise ValueError(f"unsupported archive mode: {name}")
            if member.size < 0:
                raise ValueError("negative archive member size")
            total += member.size
            if total > MAX_EXPANDED:
                raise ValueError("expanded archive exceeds size limit")
            stream = source.extractfile(member)
            data = stream.read(member.size + 1) if stream else b""
            if len(data) != member.size:
                raise ValueError(f"truncated archive member: {name}")
            result[name] = (data, member.mode)
    if not result or any(str(parent) in result for name in result for parent in PurePosixPath(name).parents):
        raise ValueError("empty archive or file/directory conflict")
    return result

def _json(data, label):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate {label} key")
            obj[key] = value
        return obj
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid {label}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"invalid {label}")
    return value

def _manifest(raw):
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeError as exc:
        raise ValueError("invalid portable manifest encoding") from exc
    result = {}
    for line in lines:
        if len(line) < 67 or line[64:66] != "  ":
            raise ValueError("invalid portable manifest line")
        digest, name = line[:64], line[66:]
        _path("portable/" + name)
        if not SHA_RE.fullmatch(digest) or name in result or name == "SHA256SUMS":
            raise ValueError("invalid or duplicate portable manifest entry")
        result[name] = digest
    if not result:
        raise ValueError("empty portable manifest")
    return result
def _keep(name):
    return (name in ROOT_FILES or name.startswith("authoring/") and name.endswith(".py")
            or name.startswith("portable/") or name.startswith("docs/") and name.endswith(".md"))

def _verify_runtime(raw, commit, runtime_only=False):
    if not COMMIT_RE.fullmatch(commit or ""):
        raise ValueError("expected exact full Git commit")
    files = _read_tar(raw)
    if runtime_only and any(not _keep(n) and n != profile.RECEIPT for n in files):
        raise ValueError("unexpected file in standalone runtime")
    receipt_name = profile.RECEIPT
    if receipt_name not in files or profile.SUMS not in files:
        raise ValueError("profile receipt or portable manifest missing")
    receipt_bytes = files[receipt_name][0]
    receipt = _json(receipt_bytes, "profile receipt")
    expected = {"sourceCommit": commit, "runtimeProfile": PROFILE,
                "bootstrapVariant": BOOTSTRAP, "launcherSource": "mcp-pack-v2-r19"}
    if any(receipt.get(k) != v for k, v in expected.items()):
        raise ValueError("profile receipt identity mismatch")
    if (receipt.get("runtimeOnly") is not True if runtime_only else
            receipt.get("runtimeOnly") not in (None, False)):
        raise ValueError("runtime-only receipt identity mismatch")
    sums_raw = files[profile.SUMS][0]
    if receipt.get("portableManifestSha256") != sha(sums_raw):
        raise ValueError("profile portable manifest identity mismatch")
    sums = _manifest(sums_raw)
    portable = {name[len("portable/"):] for name in files if name.startswith("portable/")
                and name != profile.SUMS}
    if portable != set(sums):
        raise ValueError("portable inventory differs from manifest")
    for name, digest in sums.items():
        if sha(files["portable/" + name][0]) != digest:
            raise ValueError(f"portable checksum mismatch: {name}")
    excluded = receipt.get("excluded")
    if not isinstance(excluded, list) or len(excluded) != len(set(excluded)):
        raise ValueError("invalid profile exclusions")
    for name in excluded:
        _path(name)
        if name in files:
            raise ValueError("excluded path remains in profile archive")
    required_portable = {f"runtime-no-bdb-v2-{a}.tar.gz" for a in profile.ARCHES}
    required_portable |= {f"mcp-pack-bootstrap-v2-r19-{a}" for a in profile.ARCHES}
    required_portable |= {f"mcp-pack-{a}" for a in profile.ARCHES}
    if not required_portable <= set(sums):
        raise ValueError("required v2 runtime or r19 bootstrap missing")
    runtime_names = {n for n in sums if n.startswith("runtime-") and n.endswith(".tar.gz")}
    bootstrap_names = {n for n in sums if n.startswith("mcp-pack-bootstrap-")}
    if runtime_names != {f"runtime-no-bdb-v2-{a}.tar.gz" for a in profile.ARCHES}:
        raise ValueError("unexpected runtime archive in profile")
    if bootstrap_names != {f"mcp-pack-bootstrap-v2-r19-{a}" for a in profile.ARCHES}:
        raise ValueError("unexpected bootstrap in profile")
    for name in required_portable - {f"runtime-no-bdb-v2-{a}.tar.gz" for a in profile.ARCHES}:
        if not files["portable/" + name][1] & 0o111:
            raise ValueError(f"portable executable mode missing: {name}")
    metadata = _json(files["portable/sources-v2.json"][0], "v2 source metadata")
    guard = metadata.get("guard", {})
    if metadata.get("pythonProfile") != PROFILE or not isinstance(guard, dict):
        raise ValueError("v2 source metadata identity mismatch")
    guard_sha = guard.get("patchedSha256")
    if (guard.get("target") != "python/lib/python3.12/dbm/__init__.py"
            or guard.get("notice") not in sums or not SHA_RE.fullmatch(guard_sha or "")):
        raise ValueError("invalid v2 guard metadata")
    for arch in profile.ARCHES:
        name = f"runtime-no-bdb-v2-{arch}.tar.gz"
        record = metadata.get("pythonProfileArchives", {}).get(arch, {})
        if record.get("filename") != name or record.get("sha256") != sums[name]:
            raise ValueError("v2 runtime identity mismatch")
        profile.profile_archive(files["portable/" + name][0], guard_sha)
    root_exec = ("mcp-pack", "mcp-pack-v2-r19")
    for name in (*REQUIRED, *root_exec):
        if name not in files:
            raise ValueError(f"required runtime file missing: {name}")
    if files["mcp-pack"] != files["mcp-pack-v2-r19"]:
        raise ValueError("launcher identity differs from r19")
    if not all(files[n][1] & 0o111 for n in root_exec):
        raise ValueError("v2 launcher is not executable")
    return files, receipt, sums_raw

def _archive(files):
    raw = io.BytesIO()
    with gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0, compresslevel=6) as gz:
        with tarfile.open(fileobj=gz, mode="w|", format=tarfile.USTAR_FORMAT) as output:
            for name in sorted(files):
                data, mode = files[name]
                item = tarfile.TarInfo(name)
                item.size, item.mode = len(data), mode
                item.uid = item.gid = item.mtime = 0
                item.uname = item.gname = ""
                output.addfile(item, io.BytesIO(data))
    return raw.getvalue()

def build_runtime(profile_archive, destination, source_commit):
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise ValueError("destination already exists")
    with Path(profile_archive).open("rb") as stream:
        source = stream.read(MAX_ARCHIVE + 1)
    files, receipt, manifest = _verify_runtime(source, source_commit)
    keep = {n for n in files if _keep(n)}
    selected = {n: (files[n][0], files[n][1] & ~0o022) for n in keep}
    out_receipt = dict(receipt, runtimeOnly=True, standaloneExcluded=sorted(set(files) - keep - {profile.RECEIPT}))
    selected[profile.RECEIPT] = ((json.dumps(out_receipt, sort_keys=True, indent=2) + "\n").encode(), 0o644)
    archive = _archive(selected)
    if len(archive) > MAX_ARCHIVE:
        raise ValueError("runtime archive exceeds size limit")
    with destination.open("xb") as stream:
        stream.write(archive)
    return {"archiveSize": len(archive), "archiveSha256": sha(archive),
            "receiptSha256": sha(selected[profile.RECEIPT][0]),
            "portableManifestSha256": sha(manifest), "sourceCommit": source_commit,
            "runtimeProfile": PROFILE, "bootstrapVariant": BOOTSTRAP}

def _url(url, digest):
    name = f"mcp-pack-runtime-{digest}.tar.gz"
    if not isinstance(url, str):
        raise ValueError("invalid runtime URL")
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid runtime URL") from exc
    if (parsed.scheme != "https" or not host or parsed.netloc != host
            or not re.fullmatch(r"[A-Za-z0-9.-]+", host) or parsed.query or parsed.fragment
            or parsed.path != "/" + name or url != "https://" + host + "/" + name):
        raise ValueError("URL must be a digest-named, credential-free HTTPS URL")
    return name

def _script(binding, url):
    values = {"@@RUNTIME_URL@@": url,
              "@@ARCHIVE_SIZE@@": str(binding["archiveSize"]),
              "@@ARCHIVE_SHA256@@": binding["archiveSha256"],
              "@@RECEIPT_SHA256@@": binding["receiptSha256"],
              "@@MANIFEST_SHA256@@": binding["portableManifestSha256"],
              "@@SOURCE_COMMIT@@": binding["sourceCommit"]}
    text = TEMPLATE.read_text(encoding="utf-8")
    for token, value in values.items():
        text = text.replace(token, value)
    if "@@" in text:
        raise ValueError("unresolved standalone template binding")
    return text.encode("utf-8")

def _rewrite_zip(raw, script):
    source = ZipFile(io.BytesIO(raw), "r")
    out = io.BytesIO()
    seen = 0
    with source, ZipFile(out, "w") as target:
        target.comment = source.comment
        for info in source.infolist():
            data = source.read(info.filename)
            if info.filename.endswith("/scripts/prepare.sh"):
                data = script
                seen += 1
            elif info.filename.endswith(".md"):
                data = data.replace("El plugin independiente obtiene de GitHub la revisión pública fijada y comprueba su integridad.".encode(),
                                    "El plugin independiente descarga el runtime fijado por tamaño y SHA-256, sin clonar el repositorio.".encode())
                data = data.replace("La instalación independiente necesita leer el repositorio público `MauricioPerera/mcp-pack` en GitHub. El script comprueba la revisión fijada y los SHA-256 del runtime".encode(),
                                    "La instalación independiente descarga un único runtime fijado por tamaño y SHA-256. El script comprueba la revisión y los SHA-256 antes de usar el runtime".encode())
            target.writestr(info, data)
    if seen not in (1, 3):
        raise ValueError("unexpected historical prepare.sh entry count")
    return out.getvalue(), seen

def build_packages(runtime_archive, source_commit, url, output_dir):
    with Path(runtime_archive).open("rb") as stream:
        runtime = stream.read(MAX_ARCHIVE + 1)
    files, receipt, _ = _verify_runtime(runtime, source_commit, runtime_only=True)
    sums = files[profile.SUMS][0]
    binding = {"archiveSize": len(runtime), "archiveSha256": sha(runtime),
               "receiptSha256": sha(files[profile.RECEIPT][0]),
               "portableManifestSha256": sha(sums), "sourceCommit": source_commit,
               "runtimeProfile": PROFILE, "bootstrapVariant": BOOTSTRAP}
    _url(url, binding["archiveSha256"])
    output_dir = Path(output_dir)
    if output_dir.exists() or output_dir.is_symlink():
        raise ValueError("output directory already exists")
    script = _script(binding, url)
    packages = list(skill.packages())
    built = []
    total_scripts = 0
    for source_path, raw in packages:
        name = Path(source_path).name
        candidate, count = _rewrite_zip(raw, script)
        total_scripts += count
        built.append((name, candidate))
    if total_scripts != 4:
        raise ValueError("expected four identical prepare.sh entries")
    output_dir.mkdir()
    paths = []
    try:
        for name, data in built:
            path = output_dir / name
            with path.open("xb") as stream:
                stream.write(data)
            paths.append(path)
    except BaseException:
        shutil.rmtree(output_dir, ignore_errors=True)
        raise
    return paths
