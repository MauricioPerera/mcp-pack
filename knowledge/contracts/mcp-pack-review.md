---
type: Task Contract
task: mcp-pack-review
intent: Drain final notifications, validate schema signatures and verify shared files against the kit manifest
target: automation/tool_schemas.py
signature: schemas(tools)
test_command: python3 -B -m unittest -v test_review
budget:
  lines_max: 450
tests: test_review.py
tests_sha256: 365e9d7231140109360eb0ef71873f91697bd02d3ff35feb7ed22d7e3e5d8a00
deps_allowed: [stdlib, Go]
touch_only: [automation/tool_schemas.py, client.go, client_test.go, authoring/memory.py, test_memory.py, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md, MEMORY.md]
forbids: [publish, change old regression oracle, rewrite private objects, remove timeouts]
---

## Intent

Corregir los cinco hallazgos de la revisión del cliente, el catálogo y los archivos compartidos del kit.

## Interface

La CLI de sesión única admite notificaciones de cierre y conserva el código de salida. La firma compartida compara valores JSON por tipo. La memoria comprueba cada archivo compartido contra la ruta y la suma de su manifiesto.

## Invariants

El cierre se mantiene acotado. Solo se normalizan anotaciones y campos obligatorios en posiciones de esquema. Los literales se conservan. Ningún cliente con huella distinta a la esperada para su ruta se guarda ni se restaura.

## Examples

- Una notificación tras el cierre de la entrada seguida del estado 17 conserva el código 17.
- Un booleano y el número uno son diferentes. Dos representaciones del mismo número son equivalentes.
- Un cliente ARM64 copiado sobre el nombre de AMD64 se rechaza aunque coincida con los bytes del paquete.

## Do / Don't

Usar datos sintéticos, no publicar y mantener el kit portátil sin dependencias nuevas.

## Tests

Ejecutar el comando antes y después en Linux, además del contrato anterior y las pruebas unitarias y de integración sin red.

## Constraints

PARAR y reportar si fuera necesario alterar las pruebas selladas, la identidad de las memorias o el formato de distribución.
