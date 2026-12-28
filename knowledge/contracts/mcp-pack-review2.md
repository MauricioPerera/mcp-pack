---
type: Task Contract
task: mcp-pack-review2
intent: Bound inherited stderr, preserve exact integers, require complete runtime sets and validate input schemas by dialect
target: pack.py
signature: probe(bundle, *args)
test_command: python3 -B -m unittest -v test_review2
budget:
  lines_max: 450
tests: test_review2.py
tests_sha256: 8d1198c3324b0d9fcef881b5356e90536fe22d4f14782e5480b1a09688014141
deps_allowed: [stdlib, Go]
touch_only: [pack.py, client.go, authoring/memory.py, automation/tool_schemas.py, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md, MEMORY.md]
forbids: [publish, modify prior regression tests, rewrite existing objects]
---

## Intent

Corregir los cinco hallazgos de la segunda revisión sin cambiar los formatos de paquete o memoria.

## Interface

La sonda ejecuta el cliente Linux y captura los diagnósticos. La validación de catálogos es compartida. La memoria utiliza los archivos correspondientes a cada arquitectura declarada.

## Invariants

Un descendiente no prolonga la captura indefinidamente. Los enteros del catálogo conservan su valor. Cada arquitectura tiene su cliente e intérprete. La entrada admite objetos si declara un tipo.

## Examples

- Dos enteros consecutivos desde 2^53 se distinguen.
- Un cliente ausente impide escribir el índice incluso con sumas regeneradas.
- Draft 7 admite tuplas en items. Draft 2020-12 usa prefixItems.

## Do / Don't

Conservar diagnósticos, esquemas abiertos, objetos históricos y oráculos previos. No publicar.

## Tests

Ejecutar el comando en Linux antes y después de reconstruir, además de los contratos anteriores y las integraciones sin red.

## Constraints

PARAR y reportar si se requiere modificar la identidad de paquetes existentes o debilitar los oráculos.
