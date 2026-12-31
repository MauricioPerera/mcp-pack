"""Build one private, synthetic fixture for both native CI runners; never publish."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zlib

SOURCE_COMMIT = "c5afd5e96f1b48534c44797eb252e2aeecd1bdad"
MEMBER_SHA = "cf456b8c2a2c0adda77ee4af1ae1914007d7394e6af20641ea0eb1b8e91182ff"
MANIFEST_SHA = "1296867c611dc197e4f14bc4596e6eb420b74c30f83530353ba404a591c526aa"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_content(archive):
    with tarfile.open(archive, "r:gz") as t:
        rows = [(m.name, m.mode, hashlib.sha256(t.extractfile(m).read()).hexdigest())
                for m in t if m.isfile()]
        assert len(rows) == 84
    data = json.dumps(sorted(rows), separators=(",", ":"), ensure_ascii=True).encode()
    assert hashlib.sha256(data).hexdigest() == MEMBER_SHA, "canonical source inventory mismatch"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    dest = args.output.resolve()
    assert subprocess.check_output(["git", "-C", str(repo), "rev-parse", SOURCE_COMMIT],
                                   text=True).strip() == SOURCE_COMMIT
    sys.path.insert(0, str(repo))
    from automation import profile_distribution as profile, standalone_distribution as stand
    dest.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="standalone-ci-build-") as work:
        tmp = Path(work)
        source = tmp/"profile.tar.gz"
        profile.build(SOURCE_COMMIT, source, repo=repo, selected="no-berkeley-db-v2", bootstrap="v2-r19")
        runtime = dest/"runtime.tar.gz"
        binding = stand.build_runtime(source, runtime, SOURCE_COMMIT)
        verify_content(runtime)
        assert binding["portableManifestSha256"] == MANIFEST_SHA
        assert stand.build_runtime(source, tmp/"runtime-replay.tar.gz", SOURCE_COMMIT) == binding
        assert sha(tmp/"runtime-replay.tar.gz") == sha(runtime)
        url = "https://example.invalid/mcp-pack-runtime-"+binding["archiveSha256"]+".tar.gz"
        zips = stand.build_packages(runtime, SOURCE_COMMIT, url, tmp/"zips")
        replay = stand.build_packages(runtime, SOURCE_COMMIT, url, tmp/"zips-replay")
        assert [sha(x) for x in zips] == [sha(x) for x in replay]
        for z in zips:
            shutil.copyfile(z, dest/z.name)
        binding.update(members=84, syntheticTransportOnly=True, fixtureUrl=url,
                       canonicalMemberSha=MEMBER_SHA, builderZlib=zlib.ZLIB_RUNTIME_VERSION,
                       packages=[dict(name=z.name,size=z.stat().st_size,sha256=sha(z)) for z in zips])
        (dest/"binding.json").write_text(json.dumps(binding,indent=2,sort_keys=True),encoding="utf-8")
        print(json.dumps(binding,indent=2))
        print("SAME_BUILDER_REPRODUCIBLE_CANONICAL_CONTENT_OK",flush=True)


if __name__ == "__main__":
    main()
