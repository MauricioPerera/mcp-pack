---
type: Task Contract
title: Continuidad de filas y escalares en la primera colección
task: mcp-pack-collection-owners
intent: Conservar la evidencia de la primera lectura incluso si existe una consulta individual.
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)
test_command: python3 -B -m unittest -v test_collection_owners
budget:
  lines_max: 160
tests: test_collection_owners.py
tests_sha256: 80264ebccc91979100f6200ef784a254fe076860a8a410c91713fad5e2e5038d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la evidencia de la primera lectura incluso si existe una consulta individual.

## Interface

Comparar la colección y la consulta por clave durante la escritura, la reapertura y la recuperación.

## Invariants

La fila conserva sus campos, tipos y grupo inicial. Un escalar mantiene su colección. La consulta puede devolver otra envoltura y debe corroborar el contenido de la fila.

## Examples

- Rechazar el traslado de una fila a otro grupo con el mismo id y un nombre distinto.
- Admitir grupos reordenados y detectar una copia del escalar que solo persiste en el historial.

## Do / Don't

Mantener la [evidencia de la primera lectura](mcp-pack-owner-evidence.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_collection_owners` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
