"""Standalone release oracle: only fixtures, no network or private inputs."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from zipfile import ZipFile

from automation import profile_distribution as dist
from test_bootstrap_r19 import fake_full_kit, source_bytes

COMMIT = "a" * 40
ROOT = Path(__file__).resolve().parent
URL_BASE = "https://example.invalid/"
PROFILE = "no-berkeley-db-v2"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def profile_bytes():
    data = fake_full_kit()
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "SOURCE-PROVENANCE.md", "LEARN.md",
                 "MEMORY.md", "AUTHORING.md", "AUTONOMY.md", "README.md", "DOT.md",
                 "pack.py", "compat.py", "adapters.py", "mcp"):
        data[name] = b"fixture"
    for path in sorted((ROOT / "authoring").glob("*.py")):
        data["authoring/" + path.name] = b"fixture"
    data["integrations/mcp-pack.zip"] = b"old plugin"
    data["integrations/procesar-datos.zip"] = b"old standalone"
    data[".agents/skills/procesar-datos/scripts/prepare.sh"] = b"old installer"
    data["mcp-pack-v2-r19"] = b'#!/bin/sh\nprintf "FIXTURE:%s\\n" "$*"\n'
    out = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(source_bytes(data)), mode="r:") as src, \
            tarfile.open(fileobj=out, mode="w:gz") as dst:
        dist.write_profile(src, dst, COMMIT, PROFILE, "v2-r19")
    return out.getvalue()


class Standalone(unittest.TestCase):
    def setUp(self):
        from automation import standalone_distribution as release
        self.release = release
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profile = self.root / "profile.tar.gz"
        self.profile.write_bytes(profile_bytes())

    def build(self, output="runtime.tar.gz"):
        dest = self.root / output
        binding = self.release.build_runtime(self.profile, dest, COMMIT)
        return dest, binding

    def packages(self):
        runtime, binding = self.build()
        url = URL_BASE + f"mcp-pack-runtime-{binding['archiveSha256']}.tar.gz"
        result = self.release.build_packages(runtime, COMMIT, url, self.root / "packages")
        return runtime, binding, url, result

    def test_runtime_deterministic_and_disjoint(self):
        runtime, binding = self.build()
        other, other_binding = self.build("second.tar.gz")
        self.assertEqual(runtime.read_bytes(), other.read_bytes())
        self.assertEqual(binding, other_binding)
        self.assertEqual(binding["sourceCommit"], COMMIT)
        self.assertEqual(binding["runtimeProfile"], PROFILE)
        self.assertEqual(binding["bootstrapVariant"], "v2-r19")
        self.assertEqual(binding["archiveSha256"], sha(runtime.read_bytes()))
        with tarfile.open(runtime, "r:gz") as t:
            files = {m.name for m in t}
            self.assertTrue(all(m.isfile() and m.name == str(Path(m.name).as_posix()) for m in t.getmembers()))
            self.assertFalse(any(n.startswith(("integrations/", ".agents/", "automation/", "site/")) or n.endswith(".zip") for n in files))
            self.assertIn("mcp-pack", files)
            self.assertIn("SOURCE-PROVENANCE.md", files)
            for arch in dist.ARCHES:
                self.assertIn(f"portable/runtime-no-bdb-v2-{arch}.tar.gz", files)
                self.assertIn(f"portable/mcp-pack-bootstrap-v2-r19-{arch}", files)
                self.assertNotIn(f"portable/runtime-{arch}.tar.gz", files)
                self.assertNotIn(f"portable/mcp-pack-bootstrap-v2-{arch}", files)
            receipt = json.load(t.extractfile(dist.RECEIPT))
            self.assertTrue(receipt["runtimeOnly"])
            self.assertEqual(receipt["sourceCommit"], COMMIT)
            self.assertEqual(receipt["portableManifestSha256"], sha(t.extractfile(dist.SUMS).read()))
            self.assertEqual(binding["receiptSha256"], sha(t.extractfile(dist.RECEIPT).read()))

    def test_invalid_source_commit_and_existing_destination_rejected(self):
        with self.assertRaises(ValueError):
            self.release.build_runtime(self.profile, self.root / "wrong.tar.gz", "b" * 40)
        self.assertFalse((self.root / "wrong.tar.gz").exists())
        dest, _ = self.build()
        saved = dest.read_bytes()
        with self.assertRaises((ValueError, FileExistsError)):
            self.release.build_runtime(self.profile, dest, COMMIT)
        self.assertEqual(dest.read_bytes(), saved)

    def test_all_four_scripts_share_binding_no_legacy_checkout(self):
        runtime, binding, url, result = self.packages()
        scripts=[]
        for path in result:
            with ZipFile(path) as z:
                for name in z.namelist():
                    if name.endswith("/scripts/prepare.sh"):
                        scripts.append(z.read(name))
                self.assertFalse(any(n.endswith(".tar.gz") for n in z.namelist()))
        self.assertEqual(len(scripts), 4)
        self.assertTrue(all(s == scripts[0] for s in scripts))
        for value in (url, binding["archiveSha256"], binding["receiptSha256"],
                      binding["portableManifestSha256"], str(binding["archiveSize"])):
            self.assertIn(value.encode(), scripts[0])
        self.assertNotIn(b"git fetch", scripts[0])
        self.assertNotIn(b"git init", scripts[0])
        self.assertNotIn(b"b6b31a2", scripts[0])
        self.assertNotIn(b"--location", scripts[0])

    def test_invalid_url_and_commit_do_not_create_packages(self):
        runtime, binding = self.build()
        name = f"mcp-pack-runtime-{binding['archiveSha256']}.tar.gz"
        for url in ("http://example.invalid/" + name, "https://example.invalid/wrong.tar.gz",
                    "https://a:b@example.invalid/" + name, "https://example.invalid/" + name + "?x=1",
                    "https://example.invalid/../" + name, "https://example.invalid/" + name + "#x"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.release.build_packages(runtime, COMMIT, url, self.root / "reject")
        self.assertFalse((self.root / "reject").exists())
        with self.assertRaises(ValueError):
            self.release.build_packages(runtime, "b"*40, URL_BASE + name, self.root / "reject")
        self.assertFalse((self.root / "reject").exists())

    @unittest.skipUnless(sys.platform == "linux", "requires native shell")
    def test_actual_shell_fixture_and_changed_bytes_no_fallback(self):
        runtime, binding, url, result = self.packages()
        zip_path = next(p for p in result if p.name == "procesar-datos.zip")
        script = self.root / "installed" / "scripts" / "prepare.sh"
        script.parent.mkdir(parents=True)
        with ZipFile(zip_path) as z:
            script.write_bytes(z.read("procesar-datos/scripts/prepare.sh"))
        binpath = self.root / "bin"
        binpath.mkdir()
        curl = binpath / "curl"
        curl.write_text("""#!/bin/sh
