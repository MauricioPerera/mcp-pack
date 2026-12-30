---
type: Task Contract
title: Colecciones con el nombre de campos sin marcador
task: mcp-pack-unmarked-collections
intent: Distinguir una envoltura de registros completos de una segunda reclamación dentro de la fila.
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)
test_command: python -B -X utf8 -m unittest -v test_unmarked_collections
budget:
  lines_max: 160
tests: test_unmarked_collections.py
tests_sha256: 9be06a5546595ca206d5fa4fdac0780b3c05d4cc56ae5fde921e58e45d9f10c6
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Distinguir una envoltura de registros completos de una segunda reclamación dentro de la fila.

## Interface

Comprobar `RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)` durante las cuatro sesiones de persistencia.

## Invariants

Una colección puede llamarse igual que un campo enviado sin marcador. La escritura, el listado y la consulta deben seguir probando un único propietario, incluso cuando existe una copia en otro registro.

## Examples

- Aceptar filas completas con meta vacío dentro de una colección denominada meta.
- Rechazar una fila adicional que conserve el marcador en meta.alias.

## Do / Don't

Conservar las [garantías anteriores](mcp-pack-unmarked-copies.md) y usar solo datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_unmarked_collections` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
