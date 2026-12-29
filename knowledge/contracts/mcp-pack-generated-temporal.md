---
type: Task Contract
task: mcp-pack-generated-temporal
intent: Generate usable temporal strings when the input schema has no explicit example
target: automation/generated.py
signature: sample(schema, root, name="", full=False, depth=0, budget=None)
test_command: python3 -B -m unittest -v test_generated_temporal
budget:
  lines_max: 210
tests: test_generated_temporal.py
tests_sha256: 7b75b96579d3eca4bfdf4fe1c4e746c498bcec8f49286f62678347e75433fbab
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, add server-specific profiles]
---

## Intent

Usar ejemplos de fecha, hora y duración compatibles con las herramientas de lectura del ejemplo de Go.

## Interface

sample(schema, root, name="", full=False, depth=0, budget=None) mantiene la selección determinista y la validación posterior.

## Invariants

Respetar constantes, ejemplos, valores predeterminados, enumeraciones, restricciones y formatos declarados. Mantener los filtros de efectos y la validación de la respuesta completa.

## Examples

- Para una duración sin formato explícito probar una hora en forma compacta.
- Para un par de horas sin restricciones usar fechas con hora UTC.
- Conservar la hora abreviada cuando el campo admite solo cinco caracteres.

## Do / Don't

Usar campos y formatos genéricos. No seleccionar valores por nombre del servidor ni omitir una llamada que devuelve un error.

## Tests

Ejecutar test_generated_temporal.py y verificar con el perfil genérico las cinco herramientas de la muestra de Go sin red.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