set -eu
out=
while [ "$#" -gt 0 ]; do
    if [ "$1" = --output ]; then shift; out=$1; fi
    shift
done
test -n "$out"
cp "$FIXTURE" "$out"
printf '%s' "${FIXTURE_HTTP:-200}"
""", encoding="utf-8")
        curl.chmod(0o755)
        (binpath / "git").write_text("#!/bin/sh\nexit 97\n")
        (binpath / "git").chmod(0o755)
        home = self.root / "home"
        home.mkdir()
        env = dict(os.environ, HOME=str(home), TMPDIR=str(self.root),
                   PATH=str(binpath) + ":" + os.environ["PATH"], FIXTURE=str(runtime))
        p = subprocess.run(["sh", str(script)], env=env, cwd=self.root,
                           input="", text=True, capture_output=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        workspace = Path(p.stdout.strip())
        self.assertTrue((workspace / "mcp-pack" / "pack.py").is_file())
        self.assertFalse((workspace / "mcp-pack" / "integrations").exists())
        q = subprocess.run(["sh", str(script), "--lookup", "LP1-"+"a"*32],
                           env=env, cwd=self.root, input="fixture",
                           text=True, capture_output=True, timeout=60)
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertIn("FIXTURE:learn --lookup - --batch LP1-", q.stdout)
        changed = self.root / "changed.tar.gz"
        changed.write_bytes(runtime.read_bytes() + b"x")
        for bad in (dict(env, FIXTURE=str(changed)), dict(env, FIXTURE_HTTP="302")):
            p = subprocess.run(["sh", str(script)], env=bad, cwd=self.root,
                               input="", text=True, capture_output=True, timeout=60)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(p.stdout, "")
        self.assertEqual(list(home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
