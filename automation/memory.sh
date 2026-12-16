#!/bin/bash
# The caller transfers the index, then only the requested object, between independent runners.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$1
work=$2
[[ "$(awk -F: 'NR > 2 {gsub(/ /,"",$1); print $1}' /proc/net/dev)" = lo ]]
mkdir -p "$work"
cd "$work"
export HOME="$PWD/home" TMPDIR="$PWD/tmp"
if [[ "$stage" != restore ]]; then
  mkdir "$HOME" "$TMPDIR" minimal
  for util in sh dirname uname; do ln -s "$(command -v "$util")" "minimal/$util"; done
fi
kit() { PATH="$PWD/minimal" sh "$root/mcp-pack" "$@"; }
store="$HOME/.local/share/mcp-pack"
echo "Offline memory $stage on $(uname -m)"
case "$stage" in
save)
  mkdir exchange vault
  # The first entry comes from a legacy archive. Neither its runtime nor its name
  # is handed to the other runner as a selection hint.
  kit init legacy
  PATH="$PWD/minimal" sh "$root/mcp-pack" build legacy -o previous
  tar -czf previous.tar.gz previous
  kit learn --library "$work/vault" --migrate previous.tar.gz
  original=(vault/mcp-pack-memory-*.json)
  cat > task.json <<'JSON'
{"goal":"Return how many readings are above a threshold.","kind":"local","usage":"recurring","checks":[
 {"id":"above","input":{"values":[3,8,2],"threshold":4},"expected":{"count":1}},
 {"id":"edge","input":{"values":[5,4],"threshold":5},"expected":{"count":0}},
 {"id":"invalid","input":{},"expected_error":{"code":"invalid_input"}}]}
JSON
  cat > tool.json <<'JSON'
{"name":"count_above","description":"Count readings strictly above a threshold.",
 "inputSchema":{"type":"object","required":["values","threshold"],"additionalProperties":false,
   "properties":{"values":{"type":"array","items":{"type":"number"}},"threshold":{"type":"number"}}},
 "outputSchema":{"type":"object","properties":{"count":{"type":"integer"}},"required":["count"],"additionalProperties":false}}
JSON
  draft=$(kit learn task.json --library "$work/vault" --tool tool.json)
  pin=$(sed -n 's/.*"contractSha256": "\([0-9a-f]\{64\}\)".*/\1/p' <<<"$draft")
  [[ "$pin" =~ ^[0-9a-f]{64}$ ]]
  drafts=("$store"/drafts/*)
  printf '%s\n' 'def call(tool, args): return {"count": sum(x > args["threshold"] for x in args["values"])}' > "$drafts/implementation.py"
  echo '{"values":[1000007,0],"threshold":12345}' > actual.json
  result=$(kit learn task.json --library "$work/vault" --contract-sha256 "$pin" --input actual.json)
  echo "$result"
  [[ "$result" = *'"entries": 2'* && "$result" = *'"status": "used"'* ]]
  [[ "$result" = *'"persistence": {"status": "verified"'* ]]
  for index in vault/mcp-pack-memory-*.json; do
    if [[ "$index" != "$original" ]]; then cp "$index" exchange/; fi
  done
  cp vault/mcp-pack-object-*.zip exchange/
  files=(exchange/*)
  [[ ${#files[@]} = 3 ]]
  if grep -a -q '1000007' exchange/*; then exit 1; fi
  du -b exchange/*
  echo "PASS memory export $(uname -m) two synthetic entries, no actual data"
  ;;
select)
  empty=$(kit inventory)
  [[ "$empty" = *'"packages": []'* && "$empty" = *'"memory": []'* ]]
  files=(exchange/*)
  [[ ${#files[@]} = 1 ]]
  kit learn --library "$work/exchange"
  cat > fresh.json <<'JSON'
{"goal":"Which number of sensor values exceeded the limit?","kind":"local","usage":"once","checks":[
 {"id":"empty","input":{"values":[],"threshold":7},"expected":{"count":0}},
 {"id":"two","input":{"values":[5,8,6],"threshold":5},"expected":{"count":2}}]}
JSON
  result=$(kit learn fresh.json --library "$work/exchange" --input never-sent.json)
  echo "$result"
  [[ "$result" = *'"status": "needs_objects"'* ]]
  file=$(sed -n 's/.*"objects": \["\(mcp-pack-object-[a-f0-9]\{64\}\.zip\)"\].*/\1/p' <<<"$result")
  [[ "$file" =~ ^mcp-pack-object-[0-9a-f]{64}\.zip$ ]]
  [[ ! -e "$store/packages" && ! -e "$store/drafts" ]]
  echo "$file" > requested
  echo "PASS memory chose exactly one object from the index"
  ;;
restore)
  file=$(cat requested)
  [[ "$file" =~ ^mcp-pack-object-[0-9a-f]{64}\.zip$ ]]
  files=(exchange/*)
  [[ ${#files[@]} = 2 ]]
  mkdir corrupt
  cp "exchange/$file" "corrupt/$file"
  printf '\n' >> "corrupt/$file"
  if kit memory import "corrupt/$file"; then exit 1; fi
  [[ ! -e "$store/memory/$file" && ! -e "$store/packages" ]]
  sed 's/"count":2/"count":3/' fresh.json > wrong.json
  wrong=$(kit learn wrong.json --library "$work/exchange" --reuse-only --input never-sent.json)
  [[ "$wrong" = *"$file"* ]]
  [[ "$wrong" = *'"status": "no_match"'* && ! -e "$store/packages" ]]
  echo '{"values":[4,2,0,8,6,4,9,11],"threshold":4}' > real.json
  result=$(kit learn fresh.json --library "$work/exchange" --input real.json)
  echo "$result"
  [[ "$result" = *'"origin": "memory"'* && "$result" = *'"decision": "reuse"'* ]]
  [[ "$result" = *'"passed": 3'* && "$result" = *'"passed": 2'* && "$result" = *'"structuredContent": {"count": 4}'* ]]
  dest=("$store"/packages/*)
  [[ ${#dest[@]} = 1 && ! -e "$store/drafts" ]]
  (cd "$dest" && sha256sum --strict --quiet -c SHA256SUMS)
  id=$(sha256sum "$dest/SHA256SUMS" | cut -d' ' -f1)
  [[ "$id" = "$(basename "$dest")" && "$result" = *"$id"* ]]
  grep -q "$id" exchange/mcp-pack-memory-*.json
  cached=$(kit learn fresh.json --library "$work/exchange" --input real.json)
  [[ "$cached" = *'"origin": "local"'* && "$cached" = *"$id"* ]]
  [[ "$cached" = *'"persistence": {"status": "unchanged"'* ]]
  echo "PASS memory reuse $(uname -m) with verified original $id and a single object"
  ;;
*) exit 2 ;;
esac
