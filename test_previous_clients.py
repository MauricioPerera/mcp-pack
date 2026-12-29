"""Recover the exact clients shipped in fbec3c8 from the portable kit."""
from pathlib import Path
import unittest

from authoring import memory, project
import pack
import test_memory


PINS = {
    "amd64": "05df89e15370815bab118db12171232f02e95b1a862c5975414f0b4189bfa3e8",
    "arm64": "c0fcc620f7c70b0a07fc796c3a278e71d61f62948a87405dd865228acd8ac89d",
}


class PreviousClients(unittest.TestCase):
    def test_archived_bytes_and_architecture(self):
        sums = memory.checksums(project.KIT)
        for arch, digest in PINS.items():
            with self.subTest(arch=arch):
                path = memory.shared_file("bin/client-" + arch, digest, sums)
                self.assertEqual(path.name, f"mcp-pack-fbec3c8-{arch}")
                self.assertEqual(memory.file_sha(path), digest)
                other = "arm64" if arch == "amd64" else "amd64"
                with self.assertRaisesRegex(ValueError, "kit mismatch"):
                    memory.shared_file("bin/client-" + other, digest, sums)

    def test_restore_reexport_and_reject_modified_client(self):
        case = test_memory.Memory()
        self.addCleanup(case.doCleanups)
        case.setUp()
        for arch in PINS:
            live = case.kit / f"mcp-pack-{arch}"
            live.rename(case.kit / f"mcp-pack-fbec3c8-{arch}")
            live.write_bytes(f"new {arch}".encode())
        case.rehash(case.kit)
        item = memory.restore(case.entry, case.obj, case.root / "restored", pack.verify_files)
        self.assertEqual(item["packageSha256"], case.info["packageSha256"])
        again = memory.save(case.other, [item])
        self.assertEqual(case.index.read_bytes(), Path(again["index"]).read_bytes())
        self.assertEqual(case.obj.read_bytes(), Path(again["objects"][0]).read_bytes())
        (case.kit / "mcp-pack-fbec3c8-arm64").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "kit mismatch"):
            memory.restore(case.entry, case.obj, case.root / "rejected", pack.verify_files)
