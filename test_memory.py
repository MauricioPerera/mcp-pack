"""Private memory should be verifiable without importing or running the stored code."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch, Mock
import zipfile

from authoring import autonomy, contract, legacy_memory, memory, project
import pack


class Memory(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.kit = self.root / "kit"
        self.kit.mkdir()
        for file in memory.SHARED.values():
            (self.kit / file).write_bytes(("synthetic runtime " + file).encode())
        self.rehash(self.kit)
        # The migration test moves these exact bytes to the historical slots.
        with (self.kit / "SHA256SUMS").open("a", encoding="utf8", newline="\n") as sums:
            for arch in ("amd64", "arm64"):
                digest = memory.file_sha(self.kit / f"mcp-pack-{arch}")
                sums.write(f"{digest}  mcp-pack-legacy-{arch}\n")
        fake = patch.object(project, "KIT", self.kit)
        fake.start()
        self.addCleanup(fake.stop)
        self.store = self.root / "first"
        self.other = self.root / "second"
        self.bundle = self.fixture("demo")
        self.info = memory.identify(self.bundle, pack.verify_files)
        self.saved = memory.save(self.store, [self.info])
        self.index = Path(self.saved["index"])
        self.obj = Path(self.saved["objects"][0])
        self.entry = next(iter(memory.index(self.store).values()))

    def fixture(self, name):
        bundle = self.root / name
        with redirect_stdout(io.StringIO()):
            project.init(bundle / "bin")
        doc, digest = contract.load(bundle / "bin")
        impl = bundle / "bin/implementation.py"
        impl.write_bytes(b'raise AssertionError("Do not import stored code")\n')
        (bundle / "bin/AGENTS.md").rename(bundle / "AGENTS.md")
        for dest, src in memory.SHARED.items():
            (bundle / dest).write_bytes((self.kit / src).read_bytes())
        pack.write(bundle / "mcp", "exit 88", True)
        pack.save(bundle / "catalog.json", doc["tools"])
        pack.save(bundle / "manifest.json", dict(
            entry=name, adapter="python", script="server.py", architectures=["amd64", "arm64"],
            acceptanceTests=2, contractFormat=contract.FORMAT, contractSha256=digest,
            implementationSha256=memory.file_sha(impl)))
        self.rehash(bundle)
        return bundle

    def rehash(self, bundle):
        pack.write(bundle / "SHA256SUMS", "\n".join(f"{v}  {k}" for k, v in pack.checksums(bundle).items()))

    def test_no_runtime_or_real_input_and_exact_restore(self):
        (self.store / "private-input.json").write_text("DO-NOT-COPY")
        self.assertEqual(memory.save(self.store, [self.info]), self.saved)
        self.assertNotIn(b"DO-NOT-COPY", self.obj.read_bytes())
        self.assertNotIn(b"Do not import stored code", self.index.read_bytes())
        with zipfile.ZipFile(self.obj) as z:
            self.assertFalse(set(z.namelist()).intersection(memory.SHARED))
        restored = self.root / "recovered"
        result = memory.restore(self.entry, self.obj, restored, pack.verify_files)
        self.assertEqual(result["origin"], "memory")
        self.assertEqual(result["packageSha256"], self.info["packageSha256"])
        self.assertEqual(pack.checksums(restored), pack.checksums(self.bundle))

    def test_one_index_preserves_three_client_generations(self):
        # Upgrade the kit twice, saving the same tool after each upgrade.
        for version in ("legacy", "5e80bb2"):
            for arch in ("amd64", "arm64"):
                client = self.kit / f"mcp-pack-{arch}"
                client.rename(self.kit / f"mcp-pack-{version}-{arch}")
                client.write_bytes(f"next client after {version} for {arch}".encode())
                (self.bundle / "bin" / f"client-{arch}").write_bytes(client.read_bytes())
            self.rehash(self.kit)
            self.rehash(self.bundle)
            saved = memory.save(self.store, [memory.identify(self.bundle, pack.verify_files)])

        entries = memory.index(self.store)
        self.assertEqual(len(entries), 3)
        restored = []
        for key, entry in entries.items():
            obj = self.store / "memory" / memory.object_name(entry)
            item = memory.restore(entry, obj, self.root / key, pack.verify_files)
            self.assertEqual(item["packageSha256"], key)
            restored.append(item)
        copied = memory.save(self.other, restored)
        self.assertEqual(Path(copied["index"]).read_bytes(), Path(saved["index"]).read_bytes())
        for obj in map(Path, copied["objects"]):
            self.assertEqual(obj.read_bytes(), (self.store / "memory" / obj.name).read_bytes())

    def test_idempotent_merge_of_disjoint_clouds(self):
        second = memory.identify(self.fixture("demo-two"), pack.verify_files)
        saved = memory.save(self.other, [second])
        new = self.root / "new"
        combined = memory.import_files(new, [self.index, Path(saved["index"]), self.index])
        self.assertEqual(combined["entries"], 2)
        self.assertEqual(memory.import_files(new, [self.index]), combined)
        self.assertEqual(len(list(memory.inventory(new, [second]))), 1)
        self.assertFalse(any(x["available"] for x in memory.inventory(new, [])))

    def test_tampered_index_or_unreferenced_object(self):
        with self.assertRaisesRegex(ValueError, "matching index"):
            memory.import_files(self.other, [self.obj])
        self.index.write_bytes(self.index.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "index fingerprint"):
            memory.import_files(self.other, [self.index])
        self.assertFalse(self.other.exists())

    def test_stale_runtime_and_damaged_payload_stop_before_execution(self):
        (self.kit / "mcp-pack-arm64").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "incompatible kit"):
            memory.restore(self.entry, self.obj, self.root / "mismatch", pack.verify_files)
        with self.assertRaisesRegex(ValueError, "kit mismatch"):
            memory.save(self.store, [self.info])
        self.obj.write_bytes(self.obj.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "object fingerprint"):
            memory.import_files(self.other, [self.index, self.obj])
        self.assertFalse(self.other.exists())

    def test_metadata_must_match_the_actual_package(self):
        with self.assertRaisesRegex(ValueError, "index differs"):
            memory.restore(dict(self.entry, purpose="different"), self.obj,
                           self.root / "inconsistent", pack.verify_files)
        with self.assertRaisesRegex(ValueError, "package fingerprint"):
            memory.restore(dict(self.entry, packageSha256="0" * 64), self.obj,
                           self.root / "wrong", pack.verify_files)

    def test_selective_fetch_and_no_implicit_creation(self):
        memory.import_files(self.other, [self.index])
        opt = argparse.Namespace(store=self.other, action="auto", candidate=[], reuse_only=True,
                                 tool=None, contract_sha256=None, input=self.root / "unread",
                                 task=self.root / "task.json")
        build = Mock(side_effect=AssertionError("must never build"))
        task = {"kind": "local", "usage": "recurring", "goal": "Test",
                "checks": [{"id": "a", "input": {"text": "a"}, "expected": {"text": "a"}},
                           {"id": "b", "input": {"text": "b"}, "expected": {"text": "b"}}]}
        pack.save(opt.task, task)
        info = autonomy.run(opt, pack.verify_files, build)
        self.assertEqual(info["status"], "needs_objects")
        self.assertEqual(info["objects"], [self.obj.name])
        task["checks"][0]["input"] = {"other": 1}
        pack.save(opt.task, task)
        self.assertEqual(autonomy.run(opt, pack.verify_files, build)["status"], "no_match")
        self.assertFalse((self.other / "drafts").exists())
        self.assertFalse((self.other / "packages").exists())

    def test_nested_legacy_archives_unchanged_identity(self):
        tgz = self.root / "old.tar.gz"
        with tarfile.open(tgz, "w:gz") as tar:
            tar.add(self.bundle, arcname="backup/packages/" + self.info["packageSha256"])
        wrapper = self.root / "old.zip"
        with zipfile.ZipFile(wrapper, "w") as z:
            z.write(tgz, "my files/backup.tar.gz")
            z.writestr("my files/output.json", "do not retain")
        migrated = legacy_memory.migrate(self.other, [wrapper, self.bundle], pack.verify_files)
        self.assertEqual(migrated["indexSha256"], self.saved["indexSha256"])
        self.assertEqual(len(migrated["objects"]), 1)
        self.assertEqual(Path(migrated["objects"][0]).read_bytes(), self.obj.read_bytes())

    def test_unsafe_members_and_incomplete_sources(self):
        bad = self.root / "bad.zip"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("../bad/README.md", b"test")
        with self.assertRaisesRegex(ValueError, "unsafe archive"):
            legacy_memory.migrate(self.other, [bad], pack.verify_files)
        self.assertFalse((self.root / "bad").exists())
        link = self.root / "link.tar"
        with tarfile.open(link, "w") as tar:
            member = tarfile.TarInfo("alias")
            member.type = tarfile.SYMTYPE
            member.linkname = "elsewhere"
            tar.addfile(member)
        with self.assertRaisesRegex(ValueError, "unsupported TAR"):
            legacy_memory.migrate(self.other, [link], pack.verify_files)
        with self.assertRaisesRegex(ValueError, "no complete"):
            legacy_memory.migrate(self.other, [self.bundle / "bin"], pack.verify_files)

    def test_unknown_package_files_never_written_to_memory(self):
        (self.bundle / "input.json").write_text("real input")
        self.rehash(self.bundle)
        item = memory.identify(self.bundle, pack.verify_files)
        with self.assertRaisesRegex(ValueError, "unexpected package file"):
            memory.save(self.other, [item])
        self.assertFalse(self.other.exists())


if __name__ == "__main__":
    unittest.main()
