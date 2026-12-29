---
type: Task Contract
title: Propietario único y claves de registro sin consulta directa
task: mcp-pack-record-consistency
intent: Rechazar una segunda fila que reclame el marcador y conservar la identidad aunque falte get
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_record_consistency
budget:
  lines_max: 160
tests: test_record_consistency.py
tests_sha256: d5a2178b0c67f9478980b7e79026ccf51b34cd3a5c68c51efac25e219817389a
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/records.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Rechazar una segunda fila que reclame el marcador y conservar la identidad aunque falte get.

## Interface

Verificar las respuestas de put, list y get en la escritura, el reinicio, el control y la recuperación.

## Invariants

Una sola fila debe conservar todos los campos marcados. Una fila identificada que reclama parte del mismo marcador también contradice esa prueba. El acuse puede omitir el identificador.

## Examples

- Si put confirma la operación sin id, dos filas que reclaman el mismo marcador impiden acreditar la lectura.
- Un record_id o recordId de la escritura debe acompañar al marcador en cada lectura, incluso si el catálogo solo ofrece list.

## Do / Don't

Respetar los [límites de cada registro](mcp-pack-record-ownership.md), las envolturas y los datos ajenos al marcador.

## Tests

Ejecutar `python3 -B -m unittest -v test_record_consistency` y comparar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar los oráculos existentes, ampliar dependencias o usar servicios reales.
