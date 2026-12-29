---
type: Task Contract
title: Predicados de salida y equivalencias de objetos vacíos
task: mcp-pack-review-predicates
intent: Detectar antes de paginar los ciclos inevitables de predicados equivalentes sin descartar salidas válidas.
target: automation/generated_conditions.py
signature: predicate(rule, scope, field=None)
test_command: python3 -B -m unittest -v test_review_predicates
budget:
  lines_max: 220
tests: test_review_predicates.py
tests_sha256: 3ed2e89745ccad1a996f4a6bce377e7e797fd42d9059c57beb37d1e7980b08a0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_conditions.py, automation/generated_predicates.py, automation/generated_references.py, automation/generated_guards.py, automation/generated_applicators.py, automation/generated_coverage.py, automation/generated_annotations.py, automation/generated_evaluated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar antes de paginar los ciclos inevitables de predicados equivalentes sin descartar salidas válidas.

## Interface

Conservar `predicate(rule, scope, field=None)` y la comprobación previa del catálogo, del generador y de la sonda de persistencia.

## Invariants

Los mapas conservan todos sus nombres. Solo se normalizan los conjuntos en posiciones de esquema. Las referencias estáticas y las dinámicas se comparan según el destino y el ámbito efectivos.

## Examples

- Un campo de tipo texto y otro con el tipo equivalente en una lista identifican el mismo predicado.
- Prohibir todos los nombres exige un objeto vacío. Admitir expresamente una clave puede evitar el ciclo.

## Do / Don't

Usar documentos sintéticos y respetar los contratos [de referencia](mcp-pack-literal-targets.md) y [de condiciones](mcp-pack-predicate-annotations.md). Mantener los límites del análisis y los dialectos activos.

## Tests

Ejecutar `python3 -B -m unittest -v test_review_predicates` tanto en la copia de control como en la versión corregida.

## Constraints

PARAR y reportar si se requieren datos reales, cambios en pruebas selladas o nuevas dependencias.
