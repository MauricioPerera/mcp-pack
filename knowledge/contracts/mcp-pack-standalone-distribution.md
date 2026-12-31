---
type: Task Contract
task: mcp-pack-standalone-distribution
intent: Produce a new private runtime-only artifact and independent downstream skill ZIP candidates without historical checkout.
target: automation/standalone_distribution.py
signature: build_runtime(profile_archive, destination, source_commit); build_packages(runtime_archive, source_commit, url, output_dir)
budget:
  lines_max: 300
test_command: python3 -B -m unittest -v test_standalone_distribution
tests: test_standalone_distribution.py
tests_sha256: 90998610de9e772d8c398b14bc1e9531c5f656a33f58bd5797b39fc9a3687732
deps_allowed: [stdlib]
touch_only: [automation/standalone_distribution.py, automation/standalone_prepare.sh.in, knowledge/contracts/mcp-pack-standalone-distribution.md]
forbids: [publish, push, merge, change historical ZIPs or prior oracles, use real data, modify installed plugin, change original prepare.sh, network execution]
---

## Intent
Create an explicit alternative packaging channel; the old clone and historical distribution are not modified.

## Interface
Two explicit packaging functions, no changes to historical profile_distribution, original prepare.sh or existing skill.packages. The downstream ZIPs use the same verified private runtime binding.

## Invariants
Validate a trusted exact v2-r19 profile receipt and manifest, emit deterministic runtime-only archive with regular safe paths, no integration ZIPs, site, historical runtime or bootstrap. Include only the four automation modules imported by the execution path: tool_schemas, generated_identifiers, schema_paths and runtime_guard; no build or developer automation. Bind downstream archives to the exact archive digest, size, receipt and portable manifest. All four prepare.sh copies identical; no clone fallback. A generated script uses one immutable digest-named HTTPS URL, no redirects, no auth config or private stdin in the download; validate byte count and digest before extraction into a private new directory, then validate receipt and portable manifest/file checksums before use. Preserve existing argument semantics for lookup and learn. No actual published URL yet; example.invalid is an offline fixture only. Do not change historical restoration or existing ZIPs. No private data.

## Examples
- An identical exact source generates identical runtime bytes; a changed digest, invalid receipt or HTTP status other than 200 fails before execution.
- Both private ZIPs refer to the same verified runtime; regenerating a ZIP does not change the runtime hash.

## Do / Don't
Do test synthetic inputs in isolated native containers. Do not install or publish the preview, change user data, or claim formal approval.

## Tests
Run frozen fixture oracle, assert prior oracles remain unchanged, then synthetic native AMD64 and ARM64 separately. Verify actual artifact inventory and repeatability. Test real standalone flow offline with transferred verified artifact; public download and native ARM64 verification remain separate if unavailable.
## Constraints
PARAR y reportar si se requiere publicar, acceder a datos reales, modificar archivos historicos o la aprobacion del revisor independiente.
