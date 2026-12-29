---
type: Task Contract
task: mcp-pack-previous-clients
intent: Preserve both original fbec3c8 clients for private backup recovery
target: authoring/memory.py
signature: shared_file(name, digest, kit_sums)
test_command: python3 -B -m unittest -v test_previous_clients
budget:
  lines_max: 310
tests: test_previous_clients.py
tests_sha256: 4fc18c7302e1d18d3ea4f8b10571825586591c9d997ec80205ec659a8a24f537
deps_allowed: [stdlib]
touch_only: [authoring/memory.py, portable/mcp-pack-fbec3c8-amd64, portable/mcp-pack-fbec3c8-arm64, portable/SHA256SUMS, MEMORY.md, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Recuperar los respaldos anteriores a la reconstrucción de los clientes publicados.

## Interface

shared_file(name, digest, kit_sums) conserva la interfaz actual del proyecto.

## Invariants

Se conservan las huellas de ambas arquitecturas y la identidad binaria del respaldo al restaurar y reexportar.

## Examples

- Recuperar un cliente de fbec3c8 por su SHA-256.
- Rechazar ese mismo resumen para la otra arquitectura.
- Rechazar un archivo alterado.

## Do / Don't

Usar solo rutas fijas del kit y mantener las generaciones anteriores. No modificar las pruebas históricas.

## Tests

Usar las dos huellas reales y un respaldo sintético en un directorio temporal.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
