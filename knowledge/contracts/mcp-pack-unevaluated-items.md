---
type: Task Contract
title: Primer error por elemento pendiente
task: mcp-pack-unevaluated-items
intent: Alinear el análisis de elementos pendientes con el primer error que consume cada validación de elemento.
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_unevaluated_items
budget:
  lines_max: 180
tests: test_unevaluated_items.py
tests_sha256: 377c2c2a0977c208f653af35c038d80ed09891e4ebf06cd9f000e82353ed9515
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_evaluated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Alinear el análisis de elementos pendientes con el primer error que consume cada validación de elemento.

## Interface

Contrastar los validadores de 2019-09 y 2020-12 con la validación de datos y el análisis previo.

## Invariants

Cada índice sin evaluar se comprueba hasta el primer fallo de su regla. Mantener el recorrido exhaustivo de propiedades y el rechazo de ciclos alcanzables.

## Examples

- Un allOf que empieza por false detiene ese elemento antes de una referencia circular aunque esté dentro de anyOf.
- Un elemento válido seguido de otro inválido sigue invalidando la matriz.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-annotation-paths.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_unevaluated_items` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
