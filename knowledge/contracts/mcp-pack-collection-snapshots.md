---
type: Task Contract
title: Identidad y contenido de las colecciones observadas
task: mcp-pack-collection-snapshots
intent: Conservar el grupo de la primera lectura y el contenido propio de cada consulta al comparar colecciones paralelas.
target: automation/record_identity.py
signature: listing_snapshot(observations, evidence)
test_command: python -B -X utf8 -m unittest -v test_collection_snapshots
budget:
  lines_max: 180
tests: test_collection_snapshots.py
tests_sha256: c2d9db8aaf60b2764a94973e4f75bb90badbdcc11f085f2fbfa12812ebdac557
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, automation/record_links.py, automation/record_layout.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar el grupo de la primera lectura y el contenido propio de cada consulta al comparar colecciones paralelas.

## Interface

Comprobar `listing_snapshot(observations, evidence)` durante las cuatro sesiones de persistencia.

## Invariants

El grupo raíz forma parte de la ruta de la fila. Solo puede ignorarse el orden de las colecciones acreditadas. Cada consulta conserva su propia selección y los metadatos de todas las filas.

## Examples

- Aceptar que una consulta reordene las filas de un grupo distinto al seleccionado.
- Rechazar cambios de grupo desde la primera lectura o alteraciones de la selección, las secuencias o los totales.

## Do / Don't

Conservar la [comparación de colecciones paralelas](mcp-pack-parallel-collections.md) y utilizar datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_collection_snapshots` sobre la base y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
