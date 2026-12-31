"""Profile bootstrapper and profile-only distribution regression tests."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

from automation import profile_distribution as dist

ARCH = {"x86_64":"amd64", "aarch64":"arm64"}.get(platform.machine())
ROOT = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archive(data, mode="w"):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode=mode) as t:
        for name, value in sorted(data.items()):
            item = tarfile.TarInfo(name)
            item.size = len(value)
            item.mode = 0o755 if name.endswith("python3.12") or name.startswith("portable/mcp-pack-") else 0o644
            t.addfile(item, io.BytesIO(value))
    return stream.getvalue()


def fixture(include_dbm=False):
    data = {"LICENSE": b"project", "portable/licenses/legacy-notice": b"preserve", "mcp-pack": b"launcher"}
    profiles = {}
    for arch in dist.ARCHES:
        data[f"portable/runtime-{arch}.tar.gz"] = b"legacy runtime"
        name = f"runtime-no-bdb-v1-{arch}.tar.gz"
        runtime = {"python/bin/python3.12": b"runtime" + arch.encode()}
        if include_dbm:
            runtime["python/lib/python3.12/lib-dynload/_dbm.test.so"] = b"bad"
        content = archive(runtime, "w:gz")
        data["portable/" + name] = content
        profiles[arch] = {"filename": name, "sha256": sha(content)}
        data[f"portable/mcp-pack-bootstrap-v1-{arch}"] = b"bootstrap"
        data[f"portable/mcp-pack-{arch}"] = b"client"
    data[dist.SOURCES] = json.dumps({"pythonProfile": dist.PROFILE, "pythonProfileArchives": profiles}).encode()
    data[dist.SUMS] = "".join(f"{sha(v)}  {k.removeprefix('portable/')}\n" for k,v in sorted(data.items()) if k.startswith("portable/")).encode()
    return data


class Distribution(unittest.TestCase):
    def build(self, data):
        out = io.BytesIO()
        with tarfile.open(fileobj=io.BytesIO(archive(data)), mode="r:") as source, tarfile.open(fileobj=out, mode="w") as output:
            dist.write_profile(source, output, "a"*40)
        return out.getvalue()

    def test_only_legacy_runtime_files_omitted_and_manifest_rewritten(self):
        original = fixture()
        with tarfile.open(fileobj=io.BytesIO(self.build(original)), mode="r:") as t:
            actual = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
        expected=set(original)-{"portable/"+n for n in dist.LEGACY}
        self.assertEqual(set(actual), expected|{dist.RECEIPT})
        for name in expected-{dist.SUMS}:
            self.assertEqual(actual[name], original[name])
        sums=dist.checksums(actual[dist.SUMS])
        self.assertEqual(set(sums), {n.removeprefix("portable/") for n in expected if n.startswith("portable/") and n!=dist.SUMS})
        self.assertTrue(all(sha(actual["portable/"+n])==v for n,v in sums.items()))
        self.assertEqual(json.loads(actual[dist.RECEIPT])["portableManifestSha256"], sha(actual[dist.SUMS]))
        self.assertEqual(self.build(original), self.build(original))
        with tarfile.open(fileobj=io.BytesIO(self.build(original)), mode="r:") as t:
            for arch in dist.ARCHES:
                self.assertTrue(t.getmember(f"portable/mcp-pack-bootstrap-v1-{arch}").mode & 0o111)

    def test_corrupt_or_bdb_profile_rejected(self):
        broken=fixture()
        broken["portable/runtime-no-bdb-v1-amd64.tar.gz"]+=b"tampered"
        with self.assertRaisesRegex(ValueError,"checksum mismatch"):
            self.build(broken)
        with self.assertRaisesRegex(ValueError,"Berkeley DB extension"):
            self.build(fixture(include_dbm=True))


@unittest.skipUnless(sys.platform == "linux" and ARCH, "requires native Linux bootstrapper")
class NativeBootstrap(unittest.TestCase):
    def test_fixed_profile_even_if_legacy_available_or_binary_renamed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); kit=root/"portable"; kit.mkdir()
            name=f"mcp-pack-bootstrap-v1-{ARCH}"
            binary=kit/name
            shutil.copyfile(ROOT/"portable"/name,binary); binary.chmod(0o755)
            profile_name=f"runtime-no-bdb-v1-{ARCH}.tar.gz"
            payload=archive({"python/bin/python3.12": b"#!/bin/sh\nprintf 'PROFILE_OK\\n'\n"},"w:gz")
            legacy=archive({"python/bin/python3.12": b"#!/bin/sh\necho LEGACY_USED\n"},"w:gz")
            (kit/profile_name).write_bytes(payload)
            (kit/f"runtime-{ARCH}.tar.gz").write_bytes(legacy)
            metadata={"pythonProfile":dist.PROFILE,"pythonProfileArchives":{ARCH:{"filename":profile_name,"sha256":sha(payload)}}}
            def write_meta(value):
                raw=json.dumps(value).encode(); (kit/"sources.json").write_bytes(raw)
                (kit/"SHA256SUMS").write_text(f"{sha(raw)}  sources.json\n{sha(payload)}  {profile_name}\n{sha(legacy)}  runtime-{ARCH}.tar.gz\n",encoding="utf-8")
            write_meta(metadata)
            env=dict(os.environ,TMPDIR=str(root),HOME=str(root))
            def run(path=binary):
                return subprocess.run([str(path),"validate","demo"],env=env,text=True,capture_output=True,timeout=30)
            good=run(); self.assertEqual((good.returncode, good.stdout),(0,"PROFILE_OK\n"),good.stderr)
            renamed=kit/"renamed"; shutil.copyfile(binary,renamed);renamed.chmod(0o755)
            self.assertEqual(run(renamed).stdout,"PROFILE_OK\n")
            (kit/profile_name).unlink()
            bad=run();self.assertNotEqual(bad.returncode,0);self.assertNotIn("LEGACY_USED",bad.stdout)
            (kit/profile_name).write_bytes(payload)
            write_meta(dict(metadata,pythonProfile=None))
            self.assertNotEqual(run().returncode,0)
            write_meta(metadata)
            (kit/"sources.json").write_bytes(b"{}")
            self.assertNotEqual(run().returncode,0)
            self.assertFalse(list(root.glob("mcp-pack-builder-*")))


if __name__ == "__main__":
    unittest.main()
