---
type: Task Contract
task: mcp-pack-bootstrap-profile
intent: Compile a versioned Go bootstrapper that selects the exact no-BDB runtime for its CPU and extracts only checked bytes. Legacy binaries and runtime archives remain unchanged. Corrupt metadata, duplicate sums, absent profile and filename confusion reject without fallback.
target: builder.go
signature: fixed no-berkeley-db-v1 profile
budget:
  lines_max: 300
test_command: go test -run TestNoBDBProfileSelectionAndTamper -v
tests: test_bootstrap_profile_test.go
tests_sha256: 37cb634f2c504e47fb070e4aafc2fbb565d9efde522044b0b8332b7c85646695
deps_allowed: [stdlib]
touch_only: [builder.go, client.go, runtime.go, mcp-pack, prepare_bootstrap.py, portable/SHA256SUMS, portable/mcp-pack-bootstrap-v1-amd64, portable/mcp-pack-bootstrap-v1-arm64, README.md, THIRD_PARTY_NOTICES.md, knowledge/contracts/mcp-pack-bootstrap-profile.md]
forbids: [publish, merge, release, modify historical archives or client binaries, modify old oracles, access real user data]
---

## Intent

Compile a versioned Go bootstrapper that selects the exact no-BDB runtime for its CPU and extracts only checked bytes. Legacy binaries and runtime archives remain unchanged. Corrupt metadata, duplicate sums, absent profile and filename confusion reject without fallback.

## Interface

Keep the existing CLI and package interfaces. Introduce only the fixed, versioned profile and explicit profile-only archive command.

## Invariants

Never substitute a historical runtime for the new profile. Preserve prior bytes and memory formats. Verify metadata and checksums before running or packaging; no legal clearance follows from a successful test.

## Examples

- A missing current-profile archive, invalid digest or wrong manifest yields a failure, even if an older runtime is present.
- Both architecture-specific archives are selected by their exact fixed paths.

## Do / Don't

Do use synthetic test data and exact commit evidence. Do not overwrite historical binaries, migrate private data, or publish a release automatically.

## Tests

Execute the declared test; additionally exercise the Linux entry point and build a new MCP with synthetic data on native AMD64 and ARM64 before release.

## Constraints

PARAR y reportar si la tarea requiere publicar, alterar los oráculos existentes, cambiar memorias históricas o aceptar obligaciones legales no verificadas.
