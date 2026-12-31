---
type: Task Contract
task: mcp-pack-bootstrap-v2-r19
intent: Version the integrated Go bootstrap independently from the existing v2 Python runtime.
target: prepare_bootstrap.py
signature: --profile v2 --bootstrap v2-r19
budget:
  lines_max: 300
test_command: python3 -B -m unittest -v test_bootstrap_r19
tests: test_bootstrap_r19.py
tests_sha256: 9c989c1d05bd9ecfb942c01b0d90afc7eea2265c80fb37f510272e4778ca5333
deps_allowed: [stdlib]
touch_only: [prepare_bootstrap.py, automation/profile_distribution.py, automation/profile_v2_offline.sh, client.go, mcp-pack-v2-r19, portable/SHA256SUMS, portable/mcp-pack-bootstrap-v2-r19-amd64, portable/mcp-pack-bootstrap-v2-r19-arm64, .github/workflows/profile-v2.yml, README.md, knowledge/contracts/mcp-pack-bootstrap-v2-r19.md]
forbids: [publish, push, merge, alter historic binaries or runtimes, change Python runtime or guards, modify memory or historical clients, alter previous oracles, access real data]
---

## Intent

Add a new immutable bootstrap identity for the integrated source; reuse the identical no-berkeley-db-v2 runtime.

## Interface

The explicit --bootstrap v2-r19 switch is valid only with --profile v2. Linux launcher mcp-pack-v2-r19 requires AMD64 or ARM64 and selects the corresponding new bootstrap. Previous options stay intact.

## Invariants

Preserve every previous file and digest in the full kit. The exclusive r19 artifact keeps the new launcher and bootstrap only, maps its launcher to mcp-pack, omits both older bootstrap generations and v1/legacy runtimes, and records the selection and exact excluded files in its receipt. Original v1/v2 distributions exclude the new files. No runtime or client substitution or fallback.

## Examples

- v2 with v2-r19 succeeds; v1 with v2-r19 and v2-r19 without explicit v2 fail.
- Existing v2 selection retains its old bootstrap and launcher.
- v2-r19 excludes both earlier bootstraps and old v2 launcher, but retains the exact v2 runtime bytes.

## Do / Don't

Do compile the new immutable executables with pinned Go and compare repeated builds. Keep every historical checksum and prior oracle unchanged. Do not change real backups or execute a release.

## Tests

Run the declared tests, verify the full kit checksums, run both offline profile-only artifacts and the native tests on AMD64 and ARM64. A technical pass does not grant approval.

## Constraints

PARAR y reportar si se requiere publicar, alterar historicos, acceder a datos reales o aprobar el gate formal del revisor.
