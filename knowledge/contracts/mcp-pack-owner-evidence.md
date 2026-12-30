---
type: Task Contract
title: Continuidad de la fila e identidad de los recibos
task: mcp-pack-owner-evidence
intent: Conservar la fila de la primera lectura, detectar copias completas y verificar los recibos con versión.
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None, *, initial=False)
test_command: python3 -B -m unittest -v test_owner_evidence
budget:
  lines_max: 160
tests: test_owner_evidence.py
tests_sha256: 37877420c22a1c0d8936c3700b4fe0e44d2158fd791295ad456cd9b473d2175b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, automation/record_layout.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la fila de la primera lectura, detectar copias completas y verificar los recibos con versión.

## Interface

Comparar las cuatro sesiones de Records con catálogos sintéticos con y sin consulta individual.

## Invariants

La primera lectura conserva una fila y su contenido aunque el acuse omita la clave. Las secuencias marcadas completas tienen un solo propietario. Una versión obligatoria o permitida por el esquema no oculta el identificador externo de un recibo.

## Examples

- Detectar una fila perdida aunque figure una copia en el historial y admitir colecciones de valores escalares.
- Distinguir un recibo con id y version de una copia ampliada del dato. Rechazar el cambio de padre.

## Do / Don't

Preservar los controles de [propiedad](mcp-pack-record-consistency.md), [marcadores](mcp-pack-record-claims.md) y [recibos](mcp-pack-review-receipts.md). No cambiar las pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_owner_evidence` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
