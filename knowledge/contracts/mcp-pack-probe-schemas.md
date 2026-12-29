---
type: Task Contract
task: mcp-pack-probe-schemas
intent: Keep exact schemas through persistence and handle heterogeneous labels
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_probe_schemas
budget:
  lines_max: 220
tests: test_probe_schemas.py
tests_sha256: d81867a69794bef0297299d4973ca283e75b5e84649ca26d9fd53c5b13aa652b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, automation/persistence.py, automation/records.py, automation/generated.py, automation/generated_numbers.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Conservar el valor numérico desde el catálogo hasta la última lectura de la sonda y limitar la agrupación a campos aptos.

## Interface

Records(tools) conserva la interfaz actual del proyecto.

## Invariants

El catálogo conserva las restricciones exactas. Cada llamada usa argumentos JSON ordinarios y valida su respuesta. Las tuplas y las variantes booleanas permiten comprobar la persistencia sin inventar vínculos.

## Examples

- Omitir el escritor si su constante requiere redondeo.
- Conservar 9007199254740993 al consultar por identificador.
- Una tupla con items falso debe superar los cuatro procesos sin agrupación.

## Do / Don't

Mantener los filtros de efectos y la interfaz de las sondas genéricas. No redondear identificadores ni relajar el contrato de salida.

## Tests

Probar el cargador y los mensajes de las cuatro fases con datos sintéticos y jsonschema 4.23.0.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
