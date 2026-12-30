---
type: Task Contract
title: Grafos con nombre y copias de menor distancia
task: mcp-pack-graph-locations
intent: Exigir las dos relaciones en el grafo original cuando aparecen otros grupos o copias más cercanas.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python3 -B -m unittest -v test_graph_locations
budget:
  lines_max: 150
tests: test_graph_locations.py
tests_sha256: d87c390a6c8c5cf4a2ac8f67c1a09ebf6a44a733d83e647eed6aa02a1a24c7f2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Exigir las dos relaciones en el grafo original cuando aparecen otros grupos o copias más cercanas.

## Interface

Comparar las dos escrituras dirigidas, la lectura previa a cada una y las lecturas posteriores.

## Invariants

La identidad del grupo incorpora su nombre incluso si comparte id con otro. Una vez observado el primer enlace, ambos deben conservarse juntos en su colección.

## Examples

- Aceptar un espejo que aparece tras escribir o al reabrir y que puede desaparecer.
- Rechazar el cambio al grupo de archivo o un enlace perdido o invertido aunque el espejo esté completo.

## Do / Don't

Mantener la [continuidad de las relaciones](mcp-pack-link-continuity.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_graph_locations` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
