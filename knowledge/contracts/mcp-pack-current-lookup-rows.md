---
type: Task Contract
title: Concordancia de la consulta con cada listado
task: mcp-pack-current-lookup-rows
intent: Cotejar la consulta individual con la primera observación y la fila del listado contemporáneo.
target: automation/record_identity.py
signature: InitialRow.verify(data, owner, *, lookup=False)
test_command: python -B -X utf8 -m unittest -v test_current_lookup_rows
budget:
  lines_max: 180
tests: test_current_lookup_rows.py
tests_sha256: 8c469d4adab06408050c6e8e5fdf23c838f36de2f7d5fe17f1454b454a5a0db7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_identity.py, automation/record_rows.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Cotejar la consulta individual con la primera observación y la fila del listado contemporáneo.

## Interface

Comprobar `InitialRow.verify(data, owner, *, lookup=False)` durante las cuatro sesiones de persistencia.

## Invariants

La consulta conserva los campos enviados que aparecen en las filas observadas. Puede omitir metadatos de la colección. Si los comparte, debe coincidir en los valores, tipos JSON y posiciones de las listas.

## Examples

- Rechazar un rango contradictorio si la primera lectura lo omite y la siguiente lo muestra.
- Aceptar la omisión de metadatos del listado y una representación decimal equivalente.

## Do / Don't

Conservar las [garantías anteriores](mcp-pack-collection-owners.md) y usar solo datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_current_lookup_rows` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
