---
type: Task Contract
task: mcp-pack-schema-counts
intent: Validate exact count constraints inside meta-schema alternatives
target: automation/generated_numbers.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_schema_counts
budget:
  lines_max: 210
tests: test_schema_counts.py
tests_sha256: 15e28cc12e948d328d8184f11523a54f4d778c8a8412c68baca4db68c528163e
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Tratar de forma equivalente los recuentos enteros de igual valor en las ramas de un metaesquema.

## Interface

validator(schema, *, exact=False) conserva la interfaz actual del proyecto.

## Invariants

Conservar los mínimos y los demás errores de esquema en Draft 4, 6, 7, 2019-09 y 2020-12.

## Examples

- Aceptar 1e4096 en maxLength bajo items como su expansión entera.
- Rechazar un recuento negativo, booleano o fraccionario antes de la página siguiente.

## Do / Don't

Usar aritmética exacta también en las alternativas. No expandir exponentes arbitrarios ni suprimir errores.

## Tests

Ejecutar test_schema_counts.py con jsonschema 4.23.0 y mensajes JSON sintéticos sin red.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
