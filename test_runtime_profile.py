"""Synthetic tests for the versioned no-BDB runtime profile."""
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
import types
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import adapters
import pack
import prepare_portable
import test_memory
from authoring import memory, project


class RuntimeProfile(unittest.TestCase):
    def test_exact_elf_exclusion_preserves_other_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "upstream.tgz"
            members = {
                "python/bin/python3.12": b"python",
                "python/lib/python3.12/lib-dynload/_dbm.cpython-312-x86_64-linux-gnu.so": b"amd64 dbm",
                "python/lib/python3.12/lib-dynload/_dbm.cpython-312-aarch64-linux-gnu.so": b"arm dbm",
                "python/lib/python3.12/lib-dynload/unrelated.so": b"keep",
                "python/lib/python3.12/LICENSE.txt": b"license",
            }
            with tarfile.open(src, "w:gz") as t:
                for name, data in members.items():
                    info = tarfile.TarInfo(name); info.size = len(data); t.addfile(info, io.BytesIO(data))
            (root / "licenses").mkdir()
            for arch in ("amd64", "arm64", None):
                output = io.BytesIO()
                with tarfile.open(fileobj=output, mode="w:gz") as t:
                    adapters.add_runtime(t, "python", src, root / "licenses", arch)
                with tarfile.open(fileobj=io.BytesIO(output.getvalue()), mode="r:gz") as t:
                    actual = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
                self.assertNotIn("python/lib/python3.12/lib-dynload/_dbm.cpython-312-x86_64-linux-gnu.so", actual)
                self.assertNotIn("python/lib/python3.12/lib-dynload/_dbm.cpython-312-aarch64-linux-gnu.so", actual)
                self.assertEqual(actual["python/lib/python3.12/lib-dynload/unrelated.so"], b"keep")
                self.assertEqual(actual["python/bin/python3.12"], b"python")
            with self.assertRaisesRegex(ValueError, "Unknown Python runtime architecture"):
                with tarfile.open(fileobj=io.BytesIO(), mode="w:gz") as t:
                    adapters.add_runtime(t, "python", src, root / "licenses", "riscv")
    def test_runtime_restore_accepts_only_exact_same_arch_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp)
            old, new = b"old amd64", b"new amd64"
            (kit / "runtime-amd64.tar.gz").write_bytes(old)
            (kit / "runtime-no-bdb-v1-amd64.tar.gz").write_bytes(new)
            oldsha, newsha = hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest()
            with patch.object(project, "KIT", kit):
                self.assertEqual(memory.shared_file("bin/runtime-amd64.tar.gz", oldsha, {"runtime-amd64.tar.gz": oldsha}).read_bytes(), old)
                self.assertEqual(memory.shared_file("bin/runtime-amd64.tar.gz", newsha, {"runtime-no-bdb-v1-amd64.tar.gz": newsha}).read_bytes(), new)
                with self.assertRaises(ValueError):
                    memory.shared_file("bin/runtime-amd64.tar.gz", hashlib.sha256(b"wrong").hexdigest(), {"runtime-no-bdb-v1-amd64.tar.gz": newsha})
                with self.assertRaises(ValueError):
                    memory.shared_file("bin/runtime-amd64.tar.gz", newsha, {"runtime-no-bdb-v1-arm64.tar.gz": newsha})

    def test_historical_runtime_checksums_are_unchanged(self):
        sums = (project.KIT / "SHA256SUMS").read_text(encoding="utf-8")
        self.assertIn("fd60a0bee8edbc032c7033313fcd415745f857f97a02cce32ffa6ce3b2ae5aba  runtime-amd64.tar.gz", sums)
        self.assertIn("b2d57d06696f9bab2332cddb388ceb368f87f2bc559b200b1edfbe53dbe7c4e5  runtime-arm64.tar.gz", sums)

    def test_node_runtime_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "node.tgz"
            with tarfile.open(src, "w:gz") as t:
                for name, data in (("package/LICENSE", b"license"),
                                   ("package/bin/node", b"node"),
                                   ("package/README", b"ignore")):
                    adapters.add_bytes(t, name, data)
            out = io.BytesIO()
            with tarfile.open(fileobj=out, mode="w:gz") as t:
                adapters.add_runtime(t, "node", src, root, "amd64")
            with tarfile.open(fileobj=io.BytesIO(out.getvalue()), mode="r:gz") as t:
                self.assertEqual(t.getnames(), ["node"])
                self.assertEqual(t.extractfile("node").read(), b"node")
            self.assertEqual((root / "Node-LICENSE").read_bytes(), b"license")

    def test_project_profile_selection_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kit = root / "kit"
            kit.mkdir()
            (kit / "licenses").mkdir()
            for name, data in (("mcp-pack-amd64", b"client"),
                               ("runtime-amd64.tar.gz", b"old"),
                               ("runtime-no-bdb-v1-amd64.tar.gz", b"new"),
                               ("licenses/Go-LICENSE", b"go"),
                               ("licenses/Python-LICENSE", b"python")):
                (kit / name).write_bytes(data)
            tool = root / "tool"
            project.init(tool)
            opt = types.SimpleNamespace(adapter=None, package=None, require=None, arg=None,
                                        entry=None, contract_sha256=None, arch=["amd64"], license=None)
            base = {"go": "go1.26.4", "python": "3.12.13"}
            profile = dict(base, pythonProfile="no-berkeley-db-v1", pythonProfileArchives={
                "amd64": {"filename": "runtime-no-bdb-v1-amd64.tar.gz", "sha256": hashlib.sha256(b"new").hexdigest()}})

            def manifest(data):
                pack.save(kit / "sources.json", data)
                pack.write(kit / "SHA256SUMS", "\n".join(f"{v}  {k}" for k, v in pack.checksums(kit).items()))

            def prepare(name):
                out = root / name
                (out / "bin").mkdir(parents=True)
                (out / "licenses").mkdir()
                meta = {}
                with patch.object(project, "KIT", kit):
                    project.prepare(tool, out, meta, opt)
                return meta, (out / "bin/runtime-amd64.tar.gz").read_bytes()

            manifest(base)
            meta, runtime = prepare("legacy")
            self.assertNotIn("runtimeProfile", meta)
            self.assertEqual(runtime, b"old")
            manifest(profile)
            meta, runtime = prepare("profiled")
            self.assertEqual(meta["runtimeProfile"], "no-berkeley-db-v1")
            self.assertEqual(runtime, b"new")
            for i, invalid in enumerate((dict(base, pythonProfile=None),
                           dict(base, pythonProfile="unexpected"),
                           dict(base, pythonProfile="no-berkeley-db-v1", pythonProfileArchives=[]),
                           dict(profile, pythonProfileArchives={"amd64":{"filename":"runtime-amd64.tar.gz","sha256":hashlib.sha256(b"old").hexdigest()}}),
                           dict(profile, pythonProfileArchives={"amd64":{"filename":"runtime-no-bdb-v1-amd64.tar.gz","sha256":"0"*64}}))):
                with self.subTest(case=i):
                    manifest(invalid)
                    with self.assertRaises(ValueError):
                        prepare(f"invalid-{i}")
            manifest(profile)
            (kit / "runtime-no-bdb-v1-amd64.tar.gz").unlink()
            with self.assertRaisesRegex(ValueError, "profile unavailable"):
                prepare("missing")
            (kit / "runtime-no-bdb-v1-amd64.tar.gz").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                prepare("tampered")
            (kit / "runtime-no-bdb-v1-amd64.tar.gz").write_bytes(b"new")
            manifest(profile)
            pack.save(kit / "sources.json", base)
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                prepare("metadata-tampered")

    def test_two_runtime_generations_restore_exactly(self):
        fixture = test_memory.Memory()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        old_id = fixture.info["packageSha256"]
        ancient = {arch: (fixture.kit / f"runtime-{arch}.tar.gz").read_bytes()
                   for arch in ("amd64", "arm64")}
        for arch in ancient:
            fresh = f"new profile for {arch}".encode()
            (fixture.kit / f"runtime-no-bdb-v1-{arch}.tar.gz").write_bytes(fresh)
            (fixture.bundle / "bin" / f"runtime-{arch}.tar.gz").write_bytes(fresh)
        meta_path = fixture.bundle / "manifest.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        pack.save(meta_path, dict(meta, runtimeProfile="no-berkeley-db-v1"))
        fixture.rehash(fixture.kit)
        fixture.rehash(fixture.bundle)
        new = memory.identify(fixture.bundle, pack.verify_files)
        self.assertNotEqual(old_id, new["packageSha256"])
        memory.save(fixture.store, [new])
        entries = memory.index(fixture.store)
        self.assertEqual(set(entries), {old_id, new["packageSha256"]})
        restored = []
        for key, entry in entries.items():
            dest = fixture.root / key
            item = memory.restore(entry, fixture.store / "memory" / memory.object_name(entry), dest, pack.verify_files)
            self.assertEqual(item["packageSha256"], key)
            for arch, data in ancient.items():
                expected = data if key == old_id else f"new profile for {arch}".encode()
                self.assertEqual((dest / "bin" / f"runtime-{arch}.tar.gz").read_bytes(), expected)
            restored.append(item)
        again = memory.save(fixture.other, restored)
        self.assertEqual(len(again["objects"]), 2)
        self.assertEqual({Path(x).name for x in again["objects"]}, {memory.object_name(e) for e in entries.values()})

    def test_profiled_kit_retains_all_other_members_exactly(self):
        kit = project.KIT
        source = json.loads((kit / "sources.json").read_text(encoding="utf-8"))
        sums = memory.checksums(kit)
        self.assertEqual(source["pythonProfile"], "no-berkeley-db-v1")
        def inventory(path):
            with tarfile.open(path, "r:gz") as t:
                return {m.name: (m.type, m.mode, m.size, m.uid, m.gid, m.mtime,
                        hashlib.sha256(t.extractfile(m).read()).hexdigest()) for m in t if m.isfile()}
        for arch, cpu in (("amd64", "x86_64"), ("arm64", "aarch64")):
            with self.subTest(arch=arch):
                old = inventory(kit / f"runtime-{arch}.tar.gz")
                profile = source["pythonProfileArchives"][arch]
                path = kit / profile["filename"]
                self.assertEqual(profile["sha256"], sums[path.name])
                self.assertEqual(memory.file_sha(path), profile["sha256"])
                excluded = f"python/lib/python3.12/lib-dynload/_dbm.cpython-312-{cpu}-linux-gnu.so"
                self.assertIn(excluded, old)
                del old[excluded]
                self.assertEqual(inventory(path), old)

    def test_rebuild_preserves_older_profile_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kit = root / "kit"; kit.mkdir()
            notices = root / "licenses"; notices.mkdir()
            source = root / "upstream.tgz"
            def write_runtime(data):
                with tarfile.open(source, "w:gz") as t:
                    adapters.add_bytes(t, "python/bin/python3.12", data, True)
            write_runtime(b"first")
            first = prepare_portable.build_profile(kit, notices, source, "amd64")
            path = kit / first["filename"]
            original = path.read_bytes()
            self.assertEqual(prepare_portable.build_profile(kit, notices, source, "amd64"), first)
            write_runtime(b"second")
            with self.assertRaisesRegex(ValueError, "create a new version"):
                prepare_portable.build_profile(kit, notices, source, "amd64")
            self.assertEqual(path.read_bytes(), original)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "aarch64"),
                         "requires native Linux portable client")
    def test_native_builder_uses_profile_and_rejects_ndbm(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "home").mkdir(); (work / "tmp").mkdir()
            env = dict(os.environ, HOME=str(work / "home"), TMPDIR=str(work / "tmp"),
                       XDG_CONFIG_HOME=str(work / "home" / "config"), XDG_DATA_HOME=str(work / "home" / "data"),
                       XDG_STATE_HOME=str(work / "home" / "state"))
            def run(*args):
                return subprocess.run(["sh", str(project.ROOT / "mcp-pack"), *args], cwd=work,
                                      env=env, text=True, capture_output=True, timeout=120)
            def ok(*args):
                result = run(*args)
                self.assertEqual(result.returncode, 0, result.stderr[-2000:])
                return result
            ok("init", "good")
            ok("build", "good", "-o", "bundle")
            bundle = work / "bundle"
            meta = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["runtimeProfile"], "no-berkeley-db-v1")
            source = json.loads((project.KIT / "sources.json").read_text(encoding="utf-8"))
            for arch in meta["architectures"]:
                self.assertEqual(memory.file_sha(bundle / "bin" / f"runtime-{arch}.tar.gz"),
                                 source["pythonProfileArchives"][arch]["sha256"])
            reply = subprocess.run(["sh", str(bundle / "mcp"), "call", "echo", '{"text":"synthetic"}'],
                                   cwd=work, env=env, text=True, capture_output=True, timeout=60)
            self.assertEqual(reply.returncode, 0, reply.stderr[-2000:])
            self.assertEqual(json.loads(reply.stdout)["structuredContent"], {"text":"synthetic"})
            ok("init", "needs_ndbm")
            impl = work / "needs_ndbm" / "implementation.py"
            impl.write_text("import dbm.ndbm\n" + impl.read_text(encoding="utf-8"), encoding="utf-8")
            bad = run("build", "needs_ndbm", "-o", "bad_bundle")
            self.assertNotEqual(bad.returncode, 0)
            self.assertFalse((work / "bad_bundle").exists())
            self.assertIn("dbm", (bad.stdout + bad.stderr).lower())


if __name__ == "__main__":
    unittest.main()
