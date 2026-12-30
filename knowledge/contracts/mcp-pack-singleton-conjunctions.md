---
type: Task Contract
title: Conjunciones de un solo predicado
task: mcp-pack-singleton-conjunctions
intent: Reconocer el predicado que queda al retirar términos verdaderos sin cambiar el ámbito de sus palabras vecinas.
target: automation/generated_predicates.py
signature: identity(rule, scope)
test_command: python -B -X utf8 -m unittest -v test_singleton_conjunctions
budget:
  lines_max: 115
tests: test_singleton_conjunctions.py
tests_sha256: 4af4dfff12a25f75002170318914faf4d12c1d7cad75c215dc6238b2006c1f91
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_predicates.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer el predicado que queda al retirar términos verdaderos sin cambiar el ámbito de sus palabras vecinas.

## Interface

Conservar `identity(rule, scope)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

La condición conserva negaciones, referencias y palabras con significado conjunto. Un contenedor neutro por sí solo no crea un predicado nuevo. Las listas literales conservan su orden.

## Examples

- Detener la primera página y las escrituras ante dos condiciones equivalentes sobre propiedades adicionales.
- Mantener una salida válida cuando la declaración de la propiedad y el cierre del objeto pertenecen a esquemas separados.

## Do / Don't

Respetar los contratos [conjunction-guards](mcp-pack-conjunction-guards.md) y [predicate-choices](mcp-pack-predicate-choices.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_singleton_conjunctions` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
