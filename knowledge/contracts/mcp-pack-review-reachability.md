---
type: Task Contract
title: Posiciones evaluadas y tipos de los campos condicionales
task: mcp-pack-review-reachability
intent: Alinear el análisis de ciclos con las posiciones evaluadas y los tipos de campo alcanzables en cada rama.
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_review_reachability
budget:
  lines_max: 180
tests: test_review_reachability.py
tests_sha256: 886d2508b711ca6546af176a6e19b03dac1ef39166f96efd553b118c50b7784d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_annotations.py, automation/generated_evaluated.py, automation/generated_coverage.py, automation/generated_guards.py, automation/generated_conditions.py, automation/generated_predicates.py, automation/generated_references.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Alinear el análisis de ciclos con las posiciones evaluadas y los tipos de campo alcanzables en cada rama.

## Interface

Conservar `check_cycles(schema, resolver)` y la comprobación previa del catálogo, del generador y de la sonda de persistencia.

## Invariants

Conservar los ciclos alcanzables durante la recopilación de anotaciones. Aplicar las restricciones de un campo solo al valor de ese campo y en su propia ruta.

## Examples

- Si contains acepta todos los elementos, la regla para posiciones sin evaluar queda sin índices.
- Si x es texto, una referencia bajo las propiedades de x en la rama afirmativa resulta inalcanzable.

## Do / Don't

Usar documentos sintéticos y respetar los contratos [de referencia](mcp-pack-annotation-paths.md) y [de condiciones](mcp-pack-condition-paths.md). Mantener los límites del análisis y los dialectos activos.

## Tests

Ejecutar `python3 -B -m unittest -v test_review_reachability` tanto en la copia de control como en la versión corregida.

## Constraints

PARAR y reportar si se requieren datos reales, cambios en pruebas selladas o nuevas dependencias.
