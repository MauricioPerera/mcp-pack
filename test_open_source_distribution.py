"""Open-source notices stay separate and exact in distributable archives."""
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import types

import adapters
from authoring import contract, project
from automation import skill

ROOT = Path(__file__).resolve().parent
LICENSE = (ROOT / "LICENSE").read_bytes()
UPSTREAM = ROOT / "portable" / "licenses" / "python-build-standalone-20260602"


class OpenSourceDistribution(unittest.TestCase):
    def test_skill_and_plugin_archives_include_exact_project_license(self):
        outputs = dict(skill.packages())
        skill_zip = outputs[ROOT / "integrations" / "procesar-datos.zip"]
        plugin_zip = outputs[ROOT / "integrations" / "mcp-pack.zip"]
        with ZipFile(io.BytesIO(skill_zip)) as archive:
            self.assertEqual(archive.read("procesar-datos/LICENSE"), LICENSE)
        with ZipFile(io.BytesIO(plugin_zip)) as archive:
            self.assertEqual(archive.read("mcp-pack/LICENSE"), LICENSE)

    def test_project_prepare_copies_only_manifested_upstream_notices(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "project"
            source.mkdir()
            schema = {"type": "object", "properties": {"text": {"type": "string"}},
                      "required": ["text"], "additionalProperties": False}
            doc = {"format": contract.FORMAT, "name": "demo", "version": "1.0",
                   "purpose": "Synthetic project", "tools": [{"name": "echo", "description": "Echo",
                   "inputSchema": schema, "outputSchema": schema}],
                   "acceptance_tests": [{"id": "echo", "tool": "echo", "input": {"text": "x"},
                                         "expected": {"text": "x"}}]}
            (source / "capabilities.json").write_text(json.dumps(doc), encoding="utf-8")
            (source / "implementation.py").write_text("def call(tool, args): return args\n", encoding="utf-8")
            out = root / "bundle"
            (out / "bin").mkdir(parents=True)
            (out / "licenses").mkdir()
            opt = types.SimpleNamespace(adapter=None, package=None, require=None, arg=None, entry=None,
                                        contract_sha256=None, arch=["amd64"], license=None)
            project.prepare(source, out, {}, opt)
            expected = {Path(line.split("  ", 1)[1]).name for line in
                        (project.KIT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
                        if line.split("  ", 1)[1].startswith("licenses/python-build-standalone-20260602/")}
            copied = out / "licenses" / "python-build-standalone-20260602"
            self.assertEqual({path.name for path in copied.iterdir() if path.is_file()}, expected)
            for name in expected:
                self.assertEqual((copied / name).read_bytes(),
                                 (project.KIT / "licenses/python-build-standalone-20260602" / name).read_bytes())
            for name in ("Go-LICENSE", "Python-LICENSE"):
                self.assertEqual((out / "licenses" / name).read_bytes(),
                                 (project.KIT / "licenses" / name).read_bytes())


        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            tmp = root / "work"
            tmp.mkdir()
            out = root / "bundle"
            (out / "bin").mkdir(parents=True)
            licenses = out / "licenses"
            licenses.mkdir()
            for name, data in (("Go-LICENSE", b"go"), ("Python-LICENSE", b"python"),
                               ("SERVER-LICENSE", b"server")):
                (licenses / name).write_bytes(data)
            dep = licenses / "dependency" / "NOTICE"
            dep.parent.mkdir()
            dep.write_bytes(b"dependency")

            runtime = root / "python-runtime.tar.gz"
            with tarfile.open(runtime, "w:gz") as archive:
                for name, data, mode in (("python/bin/python3.12", b"python executable", 0o755),
                                         ("python/lib/python3.12/LICENSE.txt", b"upstream python", 0o644)):
                    item = tarfile.TarInfo(name)
                    item.size, item.mode = len(data), mode
                    archive.addfile(item, io.BytesIO(data))

            def fake_server(opt, src, work, arch, tar, constraints):
                data = b"entry"
                item = tarfile.TarInfo("entry.py")
                item.size = len(data)
                tar.addfile(item, io.BytesIO(data))
                return "demo", "entry.py", {"demo": "1.0"}

            opt = types.SimpleNamespace(cache=root / "cache", source="pypi:demo==1.0",
                                        entry="demo", license=None)
            meta = {}
            with patch.object(adapters, "runtime", return_value=(runtime, "pinned-url")), \
                 patch.object(adapters, "python_server", side_effect=fake_server):
                adapters.package(opt, root, tmp, out, meta, "amd64", "python", {})

            copied = licenses / "python-build-standalone-20260602"
            upstream_files = sorted(path for path in UPSTREAM.iterdir() if path.is_file())
            texts = [path for path in upstream_files if path.name != "sources.json"]
            self.assertEqual(len(texts), 20)
            self.assertEqual({p.name for p in copied.iterdir() if p.is_file()},
                             {p.name for p in upstream_files})
            for source in upstream_files:
                self.assertEqual((copied / source.name).read_bytes(), source.read_bytes())
            source_meta = json.loads((copied / "sources.json").read_text(encoding="utf-8"))
            self.assertEqual(source_meta["architectures"]["amd64"]["python_version"], "3.12.13")
            self.assertEqual(meta["runtimeVersion"], "3.12.13")
            self.assertEqual({name: (licenses / name).read_bytes() for name in
                              ("Go-LICENSE", "SERVER-LICENSE")},
                             {"Go-LICENSE": b"go", "SERVER-LICENSE": b"server"})
            self.assertEqual(dep.read_bytes(), b"dependency")
            self.assertEqual((out / "bin" / "runtime-amd64.tar.gz").is_file(), True)


if __name__ == "__main__":
    unittest.main()
