---
type: Task Contract
title: Claves alcanzables de propiedades sin evaluar
task: mcp-pack-remaining-fields
intent: Usar los tipos de las claves aún posibles al comprobar una regla sobre propiedades sin evaluar.
target: automation/generated_coverage.py
signature: field_kinds(terms, name)
test_command: python -B -X utf8 -m unittest -v test_remaining_fields
budget:
  lines_max: 130
tests: test_remaining_fields.py
tests_sha256: 7a4ffcc6ea19743e2aecbfe05c6ca9a931365b4c763f827bcf855cad4faf602e
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_coverage.py, automation/generated_conditions.py, automation/generated_applicators.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar los tipos de las claves aún posibles al comprobar una regla sobre propiedades sin evaluar.

## Interface

Conservar `field_kinds(terms, name)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

Cada ruta conserva sus tipos, nombres prohibidos y anotaciones. Cuando los nombres obligatorios agotan el máximo, solo ellos son alcanzables. El modo exhaustivo de las propiedades no cambia.

## Examples

- Aceptar una condición que deja solo valores de texto ante una recursión que exige un objeto o una lista.
- Detener la primera página si queda una clave libre o el tipo peligroso está permitido.

## Do / Don't

Respetar los contratos [uncovered-kinds](mcp-pack-uncovered-kinds.md) y [condition-coverage](mcp-pack-condition-coverage.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_remaining_fields` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
