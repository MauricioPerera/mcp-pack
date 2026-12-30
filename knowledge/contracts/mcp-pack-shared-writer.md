---
type: Task Contract
title: Una escritura compatible con los tres marcadores
task: mcp-pack-shared-writer
intent: Elegir una misma herramienta de escritura segura para los tres marcadores o descartar el plan.
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_shared_writer
budget:
  lines_max: 220
tests: test_shared_writer.py
tests_sha256: 2eb96a7554b6de87a2373423f2d5aa0ba039c4d524e0d065e403d080eed8ebfe
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Elegir una misma herramienta de escritura segura para los tres marcadores o descartar el plan.

## Interface

Generar marcadores deterministas y comprobar el plan antes de escribir y las tres llamadas efectivas.

## Invariants

Cada marcador debe ser válido con la misma escritura. Si falta un plan compatible, se omite la prueba antes de crear relaciones.

## Examples

- Elegir la segunda herramienta cuando el patrón de la primera excluya uno de los tres marcadores.
- Omitir el plan si falta una alternativa segura, con independencia de la posición del marcador excluido.

## Do / Don't

Mantener la [validación de las llamadas reales](mcp-pack-probe-schemas.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_shared_writer` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
