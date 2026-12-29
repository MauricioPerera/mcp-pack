---
type: Task Contract
title: Consultas de registros anidados
task: mcp-pack-nested-lookups
intent: Reutilizar la identidad del registro devuelto antes que la del envoltorio
target: automation/generated.py
signature: exercise(tools, invoke)
test_command: python3 -B -m unittest -v test_nested_lookups
budget:
  lines_max: 210
tests: test_nested_lookups.py
tests_sha256: 3543a77dd6f77cf6519f8e65bed9e589b0968ba1fbd93c748222fd717dd03cfd
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_ids.py, automation/record_rows.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Reutilizar la identidad del registro devuelto antes que la del envoltorio.

## Interface

Observar el orden y los argumentos de las llamadas a put y get.

## Invariants

La identidad de una fila anidada sin ambigüedad puede alimentar una consulta. Las identidades internas del dato y las filas que compiten no suministran el argumento.

## Examples

- Un id igual a 47 del envoltorio no desplaza el recordId igual a 101 de la fila.
- Un entero anidado 9007199254740993.0 se transmite como entero sin redondear.

## Do / Don't

Conservar las [reglas de consulta](mcp-pack-generated-lookups.md) y validar los argumentos reales antes de invocar. No adivinar una identidad ante varias candidatas.

## Tests

Ejecutar `python3 -B -m unittest -v test_nested_lookups` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
