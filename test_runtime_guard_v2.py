import hashlib
import io
import json
import platform
import shutil
import subprocess
import sys
from unittest.mock import patch
import os
from pathlib import Path
import tempfile
import unittest
import tarfile

from automation.runtime_guard import patch_bytes, UPSTREAM_SHA256, TARGET
from automation import profile_distribution as dist
from authoring import memory, project
import pack
import test_memory

class RuntimeGuardTests(unittest.TestCase):
    def test_exact_pinned_source_and_unique_anchor(self):
        with tarfile.open("portable/runtime-no-bdb-v1-amd64.tar.gz", "r:gz") as archive:
            raw = archive.extractfile("python/lib/python3.12/dbm/__init__.py").read()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), UPSTREAM_SHA256)
        self.assertNotEqual(raw, patch_bytes(raw))
        with self.assertRaises(ValueError):
            patch_bytes(raw + b"\ndef open(file, flag=\'r\', mode=0o666):\n")

    def test_markers_fail_closed_without_writing(self):
        import dbm
        with tarfile.open("portable/runtime-no-bdb-v1-amd64.tar.gz", "r:gz") as archive:
            raw = archive.extractfile("python/lib/python3.12/dbm/__init__.py").read()
        namespace = {"__name__": "dbm", "__file__": "dbm/__init__.py"}
        exec(compile(patch_bytes(raw), "dbm/__init__.py", "exec"), namespace)
        namespace["ndbm"] = None
        with tempfile.TemporaryDirectory() as tmp:
            base = os.path.join(tmp, "fixture")
            for suffix in (".db", ".pag"):
                Path(base + suffix).write_bytes(b"fixture")
                before = {p.name: p.read_bytes() for p in Path(tmp).iterdir()}
                with self.assertRaises(Exception) as caught:
                    namespace["_reject_unavailable_ndbm"](base)
                self.assertIn("NDBM marker", str(caught.exception))
                self.assertEqual(before, {p.name: p.read_bytes() for p in Path(tmp).iterdir()})
                Path(base + suffix).unlink()
    def test_all_generic_modes_and_ambiguous_siblings_are_blocked(self):
        with tarfile.open(project.KIT / "runtime-no-bdb-v1-amd64.tar.gz", "r:gz") as archive:
            raw = archive.extractfile(TARGET).read()
        ns = {"__name__":"dbm", "__file__":"dbm/__init__.py"}
        exec(compile(patch_bytes(raw), "dbm/__init__.py", "exec"), ns)
        ns["ndbm"] = None
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "fixture"
            # Include the ambiguous sibling files produced by the old default-open behavior.
            for suffix in (".db", ".dir", ".dat"):
                (root / ("fixture"+suffix)).write_bytes(b"synthetic")
            before = {p.name:p.read_bytes() for p in root.iterdir()}
            self.assertEqual(ns["whichdb"](base), "")
            for flag in "rwcn":
                with self.subTest(flag=flag),self.assertRaisesRegex(ns["error"][0], "NDBM marker"):
                    ns["open"](os.fsencode(base), flag)
            self.assertEqual(before, {p.name:p.read_bytes() for p in root.iterdir()})
            with patch.object(ns["os"], "lstat", side_effect=PermissionError("synthetic denied")):
                with self.assertRaisesRegex(ns["error"][0], "cannot safely inspect"):
                    ns["open"](base, "c")

    def test_versioned_archives_only_dispatcher_changed(self):
        kit=project.KIT; meta=json.loads((kit/"sources-v2.json").read_text(encoding="utf-8"));sums=memory.checksums(kit)
        self.assertEqual(meta["pythonProfile"],"no-berkeley-db-v2")
        def inventory(p):
            with tarfile.open(p,"r:gz") as t:
                return {m.name:(m.type,m.mode,m.uid,m.gid,m.mtime,hashlib.sha256(t.extractfile(m).read()).hexdigest()) for m in t if m.isfile()}
        for arch in ("amd64","arm64"):
            old=inventory(kit/f"runtime-no-bdb-v1-{arch}.tar.gz"); filename=meta["pythonProfileArchives"][arch]["filename"]
            self.assertEqual(meta["pythonProfileArchives"][arch]["sha256"],sums[filename]); self.assertEqual(memory.file_sha(kit/filename),sums[filename])
            new=inventory(kit/filename)
            self.assertEqual(set(old),set(new))
            self.assertEqual({name for name in old if old[name]!=new[name]},{TARGET})
            self.assertEqual(new[TARGET][-1],meta["guard"]["patchedSha256"])
        self.assertEqual(memory.file_sha(kit/meta["guard"]["notice"]),sums[meta["guard"]["notice"]])

    def test_v2_digest_restore_and_no_cross_architecture(self):
        kit=project.KIT;sums=memory.checksums(kit)
        for arch,other in (("amd64","arm64"),("arm64","amd64")):
            for name in (f"runtime-{arch}.tar.gz", f"runtime-no-bdb-v1-{arch}.tar.gz",f"runtime-no-bdb-v2-{arch}.tar.gz"):
                self.assertEqual(memory.shared_file(f"bin/runtime-{arch}.tar.gz",sums[name],sums).name,name)
            with self.assertRaises(ValueError):
                memory.shared_file(f"bin/runtime-{arch}.tar.gz",sums[f"runtime-no-bdb-v2-{other}.tar.gz"],sums)


