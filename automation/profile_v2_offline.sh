#!/bin/bash
# Run on an extracted profile-v2 artifact, with no network access.
variant=${1:-legacy}
case "$variant" in legacy|v2-r19) ;; *) echo "unknown bootstrap variant" >&2; exit 2 ;; esac
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
[[ "$(awk -F: 'NR > 2 {gsub(/ /,"",$1); print $1}' /proc/net/dev)" = lo ]]
for arch in amd64 arm64; do
    test ! -e "$root/portable/runtime-$arch.tar.gz"
    test ! -e "$root/portable/runtime-no-bdb-v1-$arch.tar.gz"
    test ! -e "$root/portable/mcp-pack-bootstrap-v1-$arch"
    if [[ "$variant" = v2-r19 ]]; then
        test -x "$root/portable/mcp-pack-bootstrap-v2-r19-$arch"
        test ! -e "$root/portable/mcp-pack-bootstrap-v1-$arch"
        test ! -e "$root/portable/mcp-pack-bootstrap-v2-$arch"
    else
        test -x "$root/portable/mcp-pack-bootstrap-v2-$arch"
        test ! -e "$root/portable/mcp-pack-bootstrap-v2-r19-$arch"
    fi
done
if [[ "$variant" = v2-r19 ]]; then
    test ! -e "$root/mcp-pack-v2"
    cmp "$root/mcp-pack" "$root/mcp-pack-v2-r19"
else
    test ! -e "$root/mcp-pack-v2-r19"
    cmp "$root/mcp-pack" "$root/mcp-pack-v2"
fi
python3 - "$root/PROFILE-DISTRIBUTION.json" "$variant" <<'PY'
import json,sys
r=json.load(open(sys.argv[1],encoding="utf-8"))
assert r["runtimeProfile"] == "no-berkeley-db-v2"
if sys.argv[2] == "v2-r19":
    assert r["bootstrapVariant"] == "v2-r19"
    assert r["launcherSource"] == "mcp-pack-v2-r19"
else:
    assert "bootstrapVariant" not in r
    assert r["launcherSource"] == "mcp-pack-v2"
PY
(cd "$root/portable" && sha256sum --strict -c SHA256SUMS)
bash "$root/automation/authoring.sh"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir home tmp
export HOME="$work/home" TMPDIR="$work/tmp"
kit() { sh "$root/mcp-pack" "$@"; }
kit init echo
kit build echo -o candidate
grep -q '"runtimeProfile": "no-berkeley-db-v2"' candidate/manifest.json
test -f candidate/licenses/python-profile-v2-NOTICE.md
kit init needs_ndbm
printf 'import dbm.ndbm\n\ndef call(tool, args): return args\n' > needs_ndbm/implementation.py
if kit build needs_ndbm -o rejected > negative.log 2>&1; then echo UNEXPECTED_NDBM_SUCCESS; exit 1; fi
test ! -e rejected
grep -i dbm negative.log
if [[ "$variant" = v2-r19 ]]; then
    echo PROFILE_V2_R19_ONLY_NATIVE_OK
else
    echo PROFILE_V2_ONLY_NATIVE_OK
fi
