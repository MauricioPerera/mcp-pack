---
type: Task Contract
title: Negaciones y referencias junto a conjunciones neutras
task: mcp-pack-neutral-siblings
intent: Reconocer el predicado que conserva su significado cuando una conjunción vecina solo aporta términos verdaderos.
target: automation/generated_predicates.py
signature: identity(rule, scope)
test_command: python -B -X utf8 -m unittest -v test_neutral_siblings
budget:
  lines_max: 115
tests: test_neutral_siblings.py
tests_sha256: cc42799d417e6d5c7237ae46f5d857eab18d4d4c5f2b33d6eff7b90556959932
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_predicates.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer el predicado que conserva su significado cuando una conjunción vecina solo aporta términos verdaderos.

## Interface

Conservar `identity(rule, scope)` y comprobar el resultado mediante catálogos locales y sesiones simuladas.

## Invariants

Cada alias conserva el recurso que selecciona. Las negaciones mantienen su polaridad. Las restricciones activas y las palabras ignoradas en Draft 7 mantienen su efecto.

## Examples

- Detener la primera página antes de escribir si una condición equivalente cierra la única salida del ciclo.
- Conservar la salida que permite una restricción real sobre el tipo de un campo.

## Do / Don't

Respetar los contratos [singleton-conjunctions](mcp-pack-singleton-conjunctions.md) y [predicate-choices](mcp-pack-predicate-choices.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_neutral_siblings` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
