---
type: Task Contract
title: Patrones imposibles en un objeto cerrado
task: mcp-pack-pattern-slots
intent: Limitar los nombres disponibles cuando una regla que cubre un patrón impone tipos incompatibles.
target: automation/generated_conditions.py
signature: meet(self, other)
test_command: python -B -X utf8 -m unittest -v test_pattern_slots
budget:
  lines_max: 220
tests: test_pattern_slots.py
tests_sha256: b4640d90f6f3737480e9f0c67b5f8a4108f9b4c047ce5b62490f63909d59d4ee
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_conditions.py, automation/generated_coverage.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Limitar los nombres disponibles cuando una regla que cubre un patrón impone tipos incompatibles.

## Interface

Conservar `meet(self, other)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

Se combinan únicamente restricciones de la misma ruta. Un patrón parcial conserva los nombres que quedan fuera de su alcance. El resultado no depende del orden de la conjunción.

## Examples

- Detener un ciclo cuando solo quedan nombres incompatibles y la otra condición exige un objeto vacío.
- Permitir una clave con tipo compatible o un nombre expreso al que no llega el patrón descartado.

## Do / Don't

Respetar los contratos [condition-coverage](mcp-pack-condition-coverage.md) y [conjunction-guards](mcp-pack-conjunction-guards.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_pattern_slots` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
