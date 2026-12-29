---
type: Task Contract
title: Marcadores parciales en filas distintas
task: mcp-pack-record-claims
intent: Distinguir una segunda fila incompleta de una envoltura con el mismo nombre
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_record_claims
budget:
  lines_max: 160
tests: test_record_claims.py
tests_sha256: 4eb724bfae2283f7ab3153bec2d31c7dc18eeb6dd08a3e4577a41e37494507ea
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Reconocer los campos marcados que otra fila conserva por separado, aun si carece de identificador.

## Interface

Comprobar los resultados de escritura, listado y consulta de las sesiones de Records.

## Invariants

Un valor enviado completo en su campo pertenece a una sola fila. El marcador exacto en otro registro identificado también cuenta aunque el campo se llame de otra forma. La mera presencia de una colección con el nombre de un campo no convierte la colección en una fila.

## Examples

- Si dos filas conservan el mismo título marcado y solo una conserva el dato, la observación resulta ambigua.
- La colección data puede contener una fila con su propio campo data y otras filas con títulos distintos.

## Do / Don't

Conservar la [identidad de la fila](mcp-pack-record-consistency.md) y tratar por separado las envolturas y los valores del usuario.

## Tests

Ejecutar `python3 -B -m unittest -v test_record_claims` en la base y en la versión corregida.

## Constraints

PARAR y reportar si hay que cambiar pruebas anteriores, utilizar datos reales o ampliar las dependencias.
