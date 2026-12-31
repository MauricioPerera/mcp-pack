---
type: Task Contract
title: Contenido íntegro de las consultas por registro
task: mcp-pack-directed-lookup-content
intent: Conservar todos los datos de cada respuesta de consulta incluso cuando la colección tiene enlaces dirigidos.
target: automation/record_identity.py
signature: listing_snapshot(observations, evidence)
test_command: python -B -X utf8 -m unittest -v test_directed_lookup_content
budget:
  lines_max: 180
tests: test_directed_lookup_content.py
tests_sha256: 473128f2da45ee2bed3953313c46aa4d952a2fafbf476af9d3c00d8959bd6360
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_identity.py, automation/record_rows.py, automation/records.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar todos los datos de cada respuesta de consulta incluso cuando la colección tiene enlaces dirigidos.

## Interface

Comprobar `listing_snapshot(observations, evidence)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

Las listas con filas probadas admiten otro orden, aunque la raíz incluya un ID distinto para cada consulta. La selección, las identidades, los totales y los datos internos de cada respuesta siguen formando parte de la huella.

## Examples

- Aceptar otra ordenación de una colección paralela a la fila seleccionada.
- Rechazar alteraciones de la selección propia o de otra fila y la inversión de los totales.

## Do / Don't

Conservar [las huellas por consulta](mcp-pack-collection-snapshots.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_directed_lookup_content` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
