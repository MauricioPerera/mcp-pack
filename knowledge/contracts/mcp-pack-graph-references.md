---
type: Task Contract
title: Referencias de nodos en grafos hermanos
task: mcp-pack-graph-references
intent: Vincular las conexiones con su grafo por las identidades acreditadas de los nodos, incluso si aparecen como referencias.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python -B -X utf8 -m unittest -v test_graph_references
budget:
  lines_max: 150
tests: test_graph_references.py
tests_sha256: ea92996ea77e8b137abf69ddeff5925a10ba06babbd044e7d72b0efbcbee99f8
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, automation/record_rows.py, automation/record_identity.py, automation/records.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Vincular las conexiones con su grafo por las identidades acreditadas de los nodos, incluso si aparecen como referencias.

## Interface

Comprobar `confirmed_links(previous, observed)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

Los nodos referidos mediante claves o valores JSON exactos distinguen grupos hermanos. Las aristas y sus atributos no aportan por sí mismos esa identidad. Ambos enlaces deben permanecer en la colección observada.

## Examples

- Aceptar el cambio de orden de nodos, aristas y grupos de igual nombre.
- Rechazar un traslado conjunto de los enlaces durante la escritura, el reinicio o la recuperación.

## Do / Don't

Conservar [la pertenencia de los grafos hermanos](mcp-pack-graph-peers.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_graph_references` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
