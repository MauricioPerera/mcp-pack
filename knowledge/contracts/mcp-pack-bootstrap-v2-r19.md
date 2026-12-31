---
type: Task Contract
task: mcp-pack-bootstrap-v2-r19
intent: Add an explicitly selected Go bootstrap identity for the existing no-berkeley-db-v2 runtime without changing prior profile behavior.
target: prepare_bootstrap.py, automation/profile_distribution.py
signature: no-berkeley-db-v2 with bootstrap identity mcp-pack-bootstrap-v2-r19
budget:
  lines_max: 300
test_command: python3 -B -m unittest -v test_bootstrap_r19
tests: test_bootstrap_r19.py
tests_sha256: 9c989c1d05bd9ecfb942c01b0d90afc7eea2265c80fb37f510272e4778ca5333
deps_allowed: [stdlib]
touch_only: [prepare_bootstrap.py, automation/profile_distribution.py, automation/profile_v2_offline.sh, client.go, mcp-pack-v2-r19, portable/SHA256SUMS, .github/workflows/profile-v2.yml, README.md, knowledge/contracts/mcp-pack-bootstrap-v2-r19.md, test_bootstrap_r19.py, portable/mcp-pack-bootstrap-v2-r19-amd64, portable/mcp-pack-bootstrap-v2-r19-arm64]
forbids: [alter historic binaries or runtimes, change Python runtime or guards, modify memory or historical clients, publish, push, merge, alter previous oracles, access real data]
---

## Oracle

The new identity is opt-in and uses the exact v2 runtime profile. --bootstrap v2-r19 is valid only with --profile v2; defaults remain unchanged. Its receipt names the new launcher and bootstrap variant, excludes both historical bootstrap generations and the v1 runtime, and retains only selected runtimes. Original v1/v2 distributions exclude the new identity and launcher.

The launcher accepts Linux AMD64/ARM64 only and has no Python fallback. Distribution checksums, launcher mode, receipt, archive membership and native execution are verified by tests and the offline workflow. Prepare new immutable bootstrappers with the pinned Go toolchain; require native AMD64 and ARM64 verification before release.

## Examples

- v2 plus v2-r19 succeeds; v1 plus v2-r19 and v2-r19 without explicit v2 fail.
- Existing v2 selection retains the old bootstrap and launcher.
- v2-r19 excludes v1/v2 bootstraps, v1 runtime and old v2 launcher.
