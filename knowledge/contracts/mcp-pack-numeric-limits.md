---
type: Task Contract
task: mcp-pack-numeric-limits
intent: Separate JSON Schema validity from the numeric sampling budget
target: automation/generated_numbers.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_numeric_limits
budget:
  lines_max: 210
tests: test_numeric_limits.py
tests_sha256: 564e1b4f42d812b858f278c3782bc0e728bf46c94fb19efcfcdbf5e477e9c54b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Validar restricciones y respuestas exactas sin expandir exponentes de magnitud arbitraria.

## Interface

validator(schema, *, exact=False) conserva la interfaz actual del proyecto.

## Invariants

Los recuentos equivalentes tienen el mismo efecto. Comprobar el esquema de salida antes de invocar. Mantener la distinción entre esquema inválido y ejemplo sin representación acotada.

## Examples

- Aceptar maxProperties de 1e4096 como su expansión entera.
- Rechazar 1e-4098 como múltiplo de 1e-4097.
- Omitir un argumento imposible sin desactivar el control de herramienta desconocida.

## Do / Don't

Conservar el presupuesto de muestreo, los límites de transporte y la precisión de las comparaciones. No aceptar un divisor nulo.

## Tests

Cubrir recuentos, extremos, múltiplos, enteros, salidas y exclusiones con jsonschema 4.23.0.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
