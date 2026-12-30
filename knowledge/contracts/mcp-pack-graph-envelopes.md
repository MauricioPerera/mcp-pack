---
type: Task Contract
title: Identidad de los grafos en objetos y envolturas
task: mcp-pack-graph-envelopes
intent: Conservar la identidad del grafo que acredita la primera relación al verificar ambas conexiones.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python -B -X utf8 -m unittest -v test_graph_envelopes
budget:
  lines_max: 150
tests: test_graph_envelopes.py
tests_sha256: 24f18fed9d2eb7fd91ca415baa5c4bcf0e81fcc9b5168a58a070fc01923dfe57
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la identidad del grafo que acredita la primera relación al verificar ambas conexiones.

## Interface

Comprobar `confirmed_links(previous, observed)` durante las cuatro sesiones de persistencia.

## Invariants

La ruta de la colección incluye los identificadores y nombres de los objetos que la contienen. Una clave de envoltura estable no permite trasladar la cadena a un grafo distinto.

## Examples

- Rechazar el traslado a un archivo con el mismo id dentro de una lista de envolturas.
- Aceptar el cambio de orden de los grafos y de los enlaces bajo el mismo nombre e identificador.

## Do / Don't

Conservar las [garantías anteriores](mcp-pack-graph-locations.md) y usar solo datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_graph_envelopes` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
