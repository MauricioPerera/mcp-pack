---
type: Task Contract
title: Permutaciones y multiplicidad de condiciones alternativas
task: mcp-pack-predicate-sets
intent: Reconocer condiciones equivalentes de anyOf y oneOf antes de invocar una herramienta.
target: automation/generated_predicates.py
signature: identity(rule, scope)
test_command: python3 -B -m unittest -v test_predicate_sets
budget:
  lines_max: 115
tests: test_predicate_sets.py
tests_sha256: d5faa9535c9631ebca820a68e22356c6a2cf84f9cb4bc242cfd811466032d9c6
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_predicates.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer condiciones equivalentes de anyOf y oneOf antes de invocar una herramienta.

## Interface

Comprobar la primera página, el generador, la sonda de persistencia y el validador de salida.

## Invariants

La identidad de una alternativa admite permutaciones. Las repeticiones cuentan en oneOf. Las evaluaciones conservan su orden y los literales mantienen sus posiciones.

## Examples

- Detener la paginación cuando dos condiciones complementarias permutan las mismas alternativas.
- Aceptar una salida que cumple una sola alternativa y que dejaría de cumplir oneOf al duplicarla.

## Do / Don't

Conservar los contratos de [conjunciones](mcp-pack-condition-equivalence.md) y [orden de evaluación](mcp-pack-reference-modes.md). Usar datos sintéticos.

## Tests

Ejecutar `python3 -B -m unittest -v test_predicate_sets` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
