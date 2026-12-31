#!/bin/bash
# Run on the extracted profile-v2 artifact, with no network access.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
[[ "$(awk -F: 'NR > 2 {gsub(/ /,"",$1); print $1}' /proc/net/dev)" = lo ]]
for arch in amd64 arm64; do
    test ! -e "$root/portable/runtime-$arch.tar.gz"
    test ! -e "$root/portable/runtime-no-bdb-v1-$arch.tar.gz"
    test ! -e "$root/portable/mcp-pack-bootstrap-v1-$arch"
    test -x "$root/portable/mcp-pack-bootstrap-v2-$arch"
done
cmp "$root/mcp-pack" "$root/mcp-pack-v2"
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
echo PROFILE_V2_ONLY_NATIVE_OK
