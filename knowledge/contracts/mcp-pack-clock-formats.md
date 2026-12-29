---
type: Task Contract
task: mcp-pack-clock-formats
intent: Apply full-time validation to modern JSON Schema instead of the global Draft 3 clock checker
target: automation/generated_numbers.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_clock_formats
budget:
  lines_max: 210
tests: test_clock_formats.py
tests_sha256: 4e0d347cbf0c85b165b2fecbd956c40f51948191e0221899a82508876dc1e3eb
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, mutate global validators]
---

## Intent

Comprobar las horas con zona en los dialectos modernos, incluso sin los extras opcionales de jsonschema.

## Interface

validator(schema, *, exact=False) conserva la interfaz actual.

## Invariants

La comprobación de las horas es local a los validadores del proyecto. Mantener las demás comprobaciones de formato.

## Examples

- Aceptar un ejemplo en UTC terminado en Z y una hora con fracciones y desfase.
- Rechazar una hora incompleta, un desfase imposible y los minutos fuera de rango.

## Do / Don't

Respetar el comprobador de hora del dialecto cuando esté disponible. No eliminar la validación ni modificar las tablas globales de jsonschema.

## Tests

Ejecutar test_clock_formats.py y test_generated_temporal.py con jsonschema 4.23.0 en Windows y Linux sin red.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
