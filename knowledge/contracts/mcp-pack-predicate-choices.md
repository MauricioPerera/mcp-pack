---
type: Task Contract
title: Equivalencia de alternativas y conjunciones independientes
task: mcp-pack-predicate-choices
intent: Detectar ciclos inevitables antes de escribir aunque cambie la presentación de la condición.
target: automation/generated_predicates.py
signature: identity(rule, scope)
test_command: python3 -B -m unittest -v test_predicate_choices
budget:
  lines_max: 115
tests: test_predicate_choices.py
tests_sha256: b05baaca25189b7d7bd75c335bb9479e88d437fef1f9bf8637efbcc30ab1ebc2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_predicates.py, automation/generated_conditions.py, automation/generated_guards.py, automation/generated_applicators.py, automation/generated_conjunctions.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar ciclos inevitables antes de escribir aunque cambie la presentación de la condición.

## Interface

Comprobar `identity(rule, scope)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

El orden de las alternativas no cambia su identidad. oneOf conserva la multiplicidad. Las reglas que dependen de palabras vecinas mantienen su contexto.

## Examples

- Detener la primera página con dos predicados complementarios que reordenan los mismos patrones.
- Aceptar una salida cuando una alternativa repetida impide que coincida exactamente una rama.

## Do / Don't

Preservar los contratos [condition-equivalence](mcp-pack-condition-equivalence.md) y [review-predicates](mcp-pack-review-predicates.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_predicate_choices` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
