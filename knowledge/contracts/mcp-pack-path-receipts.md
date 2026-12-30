---
type: Task Contract
title: Claves declaradas en la ruta de un acuse
task: mcp-pack-path-receipts
intent: Comprobar que los identificadores declarados en las envolturas del acuse concuerden con la fila marcada.
target: automation/record_rows.py
signature: RecordEvidence._created(item, keys)
test_command: python -B -X utf8 -m unittest -v test_path_receipts
budget:
  lines_max: 160
tests: test_path_receipts.py
tests_sha256: beb1a65cdfda33d258adaa657b5a2418ad25494f096be87ecebcf51369844d7f
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, automation/record_links.py, automation/record_layout.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar que los identificadores declarados en las envolturas del acuse concuerden con la fila marcada.

## Interface

Comprobar `RecordEvidence._created(item, keys)` durante las cuatro sesiones de persistencia.

## Invariants

La fila marcada suministra su identidad. Las claves declaradas de sus antecesores deben confirmarla. Las auditorías independientes conservan sus propios identificadores.

## Examples

- Aceptar una auditoría declarada que tiene un identificador diferente y queda fuera de la ruta de la fila.
- Rechazar un identificador contradictorio en un acuse envuelto en un objeto o una lista.

## Do / Don't

Conservar la [verificación de los acuses](mcp-pack-review-receipts.md) y utilizar datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_path_receipts` sobre la base y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
