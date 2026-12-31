---
type: Task Contract
task: mcp-pack-profile-distribution
intent: Generate a deterministic profile-only archive from an exact Git commit. Verify all portable files and omit exactly the two historical runtime archives. Rewrite only the checksum manifest and add a receipt. Validate profile runtime membership and test the native bootstrapper without legacy fallback.
target: automation/profile_distribution.py
signature: fixed no-berkeley-db-v1 profile
budget:
  lines_max: 300
test_command: python3 -B -m unittest -v test_bootstrap_profile
tests: test_bootstrap_profile.py
tests_sha256: ef299d18ff46c0e251d99f64c60adc3ea550f65ed720966148c8ae2081dd4e75
deps_allowed: [stdlib]
touch_only: [automation/profile_distribution.py, README.md, THIRD_PARTY_NOTICES.md, knowledge/contracts/mcp-pack-profile-distribution.md]
forbids: [publish, merge, release, modify historical archives or client binaries, modify old oracles, access real user data]
---

## Intent

Generate a deterministic profile-only archive from an exact Git commit. Verify all portable files and omit exactly the two historical runtime archives. Rewrite only the checksum manifest and add a receipt. Validate profile runtime membership and test the native bootstrapper without legacy fallback.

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
