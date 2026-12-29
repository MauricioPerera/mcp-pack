---
type: Task Contract
task: mcp-pack-record-link-numbers
intent: Compare directed links using the exact JSON values on the wire
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_record_link_numbers
budget:
  lines_max: 220
tests: test_record_link_numbers.py
tests_sha256: 503214c155de54916e3521f20d832475905f3a387033258b4bbb000a5ad293df
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Comparar cada vínculo con los datos enviados al crear la relación, incluidos pesos anidados.

## Interface

Records(tools) conserva la interfaz actual del proyecto.

## Invariants

Conservar los argumentos JSON nativos, la dirección del vínculo y la distinción entre números y booleanos.

## Examples

- Aceptar 0.10 al recuperar un peso enviado como 0.1.
- Rechazar la expansión exacta del flotante binario de 0.1 y detectar una alteración en la última lectura.

## Do / Don't

Mantener las cuatro sesiones con datos sintéticos. No redondear los valores observados.

## Tests

Ejecutar test_record_link_numbers.py con jsonschema 4.23.0 y mensajes JSON sintéticos sin red.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
