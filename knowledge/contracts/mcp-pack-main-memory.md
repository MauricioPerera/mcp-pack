---
type: Task Contract
task: mcp-pack-main-memory
intent: Keep the exact client bytes shipped in f26a4e1 available for private backups
target: authoring/memory.py
signature: shared_file(name, digest, kit_sums)
test_command: python3 -B -m unittest -v test_published_memory
budget:
  lines_max: 310
tests: test_published_memory.py
tests_sha256: 0c90d57a19abf537e9456fec84033e4eefaeb5344cf360154aa600ff2ab41aec
deps_allowed: [stdlib]
touch_only: [authoring/memory.py, portable/mcp-pack-f26a4e1-amd64, portable/mcp-pack-f26a4e1-arm64, portable/SHA256SUMS, MEMORY.md, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Evitar perder respaldos de la rama principal al sustituir los clientes distribuidos.

## Interface

shared_file(name, digest, kit_sums) conserva la interfaz actual del proyecto.

## Invariants

Seleccionar solo rutas conocidas de la arquitectura declarada, con huella exacta en el manifiesto y el archivo.

## Examples

- Reexportar en orden inverso cuatro generaciones sin cambiar el índice ni los objetos.
- Un cliente modificado impide guardar.

## Do / Don't

Preservar las generaciones publicadas y los formatos existentes sin incluir ejecutables en el objeto privado.

## Tests

Comprobar ambos clientes originales de f26a4e1. Repetir con paquetes reales de las cuatro generaciones.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
