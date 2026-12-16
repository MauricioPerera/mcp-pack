#!/bin/sh
# Print a private workspace with the layout expected by LEARN.md.
set -eu
umask 077
skill=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd -P)
work=$(mktemp -d)
repo=
case "$skill" in
    */.agents/skills/procesar-datos)
        candidate=$(CDPATH= cd -P "$skill/../../.." && pwd -P)
        if [ -f "$candidate/authoring/learning.py" ] || [ -f "$candidate/portable/SHA256SUMS" ]; then
            repo=$candidate
        fi ;;
esac

if [ -n "$repo" ]; then
    # Keep tasks, incoming memory and real inputs outside the checkout.
    ln -s "$repo" "$work/mcp-pack"
else
    # A standalone installation must not execute another project's copy from $PWD.
    rev=ee882c0681dc4adf367e6b7cb0355342cfb4c933
    git init -q "$work/mcp-pack"
    GIT_TERMINAL_PROMPT=0 git -C "$work/mcp-pack" fetch -q --depth=1 --no-tags \
        https://github.com/MauricioPerera/mcp-pack.git "$rev"
    git -C "$work/mcp-pack" checkout -q --detach FETCH_HEAD
    test "$(git -C "$work/mcp-pack" rev-parse HEAD)" = "$rev"
fi

test -f "$work/mcp-pack/mcp-pack"
test -f "$work/mcp-pack/LEARN.md"
test -f "$work/mcp-pack/authoring/learning.py"
(cd "$work/mcp-pack/portable" && sha256sum --strict --quiet -c SHA256SUMS)
printf '%s\n' "$work"
