---
type: Task Contract
task: mcp-pack-schema-resources
intent: Validate each embedded resource in its own JSON Schema dialect
target: automation/generated_numbers.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_schema_resources
budget:
  lines_max: 210
tests: test_schema_resources.py
tests_sha256: 7b95d33e3419b607e85acef574a63c84c81a5275f8b82ac4dd507f29a63b4af0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Validar cada recurso y aplicar al evaluar una referencia las reglas del destino.

## Interface

validator(schema, *, exact=False) conserva la interfaz actual del proyecto.

## Invariants

Distinguir posiciones de esquema de datos literales. Conservar ámbitos, dialectos, precisión y clases globales.

## Examples

- Una referencia desde Draft 7 a un recurso 2020-12 debe respetar el mínimo junto a $ref.
- Aceptar una tupla Draft 7 dentro de un documento 2020-12.
- Detener la primera página si el recurso declara un divisor nulo en additionalItems.

## Do / Don't

Validar cada recurso con su metaesquema. No modificar el catálogo original ni las clases globales de jsonschema.

## Tests

Ejecutar test_schema_resources.py con jsonschema 4.23.0 y mensajes JSON sintéticos sin red.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
