---
type: Task Contract
title: Filas escalares y datos desplazados
task: mcp-pack-displaced-scalars
intent: Impedir que una copia en metadatos acredite el valor perdido de un campo marcado.
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)
test_command: python -B -X utf8 -m unittest -v test_displaced_scalars
budget:
  lines_max: 160
tests: test_displaced_scalars.py
tests_sha256: beaa4fe9cdb086e1a0d27881292d20aea219eece7947972f25b1d9ad7ccce382
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Impedir que una copia en metadatos acredite el valor perdido de un campo marcado.

## Interface

Comprobar `RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)` durante las cuatro sesiones de persistencia.

## Invariants

Un grupo puede contener una colección de textos. Si una fila conserva el campo marcado con otro valor, una copia escalar en sus metadatos no demuestra la escritura, aunque la fila tenga identificador.

## Examples

- Rechazar una fila con id, data alterado y una copia exacta dentro de una lista de metadatos.
- Aceptar un grupo identificado con una lista de marcadores distintos y filas con metadatos ajenos.

## Do / Don't

Conservar las [garantías anteriores](mcp-pack-owner-paths.md) y usar solo datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_displaced_scalars` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
