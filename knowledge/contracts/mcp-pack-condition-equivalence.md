---
type: Task Contract
title: Conjunciones de condiciones y límites de Draft 4
task: mcp-pack-condition-equivalence
intent: Detectar un ciclo inevitable aunque se reordene una conjunción, conservando salidas numéricas válidas.
target: automation/generated_predicates.py
signature: identity(rule, scope)
test_command: python3 -B -m unittest -v test_condition_equivalence
budget:
  lines_max: 115
tests: test_condition_equivalence.py
tests_sha256: 8af0bc0b973fa1b124f3d4ecf5579024efbd4b1b8c60a5d92f9724d080a8c9d2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_predicates.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar un ciclo inevitable aunque se reordene una conjunción, conservando salidas numéricas válidas.

## Interface

Observar el catálogo, las llamadas generadas, la sonda y el validador de respuestas.

## Invariants

La identidad de una conjunción no depende del orden ni de repeticiones. Las posiciones de tuplas y los literales conservan su orden. Los indicadores de exclusión booleanos pertenecen al recurso Draft 4.

## Examples

- Detener la primera página antes de escribir si dos condiciones equivalentes fuerzan el ciclo.
- Aceptar el cero cuando una de dos condiciones excluye el límite y la otra lo incluye.

## Do / Don't

Preservar los contratos [review-predicates](mcp-pack-review-predicates.md) y [reference-modes](mcp-pack-reference-modes.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_condition_equivalence` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
