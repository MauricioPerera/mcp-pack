#!/usr/bin/env bash
set -euo pipefail
cd /tmp
mkdir candidate
python3 -I /pack/automation/stage.py /incoming candidate
git init -q candidate
git -C candidate add -f -- .
git -C candidate -c user.name=Verification -c user.email=verify@example.invalid commit -qm "$REVISION"
time git clone --depth 1 file:///tmp/candidate bundle
cd bundle
git log -1 --oneline
test -s AGENTS.md
sha256sum --strict -c SHA256SUMS
python3 -I /pack/automation/verify_native.py . "$1" "$2"
sha256sum --quiet --strict -c SHA256SUMS
test -z "$(git status --porcelain --untracked-files=all)"
echo "PASS clean offline clone"
