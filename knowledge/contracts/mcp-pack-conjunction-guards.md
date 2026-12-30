---
type: Task Contract
title: Conjunciones y patrones que seleccionan todas las claves
task: mcp-pack-conjunction-guards
intent: Descartar rutas imposibles al combinar condiciones sobre un mismo objeto antes de ejecutar una escritura.
target: automation/generated_conditions.py
signature: meet(self, other)
test_command: python3 -B -m unittest -v test_conjunction_guards
budget:
  lines_max: 220
tests: test_conjunction_guards.py
tests_sha256: e487c8b703c0b8a03769321e123093d1062744ca8b0a673d6d254e997b2de30c
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_conditions.py, automation/generated_predicates.py, automation/generated_coverage.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Descartar rutas imposibles al combinar condiciones sobre un mismo objeto antes de ejecutar una escritura.

## Interface

Conservar `meet(self, other)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

Solo las restricciones que alcanzan todas las claves pueden descartar cualquier objeto no vacío. El término verdadero es neutro al comparar conjunciones. El orden real de evaluación y los datos literales se conservan.

## Examples

- Un valor no puede ser texto y número a la vez. Si ambos patrones son universales, solo queda el objeto vacío.
- Una clave ajena al patrón conflictivo permite una salida válida. Un término falso mantiene su efecto.

## Do / Don't

Respetar los contratos [predicate-choices](mcp-pack-predicate-choices.md) y [condition-coverage](mcp-pack-condition-coverage.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_conjunction_guards` sobre la copia inicial, la entrega y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