ARCH={"x86_64":"amd64","aarch64":"arm64"}.get(platform.machine())


@unittest.skipUnless(sys.platform=="linux" and ARCH,"requires native Linux CPython archives")
class NativeV2(unittest.TestCase):
    def test_legacy_shelf_never_replaced_and_new_shelf_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);old=root/"old";new=root/"v2";old.mkdir();new.mkdir()
            for dest,f in ((old,f"runtime-{ARCH}.tar.gz"),(new,f"runtime-no-bdb-v2-{ARCH}.tar.gz")):
                with tarfile.open(project.KIT/f,"r:gz") as t:
                    t.extractall(dest,filter="data")
            legacy=old/"python/bin/python3.12";clean=new/"python/bin/python3.12";orig=root/"original";orig.mkdir()
            env=dict(os.environ,HOME=str(root),TMPDIR=str(root))
            def run(exe,code,*args):
                result=subprocess.run([str(exe),"-I","-B","-c",code,*map(str,args)],env=env,text=True,capture_output=True,timeout=60)
                self.assertEqual(result.returncode,0,result.stderr[-2000:]);return result.stdout
            run(legacy,"import dbm.ndbm,shelve,sys; s=shelve.Shelf(dbm.ndbm.open(sys.argv[1],'n'));s['synthetic']=42;s.close();assert dbm.whichdb(sys.argv[1])=='dbm.ndbm';s=shelve.open(sys.argv[1],'r');assert s['synthetic']==42;s.close()",orig/"demo")
            base={p.name:p.read_bytes() for p in orig.iterdir()};self.assertIn("demo.db",base)
            guard="import dbm,shelve,sys; assert dbm.whichdb(sys.argv[1])=='';\ntry:\n s=shelve.open(sys.argv[1],sys.argv[2]);s.close()\nexcept dbm.error as e:\n assert 'NDBM marker' in str(e); print('GUARD_OK')\nelse:\n raise AssertionError('unexpected shelf open')"
            for flag in "rwcn":
                dest=root/("copy-"+flag);shutil.copytree(orig,dest)
                self.assertIn("GUARD_OK",run(clean,guard,dest/"demo",flag))
                self.assertEqual({p.name:p.read_bytes() for p in dest.iterdir()},base)
            self.assertEqual({p.name:p.read_bytes() for p in orig.iterdir()},base)
            run(clean,"import dbm,shelve,sys; s=shelve.open(sys.argv[1]);s['value']=7;s.close();assert dbm.whichdb(sys.argv[1])=='dbm.dumb';s=shelve.open(sys.argv[1],'r');assert s['value']==7;s.close()",root/"fresh")

    def test_v2_bootstrap_builds_v2_even_if_environment_requests_v1(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"home").mkdir();(root/"tmp").mkdir()
            env=dict(os.environ,HOME=str(root/"home"),TMPDIR=str(root/"tmp"),MCP_PACK_RUNTIME_PROFILE="no-berkeley-db-v1")
            # Execute the actual pinned v2 binary directly, with a conflicting incoming environment.
            exe=project.KIT/f"mcp-pack-bootstrap-v2-{ARCH}"
            def call(*args):
                r=subprocess.run([str(exe),*args],cwd=root,env=env,text=True,capture_output=True,timeout=120)
                self.assertEqual(r.returncode,0,r.stderr[-2000:]);return r
            call("init","demo");call("build","demo","-o","bundle")
            bundle=root/"bundle";meta=json.loads((bundle/"manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["runtimeProfile"],"no-berkeley-db-v2")
            source=json.loads((project.KIT/"sources-v2.json").read_text(encoding="utf-8"))
            for arch in meta["architectures"]:
                self.assertEqual(memory.file_sha(bundle/"bin"/f"runtime-{arch}.tar.gz"),source["pythonProfileArchives"][arch]["sha256"])
            self.assertEqual((bundle/"licenses/python-profile-v2-NOTICE.md").read_bytes(),(project.KIT/"licenses/python-profile-v2-NOTICE.md").read_bytes())
            reply=subprocess.run(["sh",str(bundle/"mcp"),"call","echo",'{"text":"guarded"}'],cwd=root,env=env,text=True,capture_output=True,timeout=60)
            self.assertEqual(reply.returncode,0,reply.stderr[-2000:]);self.assertEqual(json.loads(reply.stdout)["structuredContent"],{"text":"guarded"})


if __name__ == "__main__":
    unittest.main()
