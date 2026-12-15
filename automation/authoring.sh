#!/bin/bash
# Run in a private Linux network namespace. The harness prepares files and
# symlinks. The builder and the generated MCP only see three commands on PATH.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
arch=$(uname -m)
[[ "$(awk -F: 'NR > 2 {gsub(/ /,"",$1); print $1}' /proc/net/dev)" = lo ]]
echo "Offline Linux $arch"
(cd "$root/portable" && sha256sum --strict -c SHA256SUMS)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export HOME="$work/home" TMPDIR="$work/tmp"
mkdir "$HOME" "$TMPDIR" minimal
for util in sh dirname uname; do ln -s "$(command -v "$util")" "minimal/$util"; done
kit() { PATH="$work/minimal" sh "$root/mcp-pack" "$@"; }
mcp() { PATH="$work/minimal" sh "$work/final bundle/mcp" "$@"; }
reject() {
    if "$@"; then
        echo "Unexpected success for $1 $2" >&2
        exit 1
    fi
    echo "Expected rejection for $1 $2"
}
kit init invoice --language python
kit test invoice
cat > invoice/capabilities.json <<'JSON'
{
  "format": "mcp-pack/v1", "name": "invoice", "version": "1.0.0",
  "purpose": "Calculate an invoice in cents.",
  "tools": [{
    "name": "total", "description": "Sum amounts in cents, rejecting negative amounts.",
    "inputSchema": {
      "type": "object", "additionalProperties": false, "required": ["amounts"],
      "properties": {"amounts": {"type": "array", "items": {"type": "integer"}}}
    },
    "outputSchema": {
      "type": "object", "additionalProperties": false, "required": ["cents"],
      "properties": {"cents": {"type": "integer", "minimum": 0}}
    }
  }],
  "acceptance_tests": [
    {"id":"normal","tool":"total","input":{"amounts":[40,2]},"expected":{"cents":42}},
    {"id":"empty","tool":"total","input":{"amounts":[]},"expected":{"cents":0}},
    {"id":"invalid","tool":"total","input":{"amounts":[true]},"expected_error":{"code":"invalid_input"}},
    {"id":"negative","tool":"total","input":{"amounts":[-1]},"expected_error":{"code":"tool_error","message":"negative amount"}}
  ]
}
JSON
digest=$(kit validate invoice --digest)
[[ "$digest" =~ ^[0-9a-f]{64}$ ]]
pinned=(--contract-sha256 "$digest")
printf 'not part of the tool\n' >invoice/unused.txt
reject kit test invoice "${pinned[@]}"
reject kit build invoice -o partial "${pinned[@]}"
[[ ! -e partial ]]
cat > invoice/implementation.py <<'PY'
def call(tool, args):
    if any(n < 0 for n in args["amounts"]):
        raise ValueError("negative amount")
    return {"cents": sum(args["amounts"])}
PY
kit test invoice "${pinned[@]}"
kit build invoice -o candidate "${pinned[@]}"
mv candidate "final bundle"
mv invoice source-not-needed
kit verify "final bundle" "${pinned[@]}"
reject kit verify "final bundle" --contract-sha256 "$(printf '%064d' 0)"
printf '\n' >> source-not-needed/capabilities.json
reject kit test source-not-needed "${pinned[@]}"
[[ ! -e "final bundle/bin/unused.txt" ]]
[[ ! -e "final bundle/unused.txt" ]]
(cd "final bundle" && sha256sum --strict -c SHA256SUMS)
mcp test
[[ "$(mcp list)" = total ]]
mcp describe total
mcp accept
output=$(mcp call total '{"amounts":[70,12,8,1]}')
echo "$output"
[[ "$output" = *'"structuredContent":{"cents":91}'* ]]
reject mcp call total '{"amounts":[-1]}'
[[ -z "$(ls -A "$TMPDIR")" ]]
printf '\n' >> "final bundle/bin/implementation.py"
reject kit verify "final bundle" "${pinned[@]}"
echo "PASS $arch init, pinned contract, rejection, offline packaging, acceptance, unseen call and integrity"
