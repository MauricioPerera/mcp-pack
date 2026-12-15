#!/bin/bash
# Exercise autonomous decisions in separate client processes, offline and without host tools.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
[[ "$(awk -F: 'NR > 2 {gsub(/ /,"",$1); print $1}' /proc/net/dev)" = lo ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export HOME="$work/home" TMPDIR="$work/tmp"
mkdir "$HOME" "$TMPDIR" minimal
for util in sh dirname uname; do ln -s "$(command -v "$util")" "minimal/$util"; done
kit() { PATH="$work/minimal" sh "$root/mcp-pack" "$@" --store "$work/local library"; }
reject() {
    if result=$(kit "$@"); then
        echo "Unexpected success for $1" >&2
        exit 1
    fi
    echo "$result"
    [[ "$result" = *'"ok": false'* ]]
}
decision() {
    result=$(kit auto "$@") || { echo "$result" >&2; exit 1; }
    echo "$result"
}
echo '{"goal":"Summarize a note.","kind":"judgment","usage":"once"}' > note.json
decision note.json --input missing.json
[[ "$result" = *'"decision": "direct"'* && ! -e "local library" ]]
echo '{"goal":"Look up a live shipment.","kind":"external","usage":"shared"}' > external.json
decision external.json --input missing.json
[[ "$result" = *'"decision": "defer"'* && ! -e "local library" ]]

cat > task.json <<'JSON'
{"goal":"Count boxes of six for each dispatch.","kind":"local","usage":"recurring","checks":[
 {"id":"exact","input":{"units":6},"expected":{"boxes":1}},
 {"id":"part","input":{"units":7},"expected":{"boxes":2}},
 {"id":"negative","input":{"units":-1},"expected_error":{"code":"invalid_input"}}
]}
JSON
decision task.json
[[ "$result" = *'"status": "needs_tool"'* && ! -e "local library" ]]
cat > spec.json <<'JSON'
{"name":"pack_units","description":"Boxes needed for groups of six.",
 "inputSchema":{"type":"object","properties":{"units":{"type":"integer","minimum":0}},"required":["units"],"additionalProperties":false},
 "outputSchema":{"type":"object","properties":{"boxes":{"type":"integer","minimum":0}},"required":["boxes"],"additionalProperties":false}}
JSON
decision task.json --tool spec.json
[[ "$result" = *'"status": "implement"'* && "$result" = *'"failed": 2'* ]]
pin=$(sed -n 's/.*"contractSha256": "\([0-9a-f]\{64\}\)".*/\1/p' <<<"$result")
[[ "$pin" =~ ^[0-9a-f]{64}$ ]]
drafts=("local library/drafts/"*)
src="$drafts"
[[ "$(sha256sum "$src/capabilities.json" | cut -d' ' -f1)" = "$pin" ]]
echo 'def call(tool, args): return {"boxes": 1}' > "$src/implementation.py"
reject auto task.json --contract-sha256 "$pin"
[[ "$result" = *'"status": "repair"'* && ! -e "local library/packages" ]]
echo 'def call(tool, args): return {"boxes": (args["units"] + 5) // 6}' > "$src/implementation.py"
echo '{"units":73}' > lot.json
decision task.json --contract-sha256 "$pin" --input lot.json
[[ "$result" = *'"decision": "create"'* && "$result" = *'"status": "used"'* ]]
[[ "$result" = *'"structuredContent": {"boxes": 13}'* ]]
packages=("local library/packages/"*)
pkg="$packages"
(cd "$pkg" && sha256sum --strict --quiet -c SHA256SUMS)
[[ "$(sha256sum "$pkg/bin/capabilities.json" | cut -d' ' -f1)" = "$pin" ]]
mv "local library/drafts" source-not-needed
kit inventory
cat > later.json <<'JSON'
{"goal":"How many cartons should we prepare?","kind":"local","usage":"once","checks":[
 {"id":"empty","input":{"units":0},"expected":{"boxes":0}},
 {"id":"split","input":{"units":13},"expected":{"boxes":3}}
]}
JSON
echo '{"units":38}' > lot.json
decision later.json --input lot.json
[[ "$result" = *'"decision": "reuse"'* && "$result" = *'"structuredContent": {"boxes": 7}'* ]]
[[ "$result" = *"$pin"* && ! -e "local library/drafts" ]]
[[ "$(ls -A "local library/packages" | wc -l)" -eq 1 ]]
# A different packing rule uses the same schemas, so a structural match alone is not enough.
sed 's/"boxes":3/"boxes":2/;s/"once"/"recurring"/' later.json > other.json
decision other.json --input never-sent.json
[[ "$result" = *'"different_behavior"'* && "$result" = *'"decision": "create"'* ]]
# A second valid tool with the same schema packs eight per box.
decision other.json --tool spec.json
other_pin=$(sed -n 's/.*"contractSha256": "\([0-9a-f]\{64\}\)".*/\1/p' <<<"$result")
[[ "$other_pin" =~ ^[0-9a-f]{64}$ && "$pin" != "$other_pin" ]]
other=("local library/drafts/"*)
echo 'def call(tool, args): return {"boxes": (args["units"] + 7) // 8}' > "$other/implementation.py"
decision other.json --contract-sha256 "$other_pin"
[[ "$result" = *'"status": "verified"'* ]]
sed 's/"units":13/"units":10/;s/"boxes":3/"boxes":2/' later.json > tied.json
decision tied.json --input never-sent.json
[[ "$result" = *'"status": "ambiguous"'* ]]
decision later.json --input lot.json
[[ "$result" = *'"decision": "reuse"'* && "$result" = *'"structuredContent": {"boxes": 7}'* ]]
[[ "$result" = *'"different_behavior"'* && "$result" = *"$pin"* ]]
# A trusted earlier bundle can be used on its own without importing it or installing anything.
result=$(PATH="$work/minimal" sh "$root/mcp-pack" auto later.json --store "$work/blank" \
    --candidate "$pkg" --input lot.json)
[[ "$result" = *'"decision": "reuse"'* && "$result" = *'"structuredContent": {"boxes": 7}'* ]]
[[ ! -e "$work/blank" ]]
printf '\n' >> "$pkg/bin/implementation.py"
reject auto later.json --input lot.json
[[ "$result" = *'Checksum mismatch'* ]]
[[ -z "$(ls -A "$TMPDIR")" ]]
echo "PASS $(uname -m) direct, defer, create, repair, verified call, reuse, ambiguity and integrity"
