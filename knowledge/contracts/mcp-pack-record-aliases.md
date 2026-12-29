---
type: Task Contract
title: Estabilidad de las claves que identifican la misma fila
task: mcp-pack-record-aliases
intent: Conservar las claves de registro de una fila y elegir la que corresponde a la consulta
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_record_aliases
budget:
  lines_max: 160
tests: test_record_aliases.py
tests_sha256: 8a99e07a0485625dd0b14f28acd1494978d2f5e69a2e1a41fb04b175dde3127d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Impedir que la estabilidad de una clave oculte los cambios de otra que la misma fila devolvió al escribir.

## Interface

Verificar las lecturas de Records con y sin get, incluidas las confirmaciones que solo contienen identificadores.

## Invariants

El nombre solicitado por get tiene prioridad para la consulta. Cada clave de identidad de la fila debe conservar su propio valor. Una clave de otra envoltura no se incorpora a la fila.

## Examples

- Una escritura devuelve id igual a 1 y recordId igual a 101. Una lectura con id igual a 1 y recordId igual a 1101 es contradictoria.
- Un id en el envoltorio de la respuesta no sustituye al record_id que aparece con el valor enviado.

## Do / Don't

Mantener la [identidad de la fila](mcp-pack-record-consistency.md) sin mezclar valores de registros independientes.

## Tests

Ejecutar `python3 -B -m unittest -v test_record_aliases` y contrastar la copia original con la corrección.

## Constraints

PARAR y reportar si hay que sustituir pruebas existentes, usar servicios reales o ampliar las dependencias.
