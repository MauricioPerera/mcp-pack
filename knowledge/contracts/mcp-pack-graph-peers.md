---
type: Task Contract
title: Grafos hermanos con claves compartidas
task: mcp-pack-graph-peers
intent: Distinguir cada grafo por sus nodos observados aunque coincidan todos los identificadores de los grupos.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python -B -X utf8 -m unittest -v test_graph_peers
budget:
  lines_max: 150
tests: test_graph_peers.py
tests_sha256: 2f43010a2c326c22f1ef4448621dce381b76bad38d8af13993030c5583661dea
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, automation/record_links.py, automation/record_layout.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Distinguir cada grafo por sus nodos observados aunque coincidan todos los identificadores de los grupos.

## Interface

Comprobar `confirmed_links(previous, observed)` durante las cuatro sesiones de persistencia.

## Invariants

La pareja de enlaces debe permanecer en el grafo donde apareció el primero. El orden de los grupos, los nodos y los enlaces puede cambiar.

## Examples

- Aceptar dos grafos con el mismo nombre e identificador cuando se invierte el orden.
- Rechazar el traslado de ambos enlaces a otro conjunto de nodos al escribir, reiniciar o recuperar.

## Do / Don't

Conservar la [identidad de las colecciones](mcp-pack-collection-keys.md) y utilizar datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_graph_peers` sobre la base y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
