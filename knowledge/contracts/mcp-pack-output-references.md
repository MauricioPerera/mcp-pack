---
type: Task Contract
task: mcp-pack-output-references
intent: Resolve static output references offline before invoking tools
target: automation/generated.py
signature: check_schemas(tools)
test_command: python3 -B -m unittest -v test_output_references
budget:
  lines_max: 210
tests: test_output_references.py
tests_sha256: 9f74cf24c12a761e10dbc78118d193856dc75bfd4d6297ff1fd712ec063b569d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/generated_numbers.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Comprobar la resolución de referencias de salida antes de invocar herramientas o preparar sondas.

## Interface

check_schemas(tools) conserva la interfaz actual del proyecto.

## Invariants

Resolver punteros, anclas y recursos incluidos sin acceso de red. Validar el contenido real de las respuestas.

## Examples

- Detener la primera página antes de escribir si falta el destino de una referencia de salida.
- Aceptar referencias relativas entre recursos locales y una propiedad recursiva opcional.

## Do / Don't

Respetar las reglas de cada dialecto. No recorrer literales como esquemas ni desactivar los filtros de efectos.

## Tests

Ejecutar test_output_references.py con jsonschema 4.23.0 y mensajes JSON sintéticos sin red.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
