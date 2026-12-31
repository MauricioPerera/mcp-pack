---
type: Task Contract
task: mcp-pack-open-source-distribution
intent: Preserve project and upstream license notices in new distributable bundles without changing prior packages
target: automation/skill.py
signature: packages()
test_command: python3 -B -m unittest -v test_open_source_distribution
budget:
  lines_max: 150
tests: test_open_source_distribution.py
tests_sha256: 2b4604514cf6b2ac1484f7e1bbadfa6fa8c1a3396eb803a55de60a8432102f3d
deps_allowed: [stdlib]
touch_only: [.gitattributes, LICENSE, THIRD_PARTY_NOTICES.md, README.md, automation/skill.py, adapters.py, authoring/project.py, pack.py, portable/SHA256SUMS, integrations/mcp-pack.zip, integrations/procesar-datos.zip, portable/licenses/python-build-standalone-20260602/LICENSE.bdb.txt, portable/licenses/python-build-standalone-20260602/LICENSE.bzip2.txt, portable/licenses/python-build-standalone-20260602/LICENSE.cpython.txt, portable/licenses/python-build-standalone-20260602/LICENSE.expat.txt, portable/licenses/python-build-standalone-20260602/LICENSE.libX11.txt, portable/licenses/python-build-standalone-20260602/LICENSE.libXau.txt, portable/licenses/python-build-standalone-20260602/LICENSE.libedit.txt, portable/licenses/python-build-standalone-20260602/LICENSE.libffi.txt, portable/licenses/python-build-standalone-20260602/LICENSE.liblzma.txt, portable/licenses/python-build-standalone-20260602/LICENSE.libuuid.txt, portable/licenses/python-build-standalone-20260602/LICENSE.libxcb.txt, portable/licenses/python-build-standalone-20260602/LICENSE.mpdecimal.txt, portable/licenses/python-build-standalone-20260602/LICENSE.ncurses.txt, portable/licenses/python-build-standalone-20260602/LICENSE.openssl-1.1.txt, portable/licenses/python-build-standalone-20260602/LICENSE.openssl-3.txt, portable/licenses/python-build-standalone-20260602/LICENSE.sqlite.txt, portable/licenses/python-build-standalone-20260602/LICENSE.tcl.txt, portable/licenses/python-build-standalone-20260602/LICENSE.tix.txt, portable/licenses/python-build-standalone-20260602/LICENSE.zlib-ng.txt, portable/licenses/python-build-standalone-20260602/LICENSE.zlib.txt, portable/licenses/python-build-standalone-20260602/sources.json]
forbids: [publish, rewrite prior oracles, relicense upstream content, change shipped runtime binaries, alter private backups]
---

## Intent

Preserve the MIT notice for project-owned code and the exact notices for the pinned Python runtime, without treating third-party code as MIT.

## Interface

Keep the existing package generation, verification and memory interfaces. Preserve the source-specific license notices as separate files.

## Invariants

The generated plugin and skill ZIP contain byte-identical LICENSE files. Authored and adapted Python packages contain upstream notices from the pinned distribution and their provenance metadata. Existing source and dependency notices are not overwritten. Portable binaries and previous digests remain unchanged.

## Examples

- Compare ZIP license entries against root LICENSE.
- Prepare a synthetic local tool and a synthetic adapter bundle; compare upstream notice bytes against the kit.

## Do / Don't

Separate the project's own license and third-party terms. Do not conclude that all legal obligations are satisfied by these checks.

## Tests

Run the declared local synthetic regression tests and verify regenerated ZIPs.

## Constraints

PARAR y reportar si se requiere publicar, modificar los oráculos existentes o los formatos de respaldo aprobados, o resolver una obligación de licencia sin aprobación del mantenedor.
