---
type: Task Contract
title: Unicidad de las filas escalares
task: mcp-pack-scalar-multiplicity
intent: Contar cada coincidencia escalar exacta al decidir si existe un único registro.
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)
test_command: python -B -X utf8 -m unittest -v test_scalar_multiplicity
budget:
  lines_max: 160
tests: test_scalar_multiplicity.py
tests_sha256: 762b02899c6fbe9301611996f53786e6cd1316688adb8b568c190c312e0212e6
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Contar cada coincidencia escalar exacta al decidir si existe un único registro.

## Interface

Comprobar `RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)` durante las cuatro sesiones de persistencia.

## Invariants

Una colección que repite el mismo marcador en dos filas o en un texto y un objeto no demuestra un propietario único. Las coincidencias parciales no cuentan como otra fila.

## Examples

- Rechazar un único texto duplicado entre tres valores o entre una fila y un escalar.
- Aceptar una colección de textos distintos y un valor auxiliar que solo comparte el prefijo.

## Do / Don't

Conservar las [garantías anteriores](mcp-pack-record-ownership.md) y usar solo datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_scalar_multiplicity` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
