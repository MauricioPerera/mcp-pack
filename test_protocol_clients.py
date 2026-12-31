"""Restore the exact Linux clients shipped at the start of the protocol update."""
from pathlib import Path
import unittest

from authoring import memory, project
import pack
import test_memory


PINS = {
    "amd64": "d0c9a447ef8c058037cb4c905576091b9eb7dfe5293235e345b59217938ead8c",
    "arm64": "6ef19a72d52834958bb5173bfc0c7dcdb2e131e3cf09edc21a782fb4081882df",
}


class ProtocolClients(unittest.TestCase):
    def test_original_clients_have_distinct_pinned_slots(self):
        sums = memory.checksums(project.KIT)
        for arch, digest in PINS.items():
            with self.subTest(arch=arch):
                path = memory.shared_file(f"bin/client-{arch}", digest, sums)
                self.assertEqual(path.name, f"mcp-pack-143a5fb-{arch}")
                self.assertEqual(memory.file_sha(path), digest)
                self.assertNotEqual(memory.file_sha(project.KIT / f"mcp-pack-{arch}"), digest)
                other = "arm64" if arch == "amd64" else "amd64"
                with self.assertRaisesRegex(ValueError, "kit mismatch"):
                    memory.shared_file(f"bin/client-{other}", digest, sums)
                with self.assertRaisesRegex(ValueError, "kit mismatch"):
                    memory.shared_file(f"bin/client-{arch}", digest, {**sums, path.name: "0" * 64})

    def test_six_generations_preserve_their_bytes_and_identity(self):
        fixture = test_memory.Memory()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        for revision in ("legacy", "5e80bb2", "f26a4e1", "fbec3c8", "143a5fb"):
            for arch in PINS:
                current = fixture.kit / f"mcp-pack-{arch}"
                current.rename(fixture.kit / f"mcp-pack-{revision}-{arch}")
                current.write_bytes(f"next {revision} {arch}".encode())
                (fixture.bundle / "bin" / f"client-{arch}").write_bytes(current.read_bytes())
            fixture.rehash(fixture.kit)
            fixture.rehash(fixture.bundle)
            saved = memory.save(fixture.store, [memory.identify(fixture.bundle, pack.verify_files)])

        entries = memory.index(fixture.store)
        self.assertEqual(len(entries), 6)
        recovered = []
        for key, entry in entries.items():
            obj = fixture.store / "memory" / memory.object_name(entry)
            item = memory.restore(entry, obj, fixture.root / key, pack.verify_files)
            self.assertEqual(item["packageSha256"], key)
            recovered.append(item)
        again = memory.save(fixture.other, recovered[::-1])
        self.assertEqual(Path(again["index"]).read_bytes(), Path(saved["index"]).read_bytes())
        for obj in map(Path, again["objects"]):
            self.assertEqual(obj.read_bytes(), (fixture.store / "memory" / obj.name).read_bytes())
        (fixture.kit / "mcp-pack-143a5fb-amd64").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "kit mismatch"):
            memory.save(fixture.root / "rejected", recovered)
