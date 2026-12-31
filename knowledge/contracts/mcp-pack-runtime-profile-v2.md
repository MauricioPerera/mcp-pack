---
type: Task Contract
task: mcp-pack-runtime-profile-v2
intent: Prevent silent creation of empty databases beside legacy NDBM data in the no-BDB profile
target: automation/runtime_guard.py
signature: patch_bytes(source)
budget:
  lines_max: 500
test_command: python3 -B -m unittest -v test_runtime_guard_v2
tests: test_runtime_guard_v2.py
tests_sha256: 3cf51ea04b7febb8a065c78abb17f67fcd4d1ef340326ebb776bd05977fd9241
deps_allowed: [stdlib]
touch_only: [automation/runtime_guard.py, adapters.py, authoring/project.py, authoring/memory.py, builder.go, client.go, pack.py, prepare_bootstrap.py, prepare_runtime_v2.py, mcp-pack-v2, automation/profile_distribution.py, automation/profile_v2_offline.sh, .github/workflows/profile-v2.yml, portable/SHA256SUMS, portable/sources-v2.json, portable/licenses/python-profile-v2-NOTICE.md, portable/runtime-no-bdb-v2-amd64.tar.gz, portable/runtime-no-bdb-v2-arm64.tar.gz, portable/mcp-pack-bootstrap-v2-amd64, portable/mcp-pack-bootstrap-v2-arm64, README.md, THIRD_PARTY_NOTICES.md, knowledge/contracts/mcp-pack-runtime-profile-v2.md]
forbids: [merge, release, modify v1 or historical binary bytes, modify old oracles, migrate real databases, disclose private data]
---

## Intent

Create an independent, versioned no-Berkeley-DB runtime that refuses generic dbm or shelve access to existing .db/.pag sibling markers when NDBM is unavailable. Keep prior kits and backup identities intact.

## Interface

The explicit v2 launcher selects authenticated sources-v2.json and the corresponding architecture-specific runtime. New packages retain their established bundle paths and record runtimeProfile. The exclusive v2 distribution uses the v2 launcher as the default entry point and omits earlier runtime and bootstrapper files.

## Invariants

Patch only the exact SHA-pinned CPython dbm dispatcher. Inspect markers with lstat before choosing a backend, for every open flag, without reading their contents. Fail conservatively on inspection errors. Never create replacement data, change prior runtime bytes, restore mismatched hashes, or fall back to an earlier profile. Preserve all other runtime members and copy the CPython modification notice into v2 bundles. Direct dbm.dumb use is outside the guard.

## Examples

- Existing NDBM synthetic .db or .pag, with or without parallel .dat/.dir: reject r, w, c and n and preserve names and bytes.
- Fresh data and existing unambiguous dbm.dumb: create and read normally, while legacy runtime still reads its own NDBM fixture.
- Missing, invalid or differently profiled archive: fail closed rather than substitute another version.

## Do / Don't

Do test on synthetic copies in offline native Linux AMD64 and ARM64. Do preserve the signed/checksummed original runtime assets and record the specific patched source. Do not infer universal legal clearance or compatibility, modify user data, or rewrite previous oracles.

## Tests

Run the declared tests and the isolated profile-only workflow on both native architectures; the final draft must contain no legacy runtime in the v2 artifact.

## Constraints

PARAR y reportar si se requiere modificar un respaldo real, actualizar una versión histórica, fusionar o publicar una release sin autorización, o concluir obligaciones legales no verificadas.
