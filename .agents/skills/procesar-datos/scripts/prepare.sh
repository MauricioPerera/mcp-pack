#!/bin/sh
# Print the private workspace or run the first inventory query there.
set -eu
umask 077
usage() {
    echo "Usage: sh scripts/prepare.sh [--lookup [LP1-...|LP2-...] | --learn [INDEX_NAME ...]]" >&2
    exit 2
}
learn=no
if [ "${1-}" = "--lookup" ]; then
    [ "$#" -le 2 ] || usage
    if [ "$#" -eq 2 ]; then
        case "$2" in LP1-*|LP2-*) nonce=${2#????} ;; *) usage ;; esac
        [ "${#nonce}" -eq 32 ] || usage
        case "$nonce" in *[!0123456789abcdef]*) usage ;; esac
    fi
    learn=lookup
elif [ "$#" -gt 0 ]; then
    [ "$1" = "--learn" ] || usage
    shift
    learn=yes
    for name do
        digest=${name#mcp-pack-memory-}
        digest=${digest%.json}
        [ "$name" = "mcp-pack-memory-$digest.json" ] && [ "${#digest}" -eq 64 ] || usage
        case "$digest" in *[!0123456789abcdef]*) usage ;; esac
    done
fi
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
    rev=b6b31a2b48609d9849472698fdc07855da4db7aa
    git init -q "$work/mcp-pack"
    # Public, read-only bootstrap. Never use a credential helper or inherited auth header.
    GIT_TERMINAL_PROMPT=0 git -C "$work/mcp-pack" -c credential.helper= -c http.extraHeader= fetch -q --depth=1 --no-tags \
        https://github.com/MauricioPerera/mcp-pack.git "$rev" </dev/null
    git -C "$work/mcp-pack" checkout -q --detach FETCH_HEAD
    test "$(git -C "$work/mcp-pack" rev-parse HEAD)" = "$rev"
fi

test -f "$work/mcp-pack/mcp-pack"
test -f "$work/mcp-pack/LEARN.md"
test -f "$work/mcp-pack/authoring/learning.py"
test -f "$work/mcp-pack/authoring/lookup.py"
test -f "$work/mcp-pack/authoring/gate.py"
test -f "$work/mcp-pack/authoring/sealed.py"
test -f "$work/mcp-pack/authoring/attachment.py"
test -f "$work/mcp-pack/authoring/table_probes.py"
test -f "$work/mcp-pack/authoring/multi_table.py"
test -f "$work/mcp-pack/authoring/routine_selection.py"
test -f "$work/mcp-pack/authoring/routines.py"
(cd "$work/mcp-pack/portable" && sha256sum --strict --quiet -c SHA256SUMS)
if [ "$learn" = lookup ]; then
    cd "$work"
    if [ "$#" -eq 2 ]; then
        exec sh mcp-pack/mcp-pack learn --lookup - --batch "$2"
    fi
    exec sh mcp-pack/mcp-pack learn --lookup -
fi
if [ "$learn" = yes ]; then
    cd "$work"
    if [ "$#" -gt 0 ]; then
        mkdir mcp-pack-inbox
        printf '%s\n' "$@" > mcp-pack-inbox/expected-indexes.txt
    fi
    exec sh mcp-pack/mcp-pack learn
fi
printf '%s\n' "$work"
