---
type: Task Contract
title: Excepciones nominales en restricciones de propiedades
task: mcp-pack-field-exceptions
intent: Separar los nombres explícitos del resto de las claves al deducir los tipos y el número de campos alcanzables.
target: automation/generated_coverage.py
signature: field_kinds(terms, name)
test_command: python -B -X utf8 -m unittest -v test_field_exceptions
budget:
  lines_max: 130
tests: test_field_exceptions.py
tests_sha256: b4de4375247e233fb026e9d26d093619a7a11c74908cf20041cf195caf3cd7c0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_coverage.py, automation/generated_conditions.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Separar los nombres explícitos del resto de las claves al deducir los tipos y el número de campos alcanzables.

## Interface

Conservar `field_kinds(terms, name)` y comprobar el resultado mediante catálogos locales y sesiones simuladas.

## Invariants

Las excepciones se evalúan con todas las restricciones de la misma ruta. Cada nombre ocupa como máximo una plaza. Un patrón de alcance incierto conserva sus posibles claves.

## Examples

- Detener el ciclo si un objeto cerrado solo permite un patrón cuyos nombres exigen simultáneamente texto y número.
- Aceptar propiedades sin evaluar cuando todos los valores alcanzables excluyen el tipo que activaría la recursión.

## Do / Don't

Respetar los contratos [remaining-fields](mcp-pack-remaining-fields.md) y [pattern-slots](mcp-pack-pattern-slots.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_field_exceptions` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
