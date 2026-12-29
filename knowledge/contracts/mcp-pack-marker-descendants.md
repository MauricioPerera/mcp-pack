---
type: Task Contract
title: Marcadores en metadatos y valores enviados
task: mcp-pack-marker-descendants
intent: Rechazar filas que reclamen un marcador desde campos adicionales del registro
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_marker_descendants
budget:
  lines_max: 160
tests: test_marker_descendants.py
tests_sha256: eda3c6acfb7dffb484ae90b03e635089f40236780c0990b078dd781ccb89c034
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Rechazar filas que reclamen un marcador desde campos adicionales del registro.

## Interface

Inspeccionar las escrituras, listas y consultas, incluidos el reinicio y la recuperación.

## Invariants

Un campo enviado sin marcador no protege una segunda fila añadida por el servidor. Una fila que repite un campo marcado tampoco necesita un ID para contradecir a la primera.

## Examples

- Si meta contiene una lista con una nueva fila que conserva data, la sonda debe rechazar la respuesta.
- Si el servidor conserva un identificador interno y añade una fila con texto distinto, la sonda puede continuar.

## Do / Don't

Separar el [valor del usuario](mcp-pack-record-claims.md) de los datos incorporados por el servidor. No interpretar los campos originales como filas adicionales.

## Tests

Ejecutar `python3 -B -m unittest -v test_marker_descendants` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
