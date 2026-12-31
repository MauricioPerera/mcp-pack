---
type: Task Contract
task: mcp-pack-runtime-profile
intent: Add a versioned Python runtime profile without Berkeley DB for newly built packages
target: adapters.py
signature: add_runtime(tar, kind, archive, licenses, arch=None)
test_command: python3 -B -m unittest -v test_runtime_profile
budget:
  lines_max: 350
tests: test_runtime_profile.py
tests_sha256: 411158c8d313ad7209f97cb6a3a12e218c0042e715fdd7576b1d12b7d6135d30
deps_allowed: [stdlib]
touch_only: [adapters.py, prepare_portable.py, authoring/project.py, authoring/memory.py, knowledge/contracts/mcp-pack-runtime-profile.md, README.md, THIRD_PARTY_NOTICES.md, portable/SHA256SUMS, portable/sources.json, portable/runtime-no-bdb-v1-amd64.tar.gz, portable/runtime-no-bdb-v1-arm64.tar.gz]
forbids: [publish, push, merge, modify historical archives, change old test oracles, rebuild Go binaries, use real user data]
---

## Intent

Distribute new Python bundles with the explicitly versioned no-berkeley-db-v1 profile, without changing historical runtimes or memory formats.

## Interface

The existing builder and package names remain stable; a new explicit runtimeProfile value selects the pinned archive without changing prior memory formats.

## Invariants

Exclude only the two known optional _dbm ELF names in Python runtime archive input. Verify the kit manifest bytes and declared profile archive checksum before selecting a runtime; no fallback when a profile is declared. Preserve unchanged historical archives and previously generated profile bytes. New packages retain the normal runtime path inside the bundle. Restore both generations using fixed paths and exact digest and architecture, without data migration.

## Examples

- A new package receives either architecture of the no-Berkeley-DB runtime by its exact pinned digest.
- Legacy and new synthetic memory objects restore the respective original runtime bytes; a missing, tampered or mismatched profile is rejected.

## Do / Don't

Do preserve older runtime artifacts and original licenses; do not silently fall back to BDB or migrate NDBM data.

## Tests

Check the exact inventory of both archives, synthetic malformed and missing metadata, wrong hashes, Node unchanged, immutable rebuild, private-memory-like synthetic two-generation backup/restore and native Linux build and rejection of a tool that requires NDBM. Run both architectures in actual Linux CI before publication.

## Constraints

The historical kit and compatible old Go bootstrapper remain available; the latter uses the historical runtime when running the builder. A standalone public redistribution still needs a profile-only bootstrapper and separate review of historical-kit and third-party license obligations. This contract does not authorize publication or legal clearance. PARAR y reportar si se requiere publicar, cambiar los oráculos anteriores, modificar datos reales o resolver obligaciones legales no verificadas.
