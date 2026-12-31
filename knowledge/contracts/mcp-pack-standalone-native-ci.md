---
type: Task Contract
task: mcp-pack-standalone-native-ci
intent: Test a single deterministic standalone runtime fixture on native AMD64 and ARM64 runners without publishing the release.
target: automation/standalone_ci_build.py
signature: --repo REPO --output DIRECTORY
budget:
  lines_max: 180
test_command: python3 -B automation/standalone_native_check.py FIXTURE_DIR --arch EXPECTED_NATIVE_ARCH
tests: automation/standalone_native_check.py
tests_sha256: b601ac6e90c51e8ea07804d930f2e6c21042d1f9460d4a698d39f0df37adfc72
deps_allowed: [stdlib]
touch_only: [.github/workflows/standalone-native.yml, automation/standalone_ci_build.py, knowledge/contracts/mcp-pack-standalone-native-ci.md]
forbids: [publish_release, merge, change historical runtimes or prior oracles, access real user data, use unverified external archive, count emulation as native]
---

## Intent
Produce one synthetic installer fixture for both native runners, distinguish canonical payload identity from compressed byte identity, and preserve a clear gate before releasing anything.

## Interface
The builder consumes the exact pinned source commit and emits two test-only integration ZIPs, a runtime-only archive and binding.json. The native verifier takes that directory and the expected architecture, confirms actual machine and ELF architecture, then runs all four entrypoints.

## Invariants
Both native jobs download the exact same artifact from the single build job. The canonical member manifest fixed in the builder must match the previously checked source. The archive and ZIP hashes are checked before execution. No real hosting URL is used, no third-party requests are made from the test process and no actual release is uploaded. The GitHub workflow is a verification workflow, not a publication workflow.

## Examples
- A runner reporting x86_64 must reject --arch arm64, even with a valid artifact.
- An AMD64 or ARM64 native runner with a verified fixture must build and invoke an actual synthetic MCP through all four installers; wrong bytes or redirect status must fail before use.
- Rebuilding with a different gzip implementation may change compressed bytes. Both runners must use the same single uploaded artifact, and the canonical member payload must match.

## Do / Don't
Do verify only synthetic records, test offline, and record source and payload identity separately. Do not claim native ARM64 based on AMD64, or make the public installer point at the synthetic URL.

## Tests
Execute the frozen oracle and the parameterized native check under an isolated network namespace. On local AMD64, also prove an ARM64 expectation fails. A completed technical test does not waive independent reviewer approval.

## Constraints
PARAR y reportar si se requiere publicar ramas sin autorizacion, modificar historicos, usar datos reales o sustituir la revision independiente.
