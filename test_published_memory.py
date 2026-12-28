"""Packages produced on main before the current rebuild must retain their IDs."""
from pathlib import Path
import unittest

from authoring import memory, project
import pack
import test_memory


PINS = {
    "amd64": "0fdee1b8e01e78cc653d5e5f7905889320a2e2c39b636e7e67bad649713d23bf",
    "arm64": "ea4dcf10eb39068e9562303211ecabff08d726f949f86d2b62fb3d514624d5c1",
}


class PublishedMemory(unittest.TestCase):
    def test_main_hashes_are_pinned_in_the_correct_architecture(self):
        sums = memory.checksums(project.KIT)
        for arch, digest in PINS.items():
            with self.subTest(arch=arch):
                path = memory.shared_file("bin/client-" + arch, digest, sums)
                self.assertEqual(path.name, "mcp-pack-f26a4e1-" + arch)
                self.assertEqual(memory.file_sha(path), digest)
                other = "amd64" if arch == "arm64" else "arm64"
                with self.assertRaises(ValueError):
                    memory.shared_file("bin/client-" + other, digest, sums)

    def test_four_generations_keep_both_clients_across_restore_and_export(self):
        fixture = test_memory.Memory()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        for revision in ("legacy", "5e80bb2", "f26a4e1"):
            for arch in PINS:
                path = fixture.kit / ("mcp-pack-" + arch)
                path.rename(fixture.kit / f"mcp-pack-{revision}-{arch}")
                path.write_bytes(f"client after {revision} {arch}".encode())
                (fixture.bundle / "bin" / ("client-" + arch)).write_bytes(path.read_bytes())
            fixture.rehash(fixture.kit)
            fixture.rehash(fixture.bundle)
            saved = memory.save(fixture.store, [memory.identify(fixture.bundle, pack.verify_files)])
        index = memory.index(fixture.store)
        self.assertEqual(len(index), 4)
        restored = []
        for key, entry in index.items():
            obj = fixture.store / "memory" / memory.object_name(entry)
            item = memory.restore(entry, obj, fixture.root / key, pack.verify_files)
            self.assertEqual(item["packageSha256"], key)
            restored.append(item)
        again = memory.save(fixture.other, restored[::-1])
        self.assertEqual(Path(again["index"]).read_bytes(), Path(saved["index"]).read_bytes())
        for obj in map(Path, again["objects"]):
            self.assertEqual(obj.read_bytes(), (fixture.store / "memory" / obj.name).read_bytes())
        published = fixture.kit / "mcp-pack-f26a4e1-amd64"
        published.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "kit mismatch"):
            memory.save(fixture.root / "rejected", restored)
