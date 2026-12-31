"""Frozen oracle for the integration bootstrap's distinct executable identity."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from automation import profile_distribution as dist
from authoring import memory, project
from test_bootstrap_profile import fixture, archive, sha, ARCH


def fake_full_kit():
    data = fixture()
    data["mcp-pack-v2"] = b"v2 launcher"
    data["mcp-pack-v2-r19"] = b"r19 launcher"
    guard = b"synthetic guarded dispatcher"
    notice = "licenses/python-profile-v2-NOTICE.md"
    data["portable/" + notice] = b"notice"
    profiles = {}
    for arch in dist.ARCHES:
        name = f"runtime-no-bdb-v2-{arch}.tar.gz"
        payload = archive({"python/bin/python3.12": b"runtime" + arch.encode(),
                           "python/lib/python3.12/dbm/__init__.py": guard}, "w:gz")
        data["portable/" + name] = payload
        profiles[arch] = {"filename": name, "sha256": sha(payload)}
        for variant in ("v2", "v2-r19"):
            data[f"portable/mcp-pack-bootstrap-{variant}-{arch}"] = (variant + arch).encode()
    data["portable/sources-v2.json"] = json.dumps({
        "pythonProfile": "no-berkeley-db-v2", "pythonProfileArchives": profiles,
        "guard": {"patchedSha256": sha(guard), "target": "python/lib/python3.12/dbm/__init__.py",
                  "notice": notice}}).encode()
    return data


def source_bytes(data, bad_mode=None):
    data = dict(data)
    data.pop(dist.SUMS, None)
    data[dist.SUMS] = "".join(f"{sha(v)}  {k.removeprefix('portable/')}\n"
                              for k, v in sorted(data.items()) if k.startswith("portable/")).encode()
    result=io.BytesIO()
    with tarfile.open(fileobj=result, mode="w") as t:
        for name,value in sorted(data.items()):
            item=tarfile.TarInfo(name); item.size=len(value)
            item.mode=0o755 if name.startswith(("mcp-pack", "portable/mcp-pack-")) and name!=bad_mode else 0o644
            t.addfile(item, io.BytesIO(value))
    return result.getvalue()


def distribute(data, profile, variant="legacy", bad_mode=None):
    result=io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(source_bytes(data,bad_mode)),mode="r:") as s, \
            tarfile.open(fileobj=result,mode="w") as o:
        dist.write_profile(s,o,"a"*40,profile,variant)
    return result.getvalue()


class IntegratedBootstrap(unittest.TestCase):
    def test_explicit_distribution_exact_exclusion_and_receipt(self):
        data=fake_full_kit()
        for profile,variant,selected,launcher in (
            ("no-berkeley-db-v1","legacy","v1","mcp-pack"),
            ("no-berkeley-db-v2","legacy","v2","mcp-pack-v2"),
            ("no-berkeley-db-v2","v2-r19","v2-r19","mcp-pack-v2-r19"),
        ):
            with self.subTest(profile=profile,variant=variant):
                result=distribute(data,profile,variant)
                self.assertEqual(result,distribute(data,profile,variant))
                with tarfile.open(fileobj=io.BytesIO(result),mode="r:") as t:
                    files={m.name:t.extractfile(m).read() for m in t if m.isfile()}
                    self.assertEqual(files["mcp-pack"],data[launcher])
                    self.assertEqual(set(data)-set(files),set(json.loads(files[dist.RECEIPT])["excluded"]))
                    for arch in dist.ARCHES:
                        for candidate in ("v1","v2","v2-r19"):
                            key=f"portable/mcp-pack-bootstrap-{candidate}-{arch}"
                            if selected==candidate:
                                self.assertEqual(files[key],data[key]); self.assertTrue(t.getmember(key).mode&0o111)
                            else:
                                self.assertNotIn(key,files)
                        self.assertEqual(files[f"portable/runtime-no-bdb-{profile[-2:]}-{arch}.tar.gz"],
                                         data[f"portable/runtime-no-bdb-{profile[-2:]}-{arch}.tar.gz"])
                    sums=dist.checksums(files[dist.SUMS])
                    self.assertEqual(set(sums),{k.removeprefix("portable/") for k in files if k.startswith("portable/") and k!=dist.SUMS})
                    self.assertTrue(all(sha(files["portable/"+k])==v for k,v in sums.items()))
                    receipt=json.loads(files[dist.RECEIPT])
                    self.assertEqual(receipt["runtimeProfile"],profile)
                    self.assertEqual(receipt.get("bootstrapVariant"),"v2-r19" if variant=="v2-r19" else None)
                    self.assertEqual(receipt["portableManifestSha256"],sha(files[dist.SUMS]))
                    self.assertEqual("mcp-pack-v2-r19" in files,variant=="v2-r19")
                    self.assertEqual("mcp-pack-v2" in files,selected=="v2")

    def test_wrong_profile_missing_or_nonexecutable_variant_rejected(self):
        data=fake_full_kit()
        with self.assertRaisesRegex(ValueError,"requires the v2 profile"):
            distribute(data,"no-berkeley-db-v1","v2-r19")
        name="portable/mcp-pack-bootstrap-v2-r19-amd64"
        with self.assertRaisesRegex(ValueError,"not executable"):
            distribute(data,"no-berkeley-db-v2","v2-r19",name)
        del data[name]
        with self.assertRaisesRegex(ValueError,"not executable"):
            distribute(data,"no-berkeley-db-v2","v2-r19")

    def test_historical_binary_and_runtime_identity_preserved(self):
        fixed={
            "mcp-pack-bootstrap-v2-amd64":"86e00f4948f2faaa2c9175013db33dc2c4c3999ac45226cb064f0bfecb9dbfd5",
            "mcp-pack-bootstrap-v2-arm64":"249572c7126a6bc7044d1657e5aa35fc8094504b5aed0ff81b573598011748dd",
            "runtime-no-bdb-v2-amd64.tar.gz":"4d11a42b4d3f1e532f71e253533ff87f70d5b1765078cfc3034ea071df3981cf",
            "runtime-no-bdb-v2-arm64.tar.gz":"d555038e5659f7a25d07929b0f84fc3228e2353921e8c7c51843a2f2d0515761",
        }
        sums=memory.checksums(project.KIT)
        for name,digest in fixed.items():
            self.assertEqual(sums[name],digest)
            self.assertEqual(memory.file_sha(project.KIT/name),digest)
        for arch in dist.ARCHES:
            name=f"mcp-pack-bootstrap-v2-r19-{arch}"
            self.assertEqual(memory.file_sha(project.KIT/name),sums[name])
            self.assertNotEqual(sums[name],sums[f"mcp-pack-bootstrap-v2-{arch}"])


@unittest.skipUnless(sys.platform=="linux" and ARCH,"requires native Linux")
class NativeIntegratedBootstrap(unittest.TestCase):
    def test_real_launcher_and_conflicting_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/"home").mkdir(); (root/"tmp").mkdir()
            env=dict(os.environ,HOME=str(root/"home"),TMPDIR=str(root/"tmp"),MCP_PACK_RUNTIME_PROFILE="no-berkeley-db-v1")
            exe=project.KIT/f"mcp-pack-bootstrap-v2-r19-{ARCH}"
            def call(*args):
                r=subprocess.run([str(exe),*args],cwd=root,env=env,text=True,capture_output=True,timeout=120)
                self.assertEqual(r.returncode,0,r.stderr[-2000:])
            call("init","demo"); call("build","demo","-o","bundle")
            bundle=root/"bundle"
            meta=json.loads((bundle/"manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["runtimeProfile"],"no-berkeley-db-v2")
            pinned=json.loads((project.KIT/"sources-v2.json").read_text(encoding="utf-8"))
            for arch in meta["architectures"]:
                self.assertEqual(memory.file_sha(bundle/"bin"/f"runtime-{arch}.tar.gz"),pinned["pythonProfileArchives"][arch]["sha256"])
                self.assertEqual(memory.file_sha(bundle/"bin"/f"client-{arch}"),memory.file_sha(project.KIT/f"mcp-pack-{arch}"))
            reply=subprocess.run(["sh",str(bundle/"mcp"),"call","echo",'{"text":"integrated"}'],cwd=root,env=env,text=True,capture_output=True,timeout=60)
            self.assertEqual(reply.returncode,0,reply.stderr[-2000:])
            self.assertEqual(json.loads(reply.stdout)["structuredContent"],{"text":"integrated"})
